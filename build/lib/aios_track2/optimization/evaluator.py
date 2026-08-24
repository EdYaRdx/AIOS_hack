from __future__ import annotations

from math import inf

from aios_track2.constraints import ConstraintEngine
from aios_track2.domain import Candidate, FieldState, Provenance
from aios_track2.economics import OfficialChddAdapter
from aios_track2.simulator.base import TrajectoryProvider

from .models import CandidateEvaluation, EvaluationStatus, RiskConfig, RiskDiagnostics


class CandidateEvaluator:
    def __init__(
        self,
        trajectory_provider: TrajectoryProvider,
        constraint_engine: ConstraintEngine,
        chdd: OfficialChddAdapter,
        *,
        risk_config: RiskConfig | None = None,
    ) -> None:
        self.trajectory_provider = trajectory_provider
        self.constraint_engine = constraint_engine
        self.chdd = chdd
        self.risk_config = risk_config or RiskConfig()

    def evaluate(
        self,
        candidate: Candidate,
        state: FieldState,
        *,
        risk: RiskDiagnostics | None = None,
    ) -> CandidateEvaluation:
        supplied_risk = risk
        risk = risk or RiskDiagnostics()
        report = self.constraint_engine.evaluate_and_repair(candidate.schedule)
        if not report.feasible:
            return CandidateEvaluation(candidate, EvaluationStatus.REJECTED, report, risk=risk)

        repaired_candidate = Candidate(
            candidate.candidate_id,
            report.schedule,
            parent_id=candidate.parent_id,
            metadata=candidate.metadata,
        )
        try:
            trajectory = self.trajectory_provider.predict(state, report.schedule)
            if supplied_risk is None:
                risk = RiskDiagnostics(
                    ensemble_disagreement=float(trajectory.metadata.get("ensemble_disagreement", 0.0)),
                    ood_score=float(trajectory.metadata.get("ood_score", 0.0)),
                    ood_threshold=trajectory.metadata.get("ood_threshold"),
                    trust_region_distance=float(trajectory.metadata.get("trust_region_distance", 0.0)),
                )
            records = self.chdd.records_from_trajectory(trajectory)
            chdd_result = self.chdd.evaluate(records, name=candidate.candidate_id)
        except Exception as exc:  # boundary converts provider/evaluator failures into evidence
            return CandidateEvaluation(
                repaired_candidate,
                EvaluationStatus.FAILED,
                report,
                risk=risk,
                error=f"{type(exc).__name__}: {exc}",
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
            trajectory,
            chdd_result,
            risk,
            score,
            value_status,
        )
