from __future__ import annotations

from dataclasses import replace
from datetime import date
import hashlib
import json
from math import inf
from time import perf_counter
from typing import Any, Mapping

from aios_track2.constraints import (
    ConstraintEngine,
    TrajectoryConstraintEngine,
    audit_chdd_records,
    get_final_constraint_profile,
)
from aios_track2.domain import Candidate, ControlSchedule, FieldState, Provenance
from aios_track2.economics import OfficialChddAdapter
from aios_track2.simulator import (
    TrajectoryProvider,
    TrajectoryValidator,
)

from .models import CandidateEvaluation, EvaluationStatus, RiskConfig, RiskDiagnostics


class CandidateEvaluator:
    def __init__(
        self,
        trajectory_provider: TrajectoryProvider,
        constraint_engine: ConstraintEngine,
        chdd: OfficialChddAdapter,
        *,
        risk_config: RiskConfig | None = None,
        evaluation_start: date | None = None,
        evaluation_end: date | None = None,
        trajectory_validator: TrajectoryValidator | None = None,
        trajectory_constraint_engine: TrajectoryConstraintEngine | None = None,
        economic_context: Mapping[str, Any] | None = None,
    ) -> None:
        self.trajectory_provider = trajectory_provider
        self.constraint_engine = constraint_engine
        self.chdd = chdd
        self.risk_config = risk_config or RiskConfig()
        if (evaluation_start is None) != (evaluation_end is None):
            raise ValueError("evaluation_start and evaluation_end must be configured together")
        self.evaluation_start = evaluation_start
        self.evaluation_end = evaluation_end
        self.trajectory_validator = trajectory_validator or TrajectoryValidator()
        self.trajectory_constraint_engine = trajectory_constraint_engine or TrajectoryConstraintEngine(
            constraint_engine.config
        )
        self.economic_context = dict(economic_context or {})

    def evaluate(
        self,
        candidate: Candidate,
        state: FieldState,
        *,
        risk: RiskDiagnostics | None = None,
    ) -> CandidateEvaluation:
        started = perf_counter()
        supplied_risk = risk
        risk = risk or RiskDiagnostics()
        timings: dict[str, float] = {}
        stage_started = perf_counter()
        report = self.constraint_engine.evaluate_and_repair(candidate.schedule)
        timings["constraint_precheck_ms"] = (perf_counter() - stage_started) * 1000.0
        if not report.feasible:
            return CandidateEvaluation(candidate, EvaluationStatus.REJECTED, report, risk=risk, timings=timings)

        repaired_candidate = Candidate(
            candidate.candidate_id,
            report.schedule,
            parent_id=candidate.parent_id,
            metadata=candidate.metadata,
        )
        evaluation_schedule = self._evaluation_schedule(report.schedule)
        if not evaluation_schedule.steps:
            return CandidateEvaluation(
                repaired_candidate,
                EvaluationStatus.FAILED,
                report,
                risk=risk,
                error="TRAJECTORY_HORIZON_MISMATCH: schedule has no evaluation points",
                failure_type="TRAJECTORY_HORIZON_MISMATCH",
                timings={**timings, "candidate_total_ms": (perf_counter() - started) * 1000.0},
            )
        trajectory = None
        try:
            stage_started = perf_counter()
            trajectory = self.trajectory_provider.predict(state, evaluation_schedule)
            timings["provider_prediction_ms"] = (perf_counter() - stage_started) * 1000.0
            stage_started = perf_counter()
            self.trajectory_validator.validate(
                trajectory,
                expected_points=(
                    (step.date, control.well_id)
                    for step in evaluation_schedule.steps
                    for control in step.controls
                ),
                expected_provider=self.trajectory_provider.name,
                expected_provenance=self.trajectory_provider.provenance,
                expected_units=getattr(self.trajectory_provider, "trajectory_units", None),
            )
            timings["trajectory_validation_ms"] = (perf_counter() - stage_started) * 1000.0
            stage_started = perf_counter()
            trajectory_report = self.trajectory_constraint_engine.evaluate(trajectory)
            timings["trajectory_constraint_ms"] = (perf_counter() - stage_started) * 1000.0
            report = report.merge_trajectory(trajectory_report)
            if not trajectory_report.feasible:
                return CandidateEvaluation(
                    repaired_candidate,
                    EvaluationStatus.REJECTED,
                    report,
                    trajectory=trajectory,
                    risk=risk,
                    error="TRAJECTORY_CONSTRAINT_FAILED: predicted result violates a known constraint",
                    failure_type="TRAJECTORY_CONSTRAINT_FAILED",
                    trajectory_validated=True,
                    timings={**timings, "candidate_total_ms": (perf_counter() - started) * 1000.0},
                )
            if supplied_risk is None:
                risk = RiskDiagnostics(
                    ensemble_disagreement=float(trajectory.metadata.get("ensemble_disagreement", 0.0)),
                    ood_score=float(trajectory.metadata.get("ood_score", 0.0)),
                    ood_threshold=trajectory.metadata.get("ood_threshold"),
                    trust_region_distance=float(trajectory.metadata.get("trust_region_distance", 0.0)),
                )
            stage_started = perf_counter()
            records = self.chdd.records_from_trajectory(trajectory)
            profile = get_final_constraint_profile(self.constraint_engine.config.constraint_profile_id)
            chdd_period = audit_chdd_records(records, profile) if profile is not None else None
            if chdd_period is not None and not chdd_period["AIOS_period_only"]:
                raise ValueError("CHDD_PERIOD_VIOLATION: submitted economics must contain only the AIOS management period")
            chdd_result = self.chdd.evaluate(records, name=candidate.candidate_id)
            chdd_result = _with_economic_context(
                chdd_result,
                candidate=repaired_candidate,
                trajectory=trajectory,
                context=self.economic_context,
            )
            if chdd_period is not None:
                chdd_result = replace(
                    chdd_result,
                    basis={**dict(chdd_result.basis), "chdd_input_period": chdd_period},
                )
            timings["chdd_ms"] = (perf_counter() - stage_started) * 1000.0
        except Exception as exc:  # boundary converts provider/evaluator failures into evidence
            failure_type = getattr(exc, "code", type(exc).__name__)
            return CandidateEvaluation(
                repaired_candidate,
                EvaluationStatus.FAILED,
                report,
                trajectory=trajectory,
                risk=risk,
                error=f"{type(exc).__name__}: {exc}",
                failure_type=failure_type,
                timings={**timings, "candidate_total_ms": (perf_counter() - started) * 1000.0},
            )

        ood_excess = (
            max(0.0, risk.ood_score - risk.ood_threshold)
            if risk.ood_threshold is not None
            else risk.ood_score
        )
        penalty = (
            self.risk_config.uncertainty_penalty * risk.ensemble_disagreement
            + self.risk_config.ood_penalty * ood_excess
            + self.risk_config.trust_region_penalty * risk.trust_region_distance
        )
        score = chdd_result.total_chdd_m - penalty
        value_status = {
            Provenance.VERIFIED_HIGH_FIDELITY: "high_fidelity_verified",
            Provenance.PREDICTED: "predicted_unverified_by_model_z",
            Provenance.SYNTHETIC_MOCK: "synthetic_mock_not_model_z",
            Provenance.ORGANIZER: "organizer_source",
        }[trajectory.provenance]
        return CandidateEvaluation(
            repaired_candidate,
            EvaluationStatus.SCORED,
            report,
            trajectory=trajectory,
            chdd=chdd_result,
            risk=risk,
            risk_adjusted_score=score,
            economic_value_status=value_status,
            trajectory_validated=True,
            timings={**timings, "candidate_total_ms": (perf_counter() - started) * 1000.0},
        )

    def _evaluation_schedule(self, schedule: ControlSchedule) -> ControlSchedule:
        if self.evaluation_start is None:
            return schedule
        steps = tuple(
            step
            for step in schedule.steps
            if self.evaluation_start <= step.date < self.evaluation_end
        )
        return type(schedule)(steps, name=schedule.name, provenance=schedule.provenance)


def _with_economic_context(result, *, candidate, trajectory, context: Mapping[str, Any]):
    schedule_payload = [
        {
            "date": step.date.isoformat(),
            "controls": [
                {"well_id": control.well_id, "mode": control.mode.value, "rate": float(control.target_rate)}
                for control in step.controls
            ],
        }
        for step in candidate.schedule.steps
    ]
    schedule_hash = hashlib.sha256(
        json.dumps(schedule_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    metadata = trajectory.metadata if isinstance(trajectory.metadata, Mapping) else {}
    basis = dict(result.basis)
    basis.update({key: value for key, value in context.items() if value is not None})
    basis.update(
        {
            "candidate_id": candidate.candidate_id,
            "schedule_hash": schedule_hash,
            "trajectory": {
                "provider": trajectory.provider,
                "provenance": trajectory.provenance.value,
                "provider_version": metadata.get("provider_version"),
                "model_version": metadata.get("model_version"),
                "dataset_version": metadata.get("dataset_version"),
                "artifact_id": metadata.get("artifact_id"),
                "fidelity": metadata.get("fidelity"),
                "replay_id": metadata.get("replay_id"),
                "units": metadata.get("units"),
            },
        }
    )
    return replace(result, basis=basis)
