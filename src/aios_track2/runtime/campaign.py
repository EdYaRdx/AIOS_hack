from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
from typing import Any, Mapping


CAMPAIGN_ID = "aios-track2-autonomous-npv-v1"
LEDGER_SCHEMA = "aios.track2.campaign-ledger.v1"
STATE_SCHEMA = "aios.track2.campaign-state.v1"
REPLAY_SCHEMA = "aios.track2.opm-replay-record.v1"
TOP_K_SCHEMA = "aios.track2.top-k-promotion.v1"
VERDICTS = frozenset({"KEEP", "REJECT", "INCONCLUSIVE", "BLOCKED"})


@dataclass(frozen=True, slots=True)
class CampaignState:
    campaign_id: str = CAMPAIGN_ID
    status: str = "prepared"
    current_cycle: int = 0
    baseline_experiment: Mapping[str, Any] | None = None
    surrogate_incumbent: Mapping[str, Any] | None = None
    strict_opm_incumbent: Mapping[str, Any] | None = None
    current_artifact: Mapping[str, Any] = field(default_factory=dict)
    initial_state: Mapping[str, Any] = field(default_factory=dict)
    product_commit: str | None = None
    last_completed_hypothesis: str | None = None
    next_proposed_hypothesis: str | None = "HYP-001"
    last_replay_result: Mapping[str, Any] = field(default_factory=dict)
    search_plateau_state: Mapping[str, Any] = field(default_factory=dict)
    opm_availability: Mapping[str, Any] = field(default_factory=dict)
    external_blockers: tuple[str, ...] = ()
    protected_blind: bool = True

    def __post_init__(self) -> None:
        if not self.campaign_id.strip():
            raise ValueError("campaign_id must not be blank")
        if self.current_cycle < 0:
            raise ValueError("current_cycle must be non-negative")
        if not self.protected_blind:
            raise ValueError("protected blind guard must remain enabled")

    @property
    def next_cycle(self) -> int:
        return self.current_cycle + 1

    def to_dict(self) -> dict[str, Any]:
        return _jsonable({
            "schema_version": STATE_SCHEMA,
            "campaign_id": self.campaign_id,
            "status": self.status,
            "current_cycle": self.current_cycle,
            "baseline_experiment": self.baseline_experiment,
            "surrogate_incumbent": self.surrogate_incumbent,
            "strict_opm_incumbent": self.strict_opm_incumbent,
            "current_artifact": self.current_artifact,
            "initial_state": self.initial_state,
            "product_commit": self.product_commit,
            "last_completed_hypothesis": self.last_completed_hypothesis,
            "next_proposed_hypothesis": self.next_proposed_hypothesis,
            "last_replay_result": self.last_replay_result,
            "search_plateau_state": self.search_plateau_state,
            "opm_availability": self.opm_availability,
            "external_blockers": list(self.external_blockers),
            "protected_blind": self.protected_blind,
        })

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "CampaignState":
        if payload.get("schema_version", STATE_SCHEMA) != STATE_SCHEMA:
            raise ValueError("unsupported campaign state schema")
        return cls(
            campaign_id=str(payload.get("campaign_id", CAMPAIGN_ID)),
            status=str(payload.get("status", "prepared")),
            current_cycle=int(payload.get("current_cycle", 0)),
            baseline_experiment=_optional_mapping(payload.get("baseline_experiment")),
            surrogate_incumbent=_optional_mapping(payload.get("surrogate_incumbent")),
            strict_opm_incumbent=_optional_mapping(payload.get("strict_opm_incumbent")),
            current_artifact=_mapping(payload.get("current_artifact")),
            initial_state=_mapping(payload.get("initial_state")),
            product_commit=str(payload["product_commit"]) if payload.get("product_commit") else None,
            last_completed_hypothesis=(
                str(payload["last_completed_hypothesis"])
                if payload.get("last_completed_hypothesis")
                else None
            ),
            next_proposed_hypothesis=(
                str(payload["next_proposed_hypothesis"])
                if payload.get("next_proposed_hypothesis")
                else None
            ),
            last_replay_result=_mapping(payload.get("last_replay_result")),
            search_plateau_state=_mapping(payload.get("search_plateau_state")),
            opm_availability=_mapping(payload.get("opm_availability")),
            external_blockers=tuple(str(item) for item in payload.get("external_blockers", ())),
            protected_blind=bool(payload.get("protected_blind", True)),
        )


class CampaignStateStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def save(self, state: CampaignState) -> Path:
        _atomic_write(self.path, state.to_dict())
        return self.path

    def load(self) -> CampaignState:
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"campaign state cannot be loaded: {self.path}") from exc
        if not isinstance(payload, Mapping):
            raise ValueError("campaign state must be a JSON object")
        return CampaignState.from_dict(payload)

    def load_or_create(self) -> CampaignState:
        return self.load() if self.path.is_file() else CampaignState()


class CampaignLedger:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def append(self, entry: Mapping[str, Any]) -> dict[str, Any]:
        payload = dict(entry)
        if not str(payload.get("experiment_id", "")).strip():
            raise ValueError("ledger entry requires experiment_id")
        if "cycle" not in payload:
            raise ValueError("ledger entry requires cycle")
        verdict = str(payload.get("verdict", ""))
        if verdict not in VERDICTS:
            raise ValueError(f"ledger verdict must be one of {sorted(VERDICTS)}")
        payload.setdefault("schema_version", LEDGER_SCHEMA)
        payload.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
        payload["cycle"] = int(payload["cycle"])
        _assert_secret_free(payload)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="") as stream:
            stream.write(json.dumps(_jsonable(payload), ensure_ascii=False, sort_keys=True) + "\n")
        return _jsonable(payload)

    def read(self) -> list[dict[str, Any]]:
        if not self.path.is_file():
            return []
        rows: list[dict[str, Any]] = []
        for line_number, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid campaign ledger JSON at line {line_number}") from exc
            if not isinstance(payload, dict):
                raise ValueError(f"campaign ledger line {line_number} must be an object")
            _assert_secret_free(payload)
            rows.append(payload)
        return rows


class IncumbentRegistry:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load(self) -> dict[str, Any]:
        if not self.path.is_file():
            return {"schema_version": "aios.track2.incumbent-registry.v1", "surrogate_incumbent": None, "strict_opm_incumbent": None}
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"incumbent registry cannot be loaded: {self.path}") from exc
        if not isinstance(payload, dict) or payload.get("schema_version") != "aios.track2.incumbent-registry.v1":
            raise ValueError("unsupported incumbent registry schema")
        _assert_secret_free(payload)
        return payload

    def get(self, kind: str) -> Mapping[str, Any] | None:
        key = _incumbent_key(kind)
        return self.load().get(key)

    def set_incumbent(self, kind: str, record: Mapping[str, Any]) -> dict[str, Any]:
        key = _incumbent_key(kind)
        payload = dict(record)
        _assert_secret_free(payload)
        if kind == "strict_opm":
            if not payload.get("opm_replayed", False):
                raise ValueError("strict_opm incumbent requires opm_replayed=true")
            if payload.get("evidence_level") not in {"local_strict_opm", "imported_upstream_evidence"}:
                raise ValueError("strict_opm incumbent requires strict OPM evidence level")
        state = self.load()
        state[key] = _jsonable(payload)
        _atomic_write(self.path, state)
        return payload


