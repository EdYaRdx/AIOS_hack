from __future__ import annotations

from dataclasses import dataclass, field
import math
from pathlib import Path
from typing import Any, Mapping

from aios_track2.mas.intents import to_jsonable
from aios_track2.mas.schemas import CandidateSummary
from aios_track2.optimization import CandidateEvaluation, EvaluationStatus


def _schedule_changes(baseline: CandidateEvaluation, current: CandidateEvaluation) -> tuple[dict[str, Any], ...]:
    before = {
        (step.date.isoformat(), control.well_id): (control.mode.value, float(control.target_rate))
        for step in baseline.candidate.schedule.steps
        for control in step.controls
    }
    after = {
        (step.date.isoformat(), control.well_id): (control.mode.value, float(control.target_rate))
        for step in current.candidate.schedule.steps
        for control in step.controls
    }
    changes = []
    for key in sorted(set(before) | set(after)):
        if before.get(key) == after.get(key):
            continue
        changes.append(
            {
                "date": key[0],
                "well_id": key[1],
                "before": before.get(key),
                "after": after.get(key),
            }
        )
    return tuple(changes)


def npv_change_percent(
    baseline: float | None,
    optimized: float | None,
) -> tuple[float | None, str, float | None]:
    """Return relative change only when a positive baseline makes it meaningful."""
    if (
        baseline is None
        or optimized is None
        or not math.isfinite(float(baseline))
        or not math.isfinite(float(optimized))
    ):
        return None, "unavailable", None
    delta = optimized - baseline
    if baseline > 0:
        relative = delta / baseline * 100.0
        uplift = max(delta, 0.0) / baseline * 100.0
        return relative, "computed_positive_baseline", uplift
    if baseline < 0:
        return None, "undefined_negative_baseline", None
    return None, "undefined_zero_baseline", None


@dataclass(frozen=True, slots=True)
class RunCandidateSummary:
    candidate_id: str
    status: str
    feasible: bool
    search_feasible: bool
    validation_ready: bool
    trajectory_validated: bool
    score: float | None
    predicted_chdd_m: float | None
    delta_chdd_m: float | None
    economic_value_status: str
    trajectory_provider: str | None
    trajectory_provenance: str | None
    provider_metadata: Mapping[str, Any]
    repairs: tuple[Mapping[str, Any], ...]
    violations: tuple[Mapping[str, Any], ...]
    risk: Mapping[str, Any]
    schedule_changes: tuple[Mapping[str, Any], ...]
    error: str | None
    failure_type: str | None
    candidate_state: str = "PREDICTED"
    verified_physical_score: float | None = None

    @classmethod
    def from_evaluation(
        cls,
        evaluation: CandidateEvaluation,
        baseline: CandidateEvaluation | None = None,
    ) -> "RunCandidateSummary":
        delta = None
        if baseline and evaluation.predicted_chdd_m is not None and baseline.predicted_chdd_m is not None:
            delta = evaluation.predicted_chdd_m - baseline.predicted_chdd_m
        trajectory = evaluation.trajectory
        return cls(
            candidate_id=evaluation.candidate.candidate_id,
            status=evaluation.status.value,
            feasible=evaluation.constraint_report.feasible,
            search_feasible=evaluation.search_feasible,
            validation_ready=evaluation.validation_ready,
            trajectory_validated=evaluation.trajectory_validated,
            score=evaluation.risk_adjusted_score if evaluation.status is EvaluationStatus.SCORED else None,
            predicted_chdd_m=evaluation.predicted_chdd_m,
            delta_chdd_m=delta,
            economic_value_status=evaluation.economic_value_status,
            trajectory_provider=trajectory.provider if trajectory else None,
            trajectory_provenance=trajectory.provenance.value if trajectory else None,
            provider_metadata=dict(trajectory.metadata) if trajectory else {},
            repairs=tuple(to_jsonable(item) for item in evaluation.constraint_report.repairs),
            violations=tuple(to_jsonable(item) for item in evaluation.constraint_report.violations),
            risk=to_jsonable(evaluation.risk),
            schedule_changes=_schedule_changes(baseline, evaluation) if baseline else (),
            error=evaluation.error,
            failure_type=evaluation.failure_type,
            candidate_state=str(evaluation.candidate.metadata.get("candidate_state", "PREDICTED")),
        )

    def to_dict(self) -> dict[str, Any]:
        payload = to_jsonable(self)
        payload["predicted_score"] = self.predicted_chdd_m
        payload["verified_physical_score"] = self.verified_physical_score
        return payload


