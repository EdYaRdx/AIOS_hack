from __future__ import annotations

from datetime import date

from aios_track2.constraints import ConstraintConfig, ConstraintEngine
from aios_track2.domain import Candidate, ControlSchedule, FieldState, Provenance, ScheduleStep, WellControl, WellMode
from aios_track2.economics import OfficialChddAdapter
from aios_track2.optimization import (
    BeamSearchConfig,
    BeamSearchOptimizer,
    CandidateEvaluator,
    EvaluationStatus,
    HierarchicalCandidateGenerator,
    SearchBudget,
    SearchEventType,
    SearchPlan,
)
from aios_track2.simulator import SyntheticDeclineProvider


class CountingSyntheticProvider(SyntheticDeclineProvider):
    def __init__(self) -> None:
        super().__init__()
        self.invocation_count = 0

    def predict(self, state, schedule):
        self.invocation_count += 1
        return super().predict(state, schedule)


def _state() -> FieldState:
    return FieldState(date(2025, 1, 1), ())


def _schedule(rate_p1: float = 50.0, rate_p2: float = 20.0) -> ControlSchedule:
    return ControlSchedule(
        (
            ScheduleStep(
                date(2025, 1, 1),
                (
                    WellControl("P1", WellMode.PRODUCER, rate_p1),
                    WellControl("P2", WellMode.PRODUCER, rate_p2),
                ),
            ),
            ScheduleStep(
                date(2025, 2, 1),
                (
                    WellControl("P1", WellMode.PRODUCER, rate_p1),
                    WellControl("P2", WellMode.PRODUCER, rate_p2),
                ),
            ),
            ScheduleStep(
                date(2025, 3, 1),
                (
                    WellControl("P1", WellMode.PRODUCER, rate_p1),
                    WellControl("P2", WellMode.PRODUCER, rate_p2),
                ),
            ),
        ),
        name="sparse-test",
        provenance=Provenance.SYNTHETIC_MOCK,
    )


def _candidate(schedule: ControlSchedule | None = None) -> Candidate:
    return Candidate("seed", schedule or _schedule())


def _evaluator(provider: SyntheticDeclineProvider | None = None) -> CandidateEvaluator:
    return CandidateEvaluator(
        provider or SyntheticDeclineProvider(),
        ConstraintEngine(ConstraintConfig(max_producer_liquid_rate=500, max_injection_rate=500)),
        OfficialChddAdapter(),
    )


def test_rate_plateau_event_changes_selected_well_across_window_without_mutating_baseline() -> None:
    plan = SearchPlan(
        candidate_wells=("P1",),
        start_date=date(2025, 1, 1),
        allowed_events=(SearchEventType.RATE_PLATEAU_CHANGE,),
        budget=SearchBudget(max_selected_wells=1),
    )
    generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(rate_step=10, regional_factors=()),
        search_plan=plan,
    )
    neighbors = generator.neighbors(_candidate())
    increased = next(item for item in neighbors if item.schedule.steps[0].controls[0].target_rate == 60.0)

    assert [step.controls[0].target_rate for step in increased.schedule.steps] == [60.0, 60.0, 60.0]
    assert [step.controls[1].target_rate for step in increased.schedule.steps] == [20.0, 20.0, 20.0]
    assert [step.controls[0].target_rate for step in _schedule().steps] == [50.0, 50.0, 50.0]
    assert increased.metadata["research_priors_are_constraints"] is False


def test_regional_search_only_changes_target_region() -> None:
    plan = SearchPlan(
        target_regions=("north",),
        start_date=date(2025, 1, 1),
        allowed_events=(SearchEventType.REGIONAL_SCALE,),
        budget=SearchBudget(max_regions=1),
    )
    generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(regional_factors=(1.1,)),
        regions={"P1": "north", "P2": "south"},
        search_plan=plan,
    )
    neighbor = generator.neighbors(_candidate())[0]
    assert [round(step.controls[0].target_rate, 10) for step in neighbor.schedule.steps] == [55.0, 55.0, 55.0]
    assert [step.controls[1].target_rate for step in neighbor.schedule.steps] == [20.0, 20.0, 20.0]


def test_selected_well_refinement_does_not_touch_unselected_wells() -> None:
    plan = SearchPlan(
        candidate_wells=("P2",),
        start_date=date(2025, 1, 1),
        allowed_events=(SearchEventType.RATE_PLATEAU_CHANGE,),
        budget=SearchBudget(max_selected_wells=1),
    )
    generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(rate_step=5, regional_factors=()),
        search_plan=plan,
    )
    increased = next(item for item in generator.neighbors(_candidate()) if item.schedule.steps[0].controls[1].target_rate == 25.0)
    assert [step.controls[0].target_rate for step in increased.schedule.steps] == [50.0, 50.0, 50.0]
    assert [step.controls[1].target_rate for step in increased.schedule.steps] == [25.0, 25.0, 25.0]