@dataclass(frozen=True, slots=True)
class TopKPromotionRecord:
    rank: int
    candidate_id: str
    predicted_npv_m: float
    predicted_delta_npv_m: float
    schedule: str
    schedule_hash: str
    change_summary: Mapping[str, Any]
    constraint_state: str
    reason_selected_for_replay: str
    diversity: Mapping[str, Any] | None = None
    artifact_id: str | None = None
    initial_state_hash: str | None = None

    def __post_init__(self) -> None:
        if self.rank < 1 or not self.candidate_id.strip() or not self.schedule_hash.strip():
            raise ValueError("Top-K promotion requires rank, candidate_id and schedule_hash")
        if self.constraint_state not in {"satisfied", "rejected", "unknown"}:
            raise ValueError("unsupported Top-K constraint state")

    def to_dict(self) -> dict[str, Any]:
        return _jsonable({
            "schema_version": TOP_K_SCHEMA,
            "rank": self.rank,
            "candidate_id": self.candidate_id,
            "predicted_npv_m": self.predicted_npv_m,
            "predicted_delta_npv_m": self.predicted_delta_npv_m,
            "schedule": self.schedule,
            "schedule_hash": self.schedule_hash,
            "change_summary": self.change_summary,
            "diversity": self.diversity,
            "constraint_state": self.constraint_state,
            "reason_selected_for_replay": self.reason_selected_for_replay,
            "artifact_id": self.artifact_id,
            "initial_state_hash": self.initial_state_hash,
        })

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "TopKPromotionRecord":
        if payload.get("schema_version", TOP_K_SCHEMA) != TOP_K_SCHEMA:
            raise ValueError("unsupported Top-K promotion schema")
        return cls(
            rank=int(payload["rank"]),
            candidate_id=str(payload["candidate_id"]),
            predicted_npv_m=float(payload["predicted_npv_m"]),
            predicted_delta_npv_m=float(payload["predicted_delta_npv_m"]),
            schedule=str(payload["schedule"]),
            schedule_hash=str(payload["schedule_hash"]),
            change_summary=_mapping(payload.get("change_summary")),
            constraint_state=str(payload["constraint_state"]),
            reason_selected_for_replay=str(payload["reason_selected_for_replay"]),
            diversity=_optional_mapping(payload.get("diversity")),
            artifact_id=str(payload["artifact_id"]) if payload.get("artifact_id") else None,
            initial_state_hash=str(payload["initial_state_hash"]) if payload.get("initial_state_hash") else None,
        )


@dataclass(frozen=True, slots=True)
class OpmReplayRecord:
    candidate_id: str
    schedule_hash: str
    simulator_name: str
    simulator_version: str
    input_identity: Mapping[str, Any]
    runtime_s: float | None
    success: bool
    trajectory_output_identity: Mapping[str, Any] | None
    official_chdd_m: float | None
    baseline_chdd_m: float | None
    delta_chdd_m: float | None
    uplift_percent: float | None
    constraint_result: Mapping[str, Any]
    fidelity: str
    evidence_source: str
    confirmed_improvement: bool
    artifact_id: str | None = None
    initial_state_hash: str | None = None
    failure_code: str | None = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def __post_init__(self) -> None:
        if not self.candidate_id.strip() or not self.schedule_hash.strip():
            raise ValueError("OPM replay requires candidate_id and schedule_hash")
        if self.success and self.official_chdd_m is None:
            raise ValueError("successful OPM replay requires Official CHDD")
        if self.confirmed_improvement and not self.success:
            raise ValueError("failed OPM replay cannot confirm improvement")

    def to_dict(self) -> dict[str, Any]:
        return _jsonable({
            "schema_version": REPLAY_SCHEMA,
            "candidate_id": self.candidate_id,
            "schedule_hash": self.schedule_hash,
            "simulator_name": self.simulator_name,
            "simulator_version": self.simulator_version,
            "input_identity": self.input_identity,
            "runtime_s": self.runtime_s,
            "success": self.success,
            "trajectory_output_identity": self.trajectory_output_identity,
            "official_chdd_m": self.official_chdd_m,
            "baseline_chdd_m": self.baseline_chdd_m,
            "delta_chdd_m": self.delta_chdd_m,
            "uplift_percent": self.uplift_percent,
            "constraint_result": self.constraint_result,
            "fidelity": self.fidelity,
            "evidence_source": self.evidence_source,
            "confirmed_improvement": self.confirmed_improvement,
            "artifact_id": self.artifact_id,
            "initial_state_hash": self.initial_state_hash,
            "failure_code": self.failure_code,
            "timestamp": self.timestamp,
        })

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "OpmReplayRecord":
        if payload.get("schema_version", REPLAY_SCHEMA) != REPLAY_SCHEMA:
            raise ValueError("unsupported OPM replay schema")
        return cls(
            candidate_id=str(payload["candidate_id"]),
            schedule_hash=str(payload["schedule_hash"]),
            simulator_name=str(payload["simulator_name"]),
            simulator_version=str(payload["simulator_version"]),
            input_identity=_mapping(payload.get("input_identity")),
            runtime_s=float(payload["runtime_s"]) if payload.get("runtime_s") is not None else None,
            success=bool(payload["success"]),
            trajectory_output_identity=_optional_mapping(payload.get("trajectory_output_identity")),
            official_chdd_m=float(payload["official_chdd_m"]) if payload.get("official_chdd_m") is not None else None,
            baseline_chdd_m=float(payload["baseline_chdd_m"]) if payload.get("baseline_chdd_m") is not None else None,
            delta_chdd_m=float(payload["delta_chdd_m"]) if payload.get("delta_chdd_m") is not None else None,
            uplift_percent=float(payload["uplift_percent"]) if payload.get("uplift_percent") is not None else None,
            constraint_result=_mapping(payload.get("constraint_result")),
            fidelity=str(payload["fidelity"]),
            evidence_source=str(payload["evidence_source"]),
            confirmed_improvement=bool(payload["confirmed_improvement"]),
            artifact_id=str(payload["artifact_id"]) if payload.get("artifact_id") else None,
            initial_state_hash=str(payload["initial_state_hash"]) if payload.get("initial_state_hash") else None,
            failure_code=str(payload["failure_code"]) if payload.get("failure_code") else None,
            timestamp=str(payload.get("timestamp", datetime.now(timezone.utc).isoformat())),
        )


