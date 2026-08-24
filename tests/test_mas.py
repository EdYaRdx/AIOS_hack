from datetime import date

from aios_track2.constraints import ConstraintConfig, ConstraintEngine
from aios_track2.domain import Candidate, ControlSchedule, FieldState, Provenance, ScheduleStep, WellControl, WellMode
from aios_track2.economics import OfficialChddAdapter
from aios_track2.mas import (
    CoordinatorAction,
    CoordinatorDirective,
    CoordinationRequest,
    NumericalPlanningTools,
    OfflineFieldCoordinator,
    ToolDrivenLlmCoordinator,
)
from aios_track2.optimization import BeamSearchConfig, BeamSearchOptimizer, CandidateEvaluator, HierarchicalCandidateGenerator
from aios_track2.simulator import SyntheticDeclineProvider


def test_offline_coordinator_uses_structured_numerical_tools() -> None:
    candidate = Candidate(
        "seed",
        ControlSchedule(
            (ScheduleStep(date(2025, 1, 1), (WellControl("1", WellMode.PRODUCER, 50),)),),
            provenance=Provenance.SYNTHETIC_MOCK,
        ),
    )
    evaluator = CandidateEvaluator(
        SyntheticDeclineProvider(),
        ConstraintEngine(ConstraintConfig(max_injection_rate=300)),
        OfficialChddAdapter(),
    )
    tools = NumericalPlanningTools(
        BeamSearchOptimizer(
            HierarchicalCandidateGenerator(
                BeamSearchConfig(beam_width=2, iterations=1, rate_step=10, regional_factors=(1.1,))
            )
        ),
        evaluator,
    )
    decision = OfflineFieldCoordinator(tools).coordinate(
        CoordinationRequest("request-1", candidate, FieldState(date(2025, 1, 1), ()))
    )
    assert decision.accepted
    assert decision.mode == "offline_deterministic"
    assert decision.selected.economic_value_status == "synthetic_mock_not_model_z"
    assert len(decision.traces) == 5
    assert all(trace.details.get("direct_rates_generated_by_agent") is not True for trace in decision.traces)
    assert "not a Model Z result" in decision.explanation


def test_optional_reasoner_can_choose_tools_but_not_numerical_controls() -> None:
    class FakeReasoner:
        def plan(self, context):
            return CoordinatorDirective(
                context.request_id,
                (
                    CoordinatorAction.REQUEST_DIAGNOSTICS,
                    CoordinatorAction.REQUEST_OPTIMIZATION,
                    CoordinatorAction.REQUEST_VERIFICATION,
                ),
                ("compare_feasibility",),
            )

    candidate = Candidate(
        "seed",
        ControlSchedule(
            (ScheduleStep(date(2025, 1, 1), (WellControl("1", WellMode.PRODUCER, 50),)),),
            provenance=Provenance.SYNTHETIC_MOCK,
        ),
    )
    evaluator = CandidateEvaluator(
        SyntheticDeclineProvider(),
        ConstraintEngine(ConstraintConfig(max_injection_rate=300)),
        OfficialChddAdapter(),
    )
    offline = OfflineFieldCoordinator(
        NumericalPlanningTools(
            BeamSearchOptimizer(
                HierarchicalCandidateGenerator(
                    BeamSearchConfig(beam_width=2, iterations=1, rate_step=10, regional_factors=(1.1,))
                )
            ),
            evaluator,
        )
    )
    decision = ToolDrivenLlmCoordinator(offline, FakeReasoner()).coordinate(
        CoordinationRequest("llm-request", candidate, FieldState(date(2025, 1, 1), ()))
    )
    assert decision.mode == "structured_llm_tools"
    assert decision.traces[0].details["contains_numerical_controls"] is False
    assert decision.selected.economic_value_status == "synthetic_mock_not_model_z"
