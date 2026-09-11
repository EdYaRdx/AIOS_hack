import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from aios_track2.api.server import ExperimentService, _html


REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ROOT = REPO_ROOT / "experiments" / "surrogate_benchmark" / "phase10_pre_vnext"
CANONICAL_PATH = REPO_ROOT / "experiments" / "campaign" / "configs" / "baseline_real_initial_state_v1.json"
ARTIFACT_PATH = REPO_ROOT / "artifacts" / "team_surrogate" / "model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42"


def test_canonical_scenario_is_discoverable_with_real_initial_state(tmp_path):
    service = ExperimentService(REPO_ROOT, tmp_path / "runs")

    visible = service.scenarios()
    assert [item["label"] for item in visible] == [
        "phase1-known-stub (Smoke, 1 month, demo initial state)",
        "kt2-surrogate-demo (Quick Demo, 4 months, demo initial state)",
        "baseline-real-initial-state-v1 (Canonical, 224 months, 103 wells, real initial state 2007-01-01)",
    ]
    canonical = next(item for item in visible if item["id"] == "baseline-real-initial-state-v1")
    assert canonical["recommended_search_width"] == 16
    assert canonical["recommended_search_preset"] == "recommended_wide_16"
    scenario = service.resolve_scenario(canonical["id"])

    assert CANONICAL_PATH.resolve() in service._scenario_catalog_paths()
    assert next(item["catalog_path"] for item in visible if item["id"] == canonical["id"]) == (
        "experiments/campaign/configs/baseline_real_initial_state_v1.json"
    )
    assert scenario.provider.settings["artifact_path"] == str(
        ARTIFACT_PATH.resolve()
    )
    assert scenario.provider.type == "team_surrogate"
    assert len(scenario.baseline_schedule.well_ids) == 103
    assert scenario.initial_state.date.isoformat() == "2007-01-01"
    assert scenario.optimization_horizon.months == 224
    assert scenario.evaluation_horizon.months == 224


def test_scenario_catalog_rejects_arbitrary_outside_paths(tmp_path):
    service = ExperimentService(REPO_ROOT, tmp_path / "runs")

    with pytest.raises(ValueError, match="outside the config catalog"):
        service.resolve_scenario(str(tmp_path / "outside.json"))
    with pytest.raises(ValueError, match="outside the config catalog"):
        service.resolve_scenario("../experiments/campaign/configs/baseline_real_initial_state_v1.json")


def test_docker_image_includes_canonical_relative_path_dependencies():
    dockerfile = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")

    assert (
        "COPY experiments/campaign/configs/baseline_real_initial_state_v1.json "
        "./experiments/campaign/configs/baseline_real_initial_state_v1.json"
    ) in dockerfile
    assert "COPY experiments/campaign/initial_state ./experiments/campaign/initial_state" in dockerfile


def test_canonical_inspector_exposes_provenance_and_physical_reference(tmp_path):
    service = ExperimentService(REPO_ROOT, tmp_path / "runs")

    inspector = service.scenario_inspector("baseline-real-initial-state-v1")

    assert inspector["well_count"] == 103
    assert inspector["optimization_horizon"]["months"] == 224
    assert inspector["evaluation_horizon"]["months"] == 224
    assert inspector["initial_state"]["date"] == "2007-01-01"
    assert inspector["provider"] == "team_surrogate"
    assert inspector["catalog_path"] == "experiments/campaign/configs/baseline_real_initial_state_v1.json"
    assert inspector["artifact_id"] == "wellst-v1-ec95df7f7c95"
    assert inspector["provider_fidelity"] == "provisional_pretrain"
    assert inspector["economic_authority"] == "OfficialChddAdapter/Official CHDD"
    assert inspector["economic_value_status"] == "predicted_unverified_by_model_z"
    assert inspector["recommended_search_width"] == 16
    assert inspector["recommended_search_preset"] == "recommended_wide_16"
    assert inspector["search_preset"] == "benchmark_narrow"
    assert inspector["search_controls"] == {
        "requested_evaluation_budget": 2,
        "effective_evaluation_budget": 2,
        "search_width": 2,
        "max_discrete_candidates": 2,
        "max_selected_wells": 1,
        "beam_width": 1,
        "iterations": 1,
        "search_preset": "benchmark_narrow",
    }
    assert inspector["predicted_chdd"] == {
        "label": "Predicted CHDD",
        "value": None,
        "status": "predicted_unverified_by_model_z",
    }
    assert inspector["physical_strict_opm_reference"] == {
        "chdd_m": 11773.948156824054,
        "confirmed_uplift_percent": 0.0,
        "fidelity": "provisional_strict_opm",
        "high_fidelity_verified": False,
    }