def record_surrogate_run(
    run_report_path: str | Path,
    *,
    campaign_root: str | Path,
    experiment_id: str,
    cycle: int,
    hypothesis_id: str = "CONTROL",
    verdict: str = "KEEP",
    parent_incumbent: str | None = None,
    set_baseline: bool = False,
) -> dict[str, Any]:
    """Persist a product run as one campaign ledger entry without hand edits."""

    report_path = Path(run_report_path)
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ValueError("run report must be a JSON object")
    diagnostics = _mapping(payload.get("optimizer_diagnostics"))
    inspector = _mapping(payload.get("scenario_inspector"))
    initial_state = _mapping(inspector.get("initial_state"))
    economic_configuration = _mapping(payload.get("economic_configuration"))
    provider_status = _mapping(payload.get("provider_status"))
    artifact = _mapping(provider_status.get("artifact"))
    schedule_path_value = payload.get("schedule_path") or _mapping(payload.get("artifact")).get("schedule")
    materialized_schedule_hash = _file_sha256(schedule_path_value)
    root = Path(campaign_root)
    product_commit = payload.get("product_commit") or _git_commit(root.resolve().parents[1])
    entry = {
        "schema_version": LEDGER_SCHEMA,
        "experiment_id": experiment_id,
        "cycle": cycle,
        "hypothesis_id": hypothesis_id,
        "parent_incumbent": parent_incumbent,
        "product_commit": product_commit,
        "artifact_id": artifact.get("artifact_id"),
        "artifact_hash": artifact.get("checkpoint_sha256") or artifact.get("artifact_id"),
        "initial_state_hash": initial_state.get("state_hash"),
        "initial_state_id": initial_state.get("initial_state_id"),
        "initial_state_source": initial_state.get("source"),
        "initial_state_fidelity": initial_state.get("fidelity") or initial_state.get("provenance"),
        "scenario_config_hash": payload.get("scenario_config_hash"),
        "chdd_version": economic_configuration.get("official_version"),
        "validation_state": payload.get("validation_status"),
        "scenario": inspector,
        "mas": payload.get("mas_mode", "off"),
        "seed": inspector.get("seed"),
        "profile": inspector.get("search_profile"),
        "budget": inspector.get("budget"),
        "change_summary": {"source": "product_run", "report_path": str(report_path)},
        "parameters": {"provider": payload.get("trajectory_provider")},
        "surrogate_baseline_npv": payload.get("baseline_npv_m"),
        "surrogate_best_npv": payload.get("optimized_npv_m"),
        "surrogate_delta": payload.get("delta_npv_m"),
        "opm_replayed": False,
        "opm_npv": None,
        "opm_delta": None,
        "confirmed_improvement": False,
        "generated_candidates": diagnostics.get("generated_candidates", 0),
        "evaluated_candidates": diagnostics.get("evaluation_budget_used", 0),
        "constraint_rejects": diagnostics.get("control_rejected", 0),
        "trajectory_rejects": diagnostics.get("trajectory_rejected", 0),
        "runtime": payload.get("runtime_ms"),
        "candidates_per_second": diagnostics.get("candidates_per_second", 0.0),
        "schedule_hash": materialized_schedule_hash or payload.get("schedule_hash"),
        "logical_schedule_hash": payload.get("schedule_hash"),
        "verdict": verdict,
        "notes": "Surrogate result is not strict-OPM confirmation.",
    }
    saved = CampaignLedger(root / "ledger.jsonl").append(entry)
    _write_record(root / "records" / f"{experiment_id}.json", saved)
    registry = IncumbentRegistry(root / "incumbents.json")
    state_store = CampaignStateStore(root / "state.json")
    state = state_store.load_or_create()
    if verdict == "KEEP":
        registry.set_incumbent("surrogate", saved)
    state = CampaignState(
        campaign_id=state.campaign_id,
        status="baseline_recorded" if set_baseline else state.status,
        current_cycle=max(state.current_cycle, int(cycle)),
        baseline_experiment=saved if set_baseline else state.baseline_experiment,
        surrogate_incumbent=saved if verdict == "KEEP" else state.surrogate_incumbent,
        strict_opm_incumbent=state.strict_opm_incumbent,
        current_artifact={"artifact_id": artifact.get("artifact_id"), "checkpoint_sha256": artifact.get("checkpoint_sha256")},
        initial_state=initial_state,
        product_commit=product_commit or state.product_commit,
        last_completed_hypothesis=hypothesis_id,
        next_proposed_hypothesis=f"HYP-{int(cycle) + 1:03d}",
        last_replay_result=state.last_replay_result,
        search_plateau_state=state.search_plateau_state,
        opm_availability=state.opm_availability,
        external_blockers=state.external_blockers,
        protected_blind=True,
    )
    state_store.save(state)
    return saved