@dataclass(frozen=True, slots=True)
class OptimizationRunReport:
    schema_version: str
    run_id: str
    scenario_id: str
    objective: str
    mode: str
    accepted_by_pipeline: bool
    selected: Mapping[str, Any]
    baseline: Mapping[str, Any]
    optimized: RunCandidateSummary
    baseline_chdd_m: float | None
    optimized_chdd_m: float | None
    delta_chdd_m: float | None
    delta_chdd_percent: float | None
    delta_percent_status: str
    uplift_percent: float | None
    baseline_economic_value_status: str
    optimized_economic_value_status: str
    economic_authority: str
    economic_configuration: Mapping[str, Any]
    optimization_horizon: Mapping[str, Any]
    evaluation_horizon: Mapping[str, Any]
    verification: Mapping[str, Any]
    top_candidates: tuple[RunCandidateSummary, ...]
    diagnostics: Mapping[str, Any]
    constraint_summary: Mapping[str, Any]
    provider_status: Mapping[str, Any]
    provider_invocation_count: int | None
    search_plan: Mapping[str, Any]
    region_map: Mapping[str, Any]
    traces: tuple[Mapping[str, Any], ...]
    artifact: Mapping[str, Any]
    schedule_parseback: Mapping[str, Any]
    flags: Mapping[str, bool]
    limitations: tuple[str, ...]
    alternatives_considered: int
    explanation: str
    warnings: tuple[str, ...]
    timestamp: str = ""
    scenario_config_hash: str = ""
    seed: int | None = None
    runtime_ms: float | None = None
    schedule_hash: str | None = None
    mas_enabled: bool = False
    llm_provenance: Mapping[str, Any] = field(default_factory=dict)
    llm_diagnostics: Mapping[str, Any] = field(default_factory=dict)
    mas_decision: Mapping[str, Any] = field(default_factory=dict)
    agent_trace: tuple[Mapping[str, Any], ...] = ()
    explanation_details: Mapping[str, Any] = field(default_factory=dict)
    candidate_change_summary: tuple[Mapping[str, Any], ...] = ()
    scenario_inspector: Mapping[str, Any] = field(default_factory=dict)
    economics: Mapping[str, Any] = field(default_factory=dict)
    replay: Mapping[str, Any] = field(default_factory=dict)
    code_head: str | None = None
    code_dirty: bool | None = None
    code_diff_hash: str | None = None
    reference_candidate: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload = to_jsonable(self)
        payload["baseline_npv_m"] = self.baseline_chdd_m
        payload["optimized_npv_m"] = self.optimized_chdd_m
        payload["delta_npv_m"] = self.delta_chdd_m
        payload["delta_npv_percent"] = self.delta_chdd_percent
        payload["delta_percent_status"] = self.delta_percent_status
        payload["uplift_percent"] = self.uplift_percent
        payload["official_chdd_authority"] = self.economic_authority
        payload["trajectory_provider"] = self.provider_status.get("name")
        payload["high_fidelity_verified"] = self.flags.get("high_fidelity_verified", False)
        payload["organizer_validation_ready"] = self.flags.get("organizer_validation_ready", False)
        payload["not_validation_ready"] = self.flags.get("not_validation_ready", True)
        payload["validation_status"] = (
            "ORGANIZER_VALIDATION_READY"
            if self.flags.get("organizer_validation_ready", False)
            else "NOT_VALIDATION_READY"
        )
        payload["submission_ready"] = self.flags.get("submission_ready", False)
        payload["candidate_state"] = self.optimized.candidate_state
        payload["physical_validation_candidate_export_available"] = self.flags.get(
            "physical_validation_candidate_export_available", False
        )
        payload["surrogate_unknown_does_not_block_opm_candidate_export"] = self.flags.get(
            "surrogate_unknown_does_not_block_opm_candidate_export", False
        )
        payload["final_submission_download_remains_fail_closed"] = self.flags.get(
            "final_submission_download_remains_fail_closed", True
        )
        payload["search_feasible"] = self.flags.get("search_feasible", False)
        payload["validation_ready"] = self.flags.get("validation_ready", False)
        payload["trajectory_validated"] = self.flags.get("trajectory_validated", False)
        payload["numerical_runtime_hardened"] = self.flags.get("numerical_runtime_hardened", False)
        payload["verification"] = to_jsonable(self.verification)
        payload["optimizer_diagnostics"] = to_jsonable(self.diagnostics)
        payload["selected"] = _score_separated(payload.get("selected", self.selected), "PREDICTED")
        payload["baseline"] = _score_separated(payload.get("baseline", self.baseline), "BASELINE")
        payload["optimized"] = _score_separated(payload.get("optimized", self.optimized), "PREDICTED")
        payload["top_candidates"] = [
            _score_separated(item, "PREDICTED")
            for item in payload.get("top_candidates", ())
        ]
        payload["schedule_path"] = self.artifact.get("schedule")
        payload["report_path"] = self.artifact.get("report")
        payload["manifest_path"] = self.artifact.get("manifest")
        payload["phase"] = "NUMERICAL_RUNTIME_HARDENING_PHASE_4A"
        if self.mas_enabled:
            payload["phase"] = "LIVE_MAS_POLZA_EXPERIMENT_UI_PHASE_4B"
        elif self.diagnostics.get("mas_execution_status") == "OFFLINE_TYPED":
            payload["phase"] = "OFFLINE_TYPED_MAS_CONTRACT_PHASE_4B"
        elif self.diagnostics.get("mas_execution_status") == "LIVE_FAILED_OFFLINE_FALLBACK":
            payload["phase"] = "LIVE_MAS_FAILURE_OFFLINE_FALLBACK_PHASE_4B"
        if self.provider_status.get("name") == "team_surrogate":
            payload["phase"] = "KT2_PROVISIONAL_SURROGATE_INTEGRATION_PHASE_5"
        payload["core_integration_ready"] = True
        payload["sparse_hierarchical_optimizer_ready"] = True
        payload["core_ready"] = self.flags.get("core_ready", True)
        payload["optimizer_ready"] = self.flags.get("optimizer_ready", True)
        payload["historical_priors_ready"] = self.flags.get("historical_priors_ready", True)
        payload["search_plan_executability_ready"] = self.flags.get("search_plan_executability_ready", True)
        payload["live_llm_ready"] = self.flags.get("live_llm_ready", self.mas_enabled)
        payload["mas_ready"] = self.flags.get("mas_ready", self.mas_enabled)
        payload["provider_status"] = self.provider_status
        payload["warnings"] = list(self.warnings)
        payload["mas_enabled"] = self.mas_enabled
        payload["llm_provenance"] = to_jsonable(self.llm_provenance)
        payload["llm_diagnostics"] = to_jsonable(self.llm_diagnostics)
        payload["mas_decision"] = to_jsonable(self.mas_decision)
        payload["agent_trace"] = to_jsonable(self.agent_trace)
        payload["decision_explanation"] = to_jsonable(self.explanation_details)
        payload["candidate_change_summary"] = to_jsonable(self.candidate_change_summary)
        payload["scenario_inspector"] = to_jsonable(self.scenario_inspector)
        payload["timestamp"] = self.timestamp
        payload["scenario_config_hash"] = self.scenario_config_hash
        payload["seed"] = self.seed
        payload["runtime_ms"] = self.runtime_ms
        payload["schedule_hash"] = self.schedule_hash
        payload["live_llm_provider_ready"] = self.mas_enabled and bool(self.llm_provenance)
        payload["real_llm_mas_ready"] = self.mas_enabled and bool(self.agent_trace)
        payload["team_surrogate_slot_ready"] = True
        payload["team_surrogate_provider_ready"] = self.flags.get("team_surrogate_provider_ready", False)
        payload["real_surrogate_inference_ready"] = self.flags.get("real_surrogate_inference_ready", False)
        payload["real_surrogate_e2e_ready"] = self.flags.get("real_surrogate_e2e_ready", False)
        payload["economics"] = to_jsonable(self.economics)
        payload["replay"] = to_jsonable(self.replay)
        reference = to_jsonable(self.reference_candidate)
        payload["reference_candidate"] = reference
        payload["verified_physical_incumbent"] = reference
        payload["predicted_winner"] = _score_separated(self.selected, "PREDICTED")
        payload["promotion_gate"] = {
            "automatic_promotion": False,
            "required_for_incumbent": "PHYSICAL_VERIFIED",
            "allowed_states": [
                "PREDICTED",
                "SCREENING",
                "PHYSICAL_VALIDATION_REQUIRED",
                "PHYSICAL_VERIFIED",
                "SUBMISSION_APPROVED",
            ],
        }
        payload["candidate_pool"] = to_jsonable(self.diagnostics.get("candidate_pool", {}))
        return payload


def _score_separated(candidate: Mapping[str, Any], state: str) -> dict[str, Any]:
    """Expose predicted and verified score slots without conflating them."""

    result = dict(candidate)
    result["candidate_state"] = result.get("candidate_state", state)
    result["predicted_score"] = result.get("predicted_chdd_m")
    result["verified_physical_score"] = result.get("verified_physical_score")
    return result


@dataclass(frozen=True, slots=True)
class RunResult:
    run_id: str
    run_dir: Path
    report_path: Path
    schedule_path: Path
    manifest_path: Path
    report: OptimizationRunReport

    @property
    def payload(self) -> dict[str, Any]:
        return self.report.to_dict()

    def to_dict(self) -> dict[str, Any]:
        return self.payload


OptimizationRunResult = RunResult
RunReport = OptimizationRunReport
