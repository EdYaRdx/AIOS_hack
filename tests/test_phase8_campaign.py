from __future__ import annotations

import json
import hashlib
from pathlib import Path

import pytest

from aios_track2.runtime import (
    CampaignLedger,
    CampaignState,
    CampaignStateStore,
    IncumbentRegistry,
    InitialStateValidationError,
    OpmReplayRecord,
    TopKPromotionRecord,
    load_initial_state_csv,
    record_opm_replay,
    record_surrogate_run,
    run_strict_opm_replay,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
INITIAL_STATE = REPO_ROOT / "experiments" / "campaign" / "initial_state" / "initial_state_2007-01-01.csv"
INITIAL_METADATA = INITIAL_STATE.with_name("initial_state_metadata.json")


def test_real_initial_state_loader_validates_identity_and_provenance() -> None:
    state = load_initial_state_csv(INITIAL_STATE, metadata_path=INITIAL_METADATA)

    assert len(state.wells) == 103
    assert state.date.isoformat() == "2007-01-01"
    assert state.metadata["initial_state_id"] == "initial-state-2007-01-01-wellst-v1-ec95df7f7c95"
    assert state.metadata["fidelity"] == "provisional_strict_opm"
    assert state.metadata["blind_touched"] is False
    assert state.metadata["state_hash"] == "3e6670d81cc99b36951f9e9244dd2f09d79badac9f3c77bed5b110c2157173ba"
    assert {well.mode.value for well in state.wells} == {"producer", "injector", "shut"}


def test_real_initial_state_keeps_metadata_hash_stable_with_canonical_lf_bytes(tmp_path: Path) -> None:
    raw = INITIAL_STATE.read_bytes()
    metadata = json.loads(INITIAL_METADATA.read_text(encoding="utf-8"))

    canonical_raw = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    assert hashlib.sha256(canonical_raw).hexdigest().lower() == str(metadata["csv_sha256"]).lower()
    load_initial_state_csv(INITIAL_STATE, metadata_path=INITIAL_METADATA)

    crlf_copy = tmp_path / "initial_state_crlf.csv"
    crlf_copy.write_bytes(canonical_raw.replace(b"\n", b"\r\n"))
    load_initial_state_csv(crlf_copy, metadata_path=INITIAL_METADATA)


def test_initial_state_loader_rejects_mode_and_hash_errors(tmp_path: Path) -> None:
    bad = tmp_path / "initial.csv"
    bad.write_text(
        "date,well_id,is_producer,is_injector,is_shut,wlpr,womr,wwir,bhp,thp\n"
        "2007-01-01,1,1,1,0,1,1,0,1,1\n",
        encoding="utf-8",
    )
    with pytest.raises(InitialStateValidationError, match="exactly one active mode"):
        load_initial_state_csv(bad)

    copied = tmp_path / "copied.csv"
    copied.write_bytes(INITIAL_STATE.read_bytes() + b"\n")
    with pytest.raises(InitialStateValidationError, match="hash mismatch"):
        load_initial_state_csv(copied, metadata_path=INITIAL_METADATA)


def test_campaign_state_rejects_disabling_blind_guard() -> None:
    with pytest.raises(ValueError, match="blind guard"):
        CampaignState(protected_blind=False)


def test_campaign_state_round_trip_and_resume(tmp_path: Path) -> None:
    path = tmp_path / "state.json"
    state = CampaignState(
        current_cycle=2,
        status="prepared",
        last_completed_hypothesis="HYP-002",
        initial_state={"initial_state_id": "state-1", "state_hash": "hash-1"},
    )
    store = CampaignStateStore(path)
    store.save(state)
    restored = store.load()

    assert restored.to_dict() == state.to_dict()
    assert restored.next_cycle == 3
    assert json.loads(path.read_text(encoding="utf-8"))["protected_blind"] is True


def test_campaign_ledger_is_append_only_and_secret_free(tmp_path: Path) -> None:
    ledger = CampaignLedger(tmp_path / "ledger.jsonl")
    first = ledger.append({"experiment_id": "EXP-1", "cycle": 0, "verdict": "KEEP"})
    ledger.append({"experiment_id": "EXP-2", "cycle": 1, "verdict": "REJECT"})

    assert first["schema_version"] == "aios.track2.campaign-ledger.v1"
    assert [item["experiment_id"] for item in ledger.read()] == ["EXP-1", "EXP-2"]
    with pytest.raises(ValueError, match="secrets"):
        ledger.append({"experiment_id": "BAD", "cycle": 2, "verdict": "BLOCKED", "POLZA_API_KEY": "secret"})


def test_incumbents_cannot_mix_surrogate_and_strict_opm(tmp_path: Path) -> None:
    registry = IncumbentRegistry(tmp_path / "incumbents.json")
    surrogate = {"candidate_id": "surrogate-1", "evidence_level": "surrogate_only", "opm_replayed": False}
    registry.set_incumbent("surrogate", surrogate)
    with pytest.raises(ValueError, match="opm_replayed"):
        registry.set_incumbent("strict_opm", surrogate)

    strict = {
        "candidate_id": "opm-1",
        "evidence_level": "imported_upstream_evidence",
        "opm_replayed": True,
    }
    registry.set_incumbent("strict_opm", strict)
    assert registry.get("surrogate") == surrogate
    assert registry.get("strict_opm") == strict


def test_top_k_and_replay_records_round_trip() -> None:
    top_k = TopKPromotionRecord(
        rank=1,
        candidate_id="candidate-1",
        predicted_npv_m=10.0,
        predicted_delta_npv_m=1.0,
        schedule="candidate.inc",
        schedule_hash="abc123",
        change_summary={"changed_wells": ["1"]},
        constraint_state="satisfied",
        reason_selected_for_replay="rank-1",
    )
    assert TopKPromotionRecord.from_dict(top_k.to_dict()) == top_k

    replay = OpmReplayRecord(
        candidate_id="candidate-1",
        schedule_hash="abc123",
        simulator_name="strict-opm-flow",
        simulator_version="2026.04",
        input_identity={"schedule_sha256": "abc123"},
        runtime_s=1.0,
        success=True,
        trajectory_output_identity={"id": "trajectory-1"},
        official_chdd_m=11.0,
        baseline_chdd_m=10.0,
        delta_chdd_m=1.0,
        uplift_percent=10.0,
        constraint_result={"status": "satisfied"},
        fidelity="provisional_strict_opm",
        evidence_source="local_strict_opm",
        confirmed_improvement=True,
        timestamp="2026-09-02T00:00:00Z",
    )
    assert OpmReplayRecord.from_dict(replay.to_dict()) == replay


def test_strict_opm_lane_fails_closed_without_runner(tmp_path: Path) -> None:
    schedule = tmp_path / "wells_schedule.inc"
    schedule.write_text("-- schedule smoke\n", encoding="utf-8")
    output = tmp_path / "replay.json"
    record = run_strict_opm_replay(schedule, output)

    assert record.success is False
    assert record.failure_code == "STRICT_OPM_RUNNER_NOT_CONFIGURED"
    assert record.official_chdd_m is None
    assert OpmReplayRecord.from_dict(json.loads(output.read_text(encoding="utf-8"))) == record


def test_campaign_record_uses_materialized_schedule_hash(tmp_path: Path) -> None:
    schedule = tmp_path / "wells_schedule.inc"
    schedule.write_bytes(b"WCONPROD\n")
    report_path = tmp_path / "run_report.json"
    report_path.write_text(json.dumps({
        "scenario_id": "scenario-1",
        "trajectory_provider": "team_surrogate",
        "baseline_npv_m": 10.0,
        "optimized_npv_m": 11.0,
        "delta_npv_m": 1.0,
        "runtime_ms": 12.0,
        "schedule_hash": "logical-hash",
        "schedule_path": str(schedule),
        "scenario_config_hash": "scenario-config-hash",
        "validation_status": "NOT_VALIDATION_READY",
        "economic_configuration": {"official_version": "7.0.2-negative-row-filter"},
        "provider_status": {"artifact": {"artifact_id": "artifact-1", "checkpoint_sha256": "checkpoint-1"}},
        "scenario_inspector": {
            "scenario_id": "scenario-1",
            "seed": 42,
            "search_profile": "normal",
            "budget": 2,
            "initial_state": {
                "initial_state_id": "state-1",
                "state_hash": "state-hash-1",
                "source": "initial-state-source",
                "fidelity": "provisional_strict_opm",
            },
        },
        "optimizer_diagnostics": {"generated_candidates": 2, "evaluation_budget_used": 2},
    }, indent=2), encoding="utf-8")

    entry = record_surrogate_run(
        report_path,
        campaign_root=tmp_path / "campaign",
        experiment_id="EXP-1",
        cycle=0,
        set_baseline=True,
    )

    assert entry["schedule_hash"] == hashlib.sha256(schedule.read_bytes()).hexdigest()
    assert entry["logical_schedule_hash"] == "logical-hash"
    assert entry["initial_state_source"] == "initial-state-source"
    assert entry["initial_state_fidelity"] == "provisional_strict_opm"
    assert entry["scenario_config_hash"] == "scenario-config-hash"
    assert entry["chdd_version"] == "7.0.2-negative-row-filter"
    assert entry["validation_state"] == "NOT_VALIDATION_READY"
    assert (tmp_path / "campaign" / "state.json").is_file()


def test_campaign_replay_persists_surrogate_comparison_and_last_result(tmp_path: Path) -> None:
    campaign_root = tmp_path / "campaign"
    surrogate_record = campaign_root / "records" / "SURROGATE.json"
    surrogate_record.parent.mkdir(parents=True)
    surrogate_record.write_text(json.dumps({
        "schedule_hash": "product-hash",
        "surrogate_baseline_npv": 100.0,
        "surrogate_best_npv": 110.0,
        "surrogate_delta": 10.0,
    }), encoding="utf-8")
    replay = OpmReplayRecord(
        candidate_id="candidate-1",
        schedule_hash="replay-hash",
        simulator_name="strict-opm-flow",
        simulator_version="2026.04",
        input_identity={"product_schedule_sha256": "product-hash"},
        runtime_s=1.0,
        success=True,
        trajectory_output_identity={"path": "labels"},
        official_chdd_m=1000.0,
        baseline_chdd_m=1000.0,
        delta_chdd_m=0.0,
        uplift_percent=0.0,
        constraint_result={"status": "unknown"},
        fidelity="provisional_strict_opm",
        evidence_source="local_strict_opm",
        confirmed_improvement=False,
    )
    replay_path = tmp_path / "replay.json"
    replay_path.write_text(json.dumps(replay.to_dict()), encoding="utf-8")

    entry = record_opm_replay(
        replay_path,
        campaign_root=campaign_root,
        experiment_id="HYP-001-OPM",
        cycle=1,
        verdict="REJECT",
        parent_incumbent="STRICT_OPM_INCUMBENT_V0",
        surrogate_record_path=surrogate_record,
    )

    assert entry["surrogate_delta"] == 10.0
    assert entry["opm_delta"] == 0.0
    assert entry["promotion"]["reason"] == "candidate_equal_to_strict_opm_incumbent"
    state = CampaignStateStore(campaign_root / "state.json").load()
    assert state.last_replay_result["experiment_id"] == "HYP-001-OPM"
    assert state.last_replay_result["surrogate_best_npv"] == 110.0


def test_campaign_replay_cannot_keep_equal_strict_candidate(tmp_path: Path) -> None:
    replay = OpmReplayRecord(
        candidate_id="candidate-1",
        schedule_hash="replay-hash",
        simulator_name="strict-opm-flow",
        simulator_version="2026.04",
        input_identity={},
        runtime_s=1.0,
        success=True,
        trajectory_output_identity={"path": "labels"},
        official_chdd_m=1000.0,
        baseline_chdd_m=1000.0,
        delta_chdd_m=0.0,
        uplift_percent=0.0,
        constraint_result={"status": "unknown"},
        fidelity="provisional_strict_opm",
        evidence_source="local_strict_opm",
        confirmed_improvement=False,
    )
    replay_path = tmp_path / "replay.json"
    replay_path.write_text(json.dumps(replay.to_dict()), encoding="utf-8")

    with pytest.raises(ValueError, match="positive confirmed CHDD delta"):
        record_opm_replay(
            replay_path,
            campaign_root=tmp_path / "campaign",
            experiment_id="BAD-KEEP",
            cycle=1,
            verdict="KEEP",
        )