def record_opm_replay(
    replay_record_path: str | Path,
    *,
    campaign_root: str | Path,
    experiment_id: str,
    cycle: int,
    hypothesis_id: str = "OPM-REPLAY",
    verdict: str = "KEEP",
    parent_incumbent: str | None = None,
    surrogate_record_path: str | Path | None = None,
) -> dict[str, Any]:
    """Append a replay result and promote it only to the strict-OPM registry."""

    replay = OpmReplayRecord.from_dict(json.loads(Path(replay_record_path).read_text(encoding="utf-8")))
    root = Path(campaign_root)
    state_store = CampaignStateStore(root / "state.json")
    state = state_store.load_or_create()
    registry = IncumbentRegistry(root / "incumbents.json")
    surrogate_context: dict[str, Any] = {}
    if surrogate_record_path is not None:
        surrogate_path = Path(surrogate_record_path).resolve()
        surrogate_payload = json.loads(surrogate_path.read_text(encoding="utf-8"))
        if not isinstance(surrogate_payload, Mapping):
            raise ValueError("surrogate campaign record must be a JSON object")
        replay_product_hash = str(_mapping(replay.input_identity).get("product_schedule_sha256") or "")
        surrogate_schedule_hash = str(surrogate_payload.get("schedule_hash") or "")
        if replay_product_hash and surrogate_schedule_hash and replay_product_hash.lower() != surrogate_schedule_hash.lower():
            raise ValueError("surrogate and OPM replay schedule hashes do not match")
        surrogate_context = {
            "surrogate_record_path": str(surrogate_path),
            "surrogate_schedule_hash": surrogate_schedule_hash or None,
            "surrogate_baseline_npv": surrogate_payload.get("surrogate_baseline_npv"),
            "surrogate_best_npv": surrogate_payload.get("surrogate_best_npv"),
            "surrogate_delta": surrogate_payload.get("surrogate_delta"),
            "surrogate_uplift_percent": (
                float(surrogate_payload["surrogate_delta"])
                / float(surrogate_payload["surrogate_baseline_npv"])
                * 100.0
                if surrogate_payload.get("surrogate_delta") is not None
                and surrogate_payload.get("surrogate_baseline_npv")
                else None
            ),
        }
    if verdict == "KEEP" and replay.success and replay.delta_chdd_m is not None and replay.delta_chdd_m <= 0.0:
        raise ValueError("strict OPM KEEP requires a positive confirmed CHDD delta")
    promotion_reason = "replay_failed"
    if replay.success:
        if replay.delta_chdd_m is None:
            promotion_reason = "no_baseline_comparison"
        elif replay.delta_chdd_m > 0.0:
            promotion_reason = "candidate_higher_by_local_strict_opm"
        elif replay.delta_chdd_m == 0.0:
            promotion_reason = "candidate_equal_to_strict_opm_incumbent"
        else:
            promotion_reason = "candidate_lower_by_local_strict_opm"
    entry = {
        "schema_version": LEDGER_SCHEMA,
        "experiment_id": experiment_id,
        "replay_id": experiment_id,
        "cycle": cycle,
        "hypothesis_id": hypothesis_id,
        "parent_incumbent": parent_incumbent,
        "candidate_id": replay.candidate_id,
        "schedule_hash": replay.schedule_hash,
        "product_commit": state.product_commit,
        "artifact_id": replay.artifact_id or state.current_artifact.get("artifact_id"),
        "initial_state_hash": replay.initial_state_hash or state.initial_state.get("state_hash"),
        "scenario": replay.input_identity,
        "mas": None,
        "seed": None,
        "profile": None,
        "budget": None,
        "change_summary": {"source": "strict_opm_replay", "replay_record_path": str(replay_record_path)},
        "parameters": {"simulator_name": replay.simulator_name, "simulator_version": replay.simulator_version},
        "surrogate_baseline_npv": surrogate_context.get("surrogate_baseline_npv"),
        "surrogate_best_npv": surrogate_context.get("surrogate_best_npv"),
        "surrogate_delta": surrogate_context.get("surrogate_delta"),
        "surrogate_uplift_percent": surrogate_context.get("surrogate_uplift_percent"),
        "surrogate_record_path": surrogate_context.get("surrogate_record_path"),
        "surrogate_schedule_hash": surrogate_context.get("surrogate_schedule_hash"),
        "opm_replayed": replay.success,
        "opm_npv": replay.official_chdd_m,
        "opm_delta": replay.delta_chdd_m,
        "opm_uplift_percent": replay.uplift_percent,
        "official_chdd_m": replay.official_chdd_m,
        "baseline_chdd_m": replay.baseline_chdd_m,
        "delta_chdd_m": replay.delta_chdd_m,
        "uplift_percent": replay.uplift_percent,
        "fidelity": replay.fidelity,
        "evidence_source": replay.evidence_source,
        "confirmed_improvement": replay.confirmed_improvement,
        "promotion": {
            "verdict": verdict,
            "reason": promotion_reason,
            "constraint_status": replay.constraint_result.get("status"),
        },
        "generated_candidates": None,
        "evaluated_candidates": None,
        "constraint_rejects": None,
        "trajectory_rejects": None,
        "runtime": replay.runtime_s,
        "candidates_per_second": None,
        "verdict": verdict,
        "notes": replay.failure_code,
    }
    saved = CampaignLedger(root / "ledger.jsonl").append(entry)
    _write_record(root / "records" / f"{experiment_id}.json", saved)
    if verdict == "KEEP" and replay.success:
        evidence_level = (
            "imported_upstream_evidence"
            if replay.evidence_source == "imported_upstream_evidence"
            else "local_strict_opm"
        )
        registry.set_incumbent("strict_opm", {
            **replay.to_dict(),
            "incumbent_id": experiment_id,
            "experiment_id": experiment_id,
            "replay_id": experiment_id,
            "artifact_id": replay.artifact_id or state.current_artifact.get("artifact_id"),
            "artifact_hash": state.current_artifact.get("checkpoint_sha256"),
            "initial_state_hash": replay.initial_state_hash or state.initial_state.get("state_hash"),
            "product_commit": state.product_commit,
            "official_chdd_m": replay.official_chdd_m,
            "baseline_chdd_m": replay.baseline_chdd_m,
            "delta_chdd_m": replay.delta_chdd_m,
            "uplift_percent": replay.uplift_percent,
            "fidelity": replay.fidelity,
            "evidence_source": replay.evidence_source,
            "evidence_level": evidence_level,
            "opm_replayed": True,
        })
    opm_availability = dict(state.opm_availability)
    if replay.success:
        opm_availability.update({
            "runner_configured": True,
            "simulator_name": replay.simulator_name,
            "simulator_version": replay.simulator_version,
            "strict_opm_replay_lane": "available",
            "last_local_replay": replay.candidate_id,
            "last_replay_experiment_id": experiment_id,
            "last_replay_verdict": verdict,
            "known_case_parity_required_for_campaign": False,
        })
        if "baseline" in experiment_id.lower() or "baseline" in replay.candidate_id.lower():
            opm_availability["strict_opm_baseline_ready"] = True
        if surrogate_record_path is not None:
            opm_availability.update({
                "surrogate_incumbent_local_opm_replayed": True,
                "surrogate_to_opm_promotion_loop_verified": True,
            })
    external_blockers = tuple(
        item for item in state.external_blockers
        if not (replay.success and "runner command" in item.lower())
    )
    current_strict_incumbent = saved if verdict == "KEEP" and replay.success else state.strict_opm_incumbent
    last_replay_result = {
        "experiment_id": experiment_id,
        "candidate_id": replay.candidate_id,
        "replay_record_path": str(Path(replay_record_path).resolve()),
        "schedule_hash": replay.schedule_hash,
        "product_schedule_sha256": _mapping(replay.input_identity).get("product_schedule_sha256"),
        "success": replay.success,
        "official_chdd_m": replay.official_chdd_m,
        "baseline_chdd_m": replay.baseline_chdd_m,
        "delta_chdd_m": replay.delta_chdd_m,
        "uplift_percent": replay.uplift_percent,
        "fidelity": replay.fidelity,
        "verdict": verdict,
        "promotion_reason": promotion_reason,
        **surrogate_context,
    }
    state_store.save(CampaignState(
        campaign_id=state.campaign_id,
        status="campaign_ready" if replay.success and current_strict_incumbent else state.status,
        current_cycle=max(state.current_cycle, int(cycle)),
        baseline_experiment=state.baseline_experiment,
        surrogate_incumbent=state.surrogate_incumbent,
        strict_opm_incumbent=current_strict_incumbent,
        current_artifact=state.current_artifact,
        initial_state=state.initial_state,
        product_commit=state.product_commit,
        last_completed_hypothesis=hypothesis_id,
        next_proposed_hypothesis=f"HYP-{int(cycle) + 1:03d}",
        last_replay_result=last_replay_result,
        search_plateau_state=state.search_plateau_state,
        opm_availability=opm_availability,
        external_blockers=external_blockers,
        protected_blind=True,
    ))
    return saved