@pytest.mark.skipif(not ARTIFACT_PATH.is_dir(), reason="attached surrogate artifact is local and ignored")
def test_canonical_scenario_runs_through_api_with_team_surrogate(tmp_path):
    from fastapi.testclient import TestClient

    from aios_track2.api.server import create_app

    client = TestClient(create_app(repo_root=REPO_ROOT, output_root=tmp_path / "runs"))
    response = client.post(
        "/api/runs",
        json={
            "scenario": "baseline-real-initial-state-v1",
            "trajectory_provider": "team_surrogate",
            "mas_enabled": False,
            "seed": 42,
            "optimization_budget": 2,
            "search_profile": "normal",
        },
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["scenario_id"] == "baseline-real-initial-state-v1"
    assert payload["baseline_npv_m"] is None
    assert payload["optimized_npv_m"] is None
    assert payload["delta_npv_m"] is None
    assert payload["constraint_summary"]["constraint_status"]["total_injection"] == "violated"
    assert payload["constraint_summary"]["constraint_status"]["total_liquid"] == "violated"
    assert payload["constraint_summary"]["constraint_status"]["reservoir_pressure"] == "unknown"
    assert payload["submission_ready"] is False
    assert payload["candidate_state"] == "PHYSICAL_VALIDATION_REQUIRED"
    assert payload["physical_validation_candidate_export_available"] is True
    assert payload["surrogate_unknown_does_not_block_opm_candidate_export"] is True
    assert payload["final_submission_download_remains_fail_closed"] is True
    assert payload["provider_status"]["artifact"]["artifact_id"] == "wellst-v1-ec95df7f7c95"
    assert payload["scenario_inspector"]["optimization_horizon"]["months"] == 224
    assert payload["scenario_inspector"]["evaluation_horizon"]["months"] == 224
    assert payload["schedule_parseback"]["supported_subset_match"] is True
    assert payload["replay"]["semantic_status"] == "SUPPORTED_SUBSET_PARSED_NOT_PHYSICALLY_REPLAYED"
    assert payload["replay"]["physical_replay_verified"] is False
    candidate_download = client.get(f"/api/runs/{payload['run_id']}/schedule")
    assert candidate_download.status_code == 200
    assert candidate_download.headers["X-AIOS-Candidate-State"] == "PHYSICAL_VALIDATION_REQUIRED"
    assert candidate_download.headers["X-AIOS-Final-Submission"] == "false"
    assert client.get("/api/final-submission/schedule").status_code == 409


def test_ui_exposes_canonical_and_quick_demo_provenance():
    html = _html().decode("utf-8")

    assert "const h=s.h14_evidence||{}" in html
    assert "strict.candidate_chdd_m" in html
    assert "renderPhysical(s,cap)" in html
    assert "function scenarioLabel(x)" in html
    assert "Канонический сценарий" in html
    assert "$('scenario').onchange=inspector" in html
    assert "x.value===p.provider&&!x.disabled" in html
    assert "$('provider').value=p.provider" in html
    assert "Predicted baseline CHDD" in html
    assert "Pred. baseline CHDD" in html
    assert "economic_authority" in html
    assert "budget_accounting" in html
    assert "raw/unique/admitted" in html
    assert "Search width / max discrete candidates" in html
    assert "search_width:Number($('search-width').value)" in html
    assert "Search preset" in html
    assert "recommended_wide_16" in html
    assert "<th>Width</th>" in html
    assert "Economic basis and replay" in html
    assert "Physical candidate replay" in html


@pytest.mark.skipif(not ARTIFACT_PATH.is_dir(), reason="local surrogate artifact is ignored")
def test_api_injects_catalog_artifact_for_selected_provider(monkeypatch, tmp_path):
    import aios_track2.api.server as server_module

    service = server_module.ExperimentService(REPO_ROOT, tmp_path / "runs")
    challenger_path = REPO_ROOT / "artifacts" / "team_surrogate" / "wellst-v1-6d2320a08a0a"
    monkeypatch.setattr(
        service,
        "providers",
        lambda: [{"type": "team_surrogate_challenger", "available": True, "artifact_path": str(challenger_path)}],
    )
    captured = {}

    def fake_optimize(scenario, *, search_preset):
        captured["provider_settings"] = scenario.provider.settings
        payload = {
            "run_id": scenario.run_id,
            "scenario_id": scenario.scenario_id,
            "trajectory_provider": scenario.provider.type,
            "seed": scenario.optimizer.seed,
            "baseline_npv_m": 0.0,
            "optimized_npv_m": 0.0,
            "delta_npv_m": 0.0,
            "optimizer_diagnostics": {"budget_accounting": {}},
        }
        return SimpleNamespace(to_dict=lambda: payload)

    monkeypatch.setattr(server_module, "optimize_scenario", fake_optimize)
    service.run(
        scenario_spec="baseline-real-initial-state-v1",
        trajectory_provider="team_surrogate_challenger",
        mas_enabled=False,
        seed=42,
        optimization_budget=1,
        search_width=1,
        search_preset=None,
        search_profile="normal",
        llm_model=None,
        llm_provider=None,
        routing_mode=None,
    )

    assert captured["provider_settings"] == {"artifact_path": str(challenger_path)}


def test_pre_vnext_manifest_hashes_match_compact_package():
    manifest = json.loads((PACKAGE_ROOT / "manifest.json").read_text(encoding="utf-8"))

    for filename, expected in manifest["files"].items():
        actual = hashlib.sha256((PACKAGE_ROOT / filename).read_bytes()).hexdigest()
        assert actual == expected


def test_pre_vnext_records_have_required_horizons_and_pair_count():
    ablation = [json.loads(line) for line in (PACKAGE_ROOT / "mas_ablation.jsonl").read_text(encoding="utf-8").splitlines()]
    horizons = [json.loads(line) for line in (PACKAGE_ROOT / "horizon_sensitivity.jsonl").read_text(encoding="utf-8").splitlines()]

    assert len(ablation) == 6
    assert {(row["seed"], row["mas_enabled"]) for row in ablation} == {
        (42, False), (42, True), (43, False), (43, True), (44, False), (44, True)
    }
    assert [row["horizon_months"] for row in horizons] == [12, 48, 120, 224]
    assert all(row["artifact_id"] == "wellst-v1-ec95df7f7c95" for row in ablation + horizons)
    assert all(row["initial_state_date"] == "2007-01-01" for row in ablation + horizons)
    assert all(
        all(key in row for key in ("candidates_per_second", "mas_iterations", "rejected_by_constraints", "trajectory_rejected"))
        for row in ablation + horizons
    )


def test_pairwise_analysis_and_vnext_contract_are_complete():
    pairwise = json.loads((PACKAGE_ROOT / "mas_pairwise_analysis.json").read_text(encoding="utf-8"))
    contract = (PACKAGE_ROOT / "vnext_rerun_contract.md").read_text(encoding="utf-8")

    assert [item["classification"] for item in pairwise["pairs"]] == [
        "C_DIFFERENT_SCHEDULE_DIFFERENT_SCORE",
        "A_IDENTICAL_EFFECTIVE_SCHEDULE",
        "A_IDENTICAL_EFFECTIVE_SCHEDULE",
    ]
    assert [item["comparison"] for item in pairwise["pairs"]] == [
        {
            "requested_plan_differed": True,
            "effective_search_plan_differed": True,
            "generated_candidate_space_differed": True,
            "schedule_equal": False,
            "score_equal": False,
        },
        {
            "requested_plan_differed": True,
            "effective_search_plan_differed": True,
            "generated_candidate_space_differed": False,
            "schedule_equal": True,
            "score_equal": True,
        },
        {
            "requested_plan_differed": True,
            "effective_search_plan_differed": True,
            "generated_candidate_space_differed": False,
            "schedule_equal": True,
            "score_equal": True,
        },
    ]
    assert pairwise["claim_matrix"] == {
        "MAS_FUNCTIONAL": True,
        "MAS_CHANGES_REQUESTED_PLAN": True,
        "MAS_CHANGES_EFFECTIVE_SEARCH_SPACE": True,
        "MAS_CHANGES_GENERATED_CANDIDATES": True,
        "MAS_CHANGES_SELECTED_SCHEDULE": True,
        "MAS_IMPROVES_PREDICTED_OBJECTIVE": False,
        "MAS_CONFIRMED_BENEFICIAL": False,
    }
    for required in ("103 x 224", "--artifact-path", "HYP-007", "HYP-010", "Autonomous Campaign #2"):
        assert required in contract


def test_scenario_catalog_marks_four_month_demo_as_nonphysical():
    manifest = json.loads((PACKAGE_ROOT / "manifest.json").read_text(encoding="utf-8"))
    catalog = manifest["scenario_catalog_audit"]
    demo = next(item for item in catalog["visible_scenarios"] if item["scenario_id"] == "kt2-surrogate-demo")
    canonical = next(item for item in catalog["visible_scenarios"] if item["scenario_id"] == "baseline-real-initial-state-v1")

    assert demo["horizon_months"] == 4
    assert demo["initial_state_source"] == "schedule_modes"
    assert "zero" in demo["initial_state_note"]
    assert canonical["classification"] == "CANONICAL/EVIDENCE"
    assert manifest["evidence"]["four_month_demo_only"] is True
