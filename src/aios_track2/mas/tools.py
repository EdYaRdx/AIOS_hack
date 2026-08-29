from __future__ import annotations

from dataclasses import dataclass

from aios_track2.domain import Candidate, FieldState
from aios_track2.optimization import BeamSearchOptimizer, CandidateEvaluation, CandidateEvaluator

from .schemas import AgentRole, CandidateSummary, ToolTrace


@dataclass(frozen=True, slots=True)
class OptimizationToolOutput:
    best: CandidateEvaluation
    history: tuple[CandidateEvaluation, ...]
    trace: ToolTrace


class NumericalPlanningTools:
    """Structured boundary; agents never mutate numerical state through prose."""

    def __init__(self, optimizer: BeamSearchOptimizer, evaluator: CandidateEvaluator) -> None:
        self.optimizer = optimizer
        self.evaluator = evaluator

    def diagnose(self, candidate: Candidate, state: FieldState) -> tuple[CandidateEvaluation, ToolTrace]:
        evaluation = self.evaluator.evaluate(candidate, state)
        summary = CandidateSummary.from_evaluation(evaluation)
        trace = ToolTrace(
            AgentRole.CONSTRAINT_SAFETY,
            "evaluate_candidate",
            evaluation.status.value,
            {
                "candidate_id": summary.candidate_id,
                "feasible": summary.feasible,
                "validation_ready": summary.validation_ready,
                "repairs": summary.repairs,
                "violations": summary.violations,
            },
        )
        return evaluation, trace

    def optimize(
        self,
        candidate: Candidate,
        state: FieldState,
        *,
        initial_evaluation: CandidateEvaluation | None = None,
    ) -> OptimizationToolOutput:
        best, history = self.optimizer.optimize(
            candidate,
            state,
            self.evaluator,
            initial_evaluation=initial_evaluation,
        )
        trace = ToolTrace(
            AgentRole.FIELD_COORDINATOR,
            "hierarchical_candidate_optimization",
            best.status.value,
            {
                "initial_candidate_id": candidate.candidate_id,
                "selected_candidate_id": best.candidate.candidate_id,
                "evaluated_candidates": len(history),
            },
        )
        return OptimizationToolOutput(best, history, trace)

    @staticmethod
    def verify(evaluation: CandidateEvaluation) -> ToolTrace:
        accepted = evaluation.status.value == "scored" and evaluation.constraint_report.feasible
        return ToolTrace(
            AgentRole.ECONOMICS_VERIFICATION,
            "verify_economics_and_provenance",
            "accepted" if accepted else "rejected",
            {
                "candidate_id": evaluation.candidate.candidate_id,
                "official_chdd_used": evaluation.chdd is not None,
                "economic_value_status": evaluation.economic_value_status,
                "high_fidelity_verified": evaluation.economic_value_status == "high_fidelity_verified",
            },
        )
