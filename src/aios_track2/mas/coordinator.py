from __future__ import annotations

from .schemas import CandidateSummary, CoordinationDecision, CoordinationRequest, ToolTrace, AgentRole
from .tools import NumericalPlanningTools


class OfflineFieldCoordinator:
    """Deterministic coordinator usable without an external LLM."""

    def __init__(self, tools: NumericalPlanningTools) -> None:
        self.tools = tools

    def coordinate(self, request: CoordinationRequest) -> CoordinationDecision:
        initial, diagnostic_trace = self.tools.diagnose(request.initial_candidate, request.field_state)
        optimization = self.tools.optimize(
            initial.candidate,
            request.field_state,
            initial_evaluation=initial,
        )
        verification_trace = self.tools.verify(optimization.best)
        summary = CandidateSummary.from_evaluation(optimization.best)
        accepted = (
            summary.status == "scored"
            and summary.feasible
            and summary.predicted_chdd_m is not None
        )
        planning_trace = ToolTrace(
            AgentRole.PRODUCTION_PLANNING,
            "request_candidate_search",
            "completed",
            {"objective": request.objective, "direct_rates_generated_by_agent": False},
        )
        injection_trace = ToolTrace(
            AgentRole.INJECTION_PPD_PLANNING,
            "review_injection_controls",
            "completed",
            {"structured_only": True, "direct_rates_generated_by_agent": False},
        )
        explanation = self._explain(summary, accepted)
        return CoordinationDecision(
            request_id=request.request_id,
            accepted=accepted,
            selected=summary,
            alternatives_considered=len(optimization.history),
            explanation=explanation,
            selected_candidate=optimization.best.candidate,
            traces=(planning_trace, injection_trace, diagnostic_trace, optimization.trace, verification_trace),
            baseline_evaluation=initial,
            history=optimization.history,
        )

    @staticmethod
    def _explain(summary: CandidateSummary, accepted: bool) -> str:
        if not accepted:
            return (
                f"Candidate {summary.candidate_id} was not accepted: status={summary.status}, "
                f"feasible={summary.feasible}, error={summary.error or 'none'}."
            )
        qualifier = {
            "high_fidelity_verified": "high-fidelity verified",
            "predicted_unverified_by_model_z": "predicted and unverified by Model Z",
            "synthetic_mock_not_model_z": "synthetic/mock and not a Model Z result",
        }.get(summary.economic_value_status, summary.economic_value_status)
        return (
            f"Selected {summary.candidate_id} after deterministic numerical search. "
            f"The official CHDD evaluator scored the provider trajectory; the economic value is {qualifier}. "
            f"Repairs={summary.repairs}, violations={summary.violations}."
        )