def test_research_ranges_are_search_priors_not_hard_constraints() -> None:
    result = _evaluator().evaluate(_candidate(_schedule(rate_p1=150.0)), _state())
    assert result.status is EvaluationStatus.SCORED
    assert result.constraint_report.hard_violations == ()
    assert result.candidate.schedule.steps[0].controls[0].target_rate == 150.0


def test_optimizer_cache_avoids_reevaluating_duplicate_schedule_under_same_context() -> None:
    class DuplicateGenerator(HierarchicalCandidateGenerator):
        def neighbors(self, candidate):
            self.last_generated_count = 2
            self.last_deduplicated_count = 0
            self.last_event_counts = {"rate_plateau_change": 2}
            self.last_regional_changes = 0
            self.last_selected_well_refinements = 2
            duplicate = Candidate("duplicate-a", candidate.schedule, parent_id=candidate.candidate_id)
            twin = Candidate("duplicate-b", candidate.schedule, parent_id=candidate.candidate_id)
            return (duplicate, twin)

    provider = CountingSyntheticProvider()
    optimizer = BeamSearchOptimizer(
        DuplicateGenerator(BeamSearchConfig(iterations=1, total_evaluation_budget=10, regional_factors=()))
    )
    best, history = optimizer.optimize(_candidate(), _state(), _evaluator(provider))

    assert best.status is EvaluationStatus.SCORED
    assert len(history) == 3
    assert provider.invocation_count == 1
    assert optimizer.last_diagnostics.cache_hits == 2


def test_evaluation_budget_is_respected_and_reported() -> None:
    provider = CountingSyntheticProvider()
    optimizer = BeamSearchOptimizer(
        HierarchicalCandidateGenerator(
            BeamSearchConfig(
                iterations=2,
                rate_step=10,
                regional_factors=(1.1,),
                total_evaluation_budget=2,
            )
        )
    )
    optimizer.optimize(_candidate(), _state(), _evaluator(provider))
    diagnostics = optimizer.last_diagnostics

    assert diagnostics.evaluation_budget_used == 2
    assert diagnostics.budget_exhausted is True
    assert provider.invocation_count == 2


def test_budget_accounting_separates_raw_pool_from_admitted_candidates() -> None:
    provider = CountingSyntheticProvider()
    optimizer = BeamSearchOptimizer(
        HierarchicalCandidateGenerator(
            BeamSearchConfig(
                beam_width=1,
                iterations=1,
                rate_step=5,
                regional_factors=(),
                max_discrete_candidates=2,
                max_selected_wells=1,
                total_evaluation_budget=20,
            )
        )
    )

    optimizer.optimize(_candidate(), _state(), _evaluator(provider))
    diagnostics = optimizer.last_diagnostics

    assert diagnostics.generated_candidates == 5
    assert diagnostics.unique_candidates_after_dedup == 5
    assert diagnostics.candidates_admitted_to_evaluation == 2
    assert diagnostics.evaluation_budget_used == 3
    assert diagnostics.sent_to_provider == 3
    assert diagnostics.chdd_evaluated == 3


def test_same_seed_produces_same_sparse_search_result() -> None:
    config = BeamSearchConfig(beam_width=2, iterations=2, rate_step=10, regional_factors=(1.1,), seed=7)
    first, _ = BeamSearchOptimizer(HierarchicalCandidateGenerator(config)).optimize(_candidate(), _state(), _evaluator())
    second, _ = BeamSearchOptimizer(HierarchicalCandidateGenerator(config)).optimize(_candidate(), _state(), _evaluator())

    assert first.candidate.candidate_id == second.candidate.candidate_id
    assert first.risk_adjusted_score == second.risk_adjusted_score


def test_optional_continuous_refinement_runs_without_mas_or_llm() -> None:
    config = BeamSearchConfig(
        beam_width=2,
        iterations=1,
        rate_step=5,
        regional_factors=(),
        continuous_population=4,
        continuous_iterations=1,
        total_evaluation_budget=32,
        seed=11,
    )
    optimizer = BeamSearchOptimizer(HierarchicalCandidateGenerator(config))
    best, _ = optimizer.optimize(_candidate(), _state(), _evaluator())

    assert best.status is EvaluationStatus.SCORED
    assert optimizer.last_diagnostics.continuous_refinements > 0
    assert optimizer.last_diagnostics.sent_to_provider > 0