def _incumbent_key(kind: str) -> str:
    if kind not in {"surrogate", "strict_opm"}:
        raise ValueError("incumbent kind must be surrogate or strict_opm")
    return f"{kind}_incumbent"


def _mapping(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, Mapping) else {}


def _optional_mapping(value: Any) -> dict[str, Any] | None:
    return dict(value) if isinstance(value, Mapping) else None


def _jsonable(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if isinstance(value, Path):
        return str(value)
    return value


def _assert_secret_free(value: Any) -> None:
    if isinstance(value, Mapping):
        for key, item in value.items():
            key_text = str(key).lower()
            if key_text in {"polza_api_key", "authorization", "api_key", "secret"}:
                raise ValueError("campaign data cannot contain secrets")
            _assert_secret_free(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _assert_secret_free(item)
    elif isinstance(value, str) and ("bearer " in value.lower() or "polza_api_key" in value.lower()):
        raise ValueError("campaign data cannot contain secrets")


def _atomic_write(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(_jsonable(payload), stream, ensure_ascii=False, sort_keys=True, indent=2)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _write_record(path: Path, payload: Mapping[str, Any]) -> None:
    _atomic_write(path, payload)


def _file_sha256(value: Any) -> str | None:
    if not value:
        return None
    path = Path(str(value))
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git_commit(root: Path) -> str | None:
    try:
        return subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
