from datetime import date

import numpy as np

from aios_track2.constraints import ConstraintConfig, ConstraintEngine
from aios_track2.domain import (
    Candidate,
    ControlSchedule,
    FieldState,
    Provenance,
    ScheduleStep,
    WellControl,
    WellMode,
)
from aios_track2.economics import OfficialChddAdapter
from aios_track2.optimization import (
    BeamSearchConfig,
    BeamSearchOptimizer,
    CandidateEvaluator,
    DifferentialEvolution,
    EvaluationStatus,
    HierarchicalCandidateGenerator,
    RiskConfig,
    RiskDiagnostics,
)
from aios_track2.simulator import SyntheticDeclineProvider


def _state() -> FieldState:
    return FieldState(date(2025, 1, 1), ())


def _candidate(rate: float = 50) -> Candidate:
    return Candidate(
        "seed",
        ControlSchedule(
            (ScheduleStep(date(2025, 1, 1), (WellControl("1", WellMode.PRODUCER, rate),)),),
            name="synthetic",
            provenance=Provenance.SYNTHETIC_MOCK,
        ),
    )


def _evaluator(*, risk_config: RiskConfig | None = None) -> CandidateEvaluator:
    return CandidateEvaluator(
        SyntheticDeclineProvider(),
        ConstraintEngine(ConstraintConfig(max_injection_rate=300)),
        OfficialChddAdapter(),
        risk_config=risk_config,
    )


def test_candidate_evaluation_exposes_mock_provenance_and_official_economics() -> None:
    evaluation = _evaluator().evaluate(_candidate(), _state())
    assert evaluation.status is EvaluationStatus.SCORED
    assert evaluation.predicted_chdd_m is not None
    assert evaluation.economic_value_status == "synthetic_mock_not_model_z"
    assert evaluation.chdd is not None
    assert evaluation.chdd.provenance == "official-organizer-python"


def test_risk_penalty_is_visible_in_score() -> None:
    evaluator = _evaluator(risk_config=RiskConfig(uncertainty_penalty=2, ood_penalty=3))
    baseline = evaluator.evaluate(_candidate(), _state())
    risky = evaluator.evaluate(
        _candidate(),
        _state(),
        risk=RiskDiagnostics(ensemble_disagreement=4, ood_score=5, ood_threshold=2),
    )
    assert baseline.predicted_chdd_m == risky.predicted_chdd_m
    assert baseline.risk_adjusted_score - risky.risk_adjusted_score == 17


def test_hard_constraint_rejects_before_provider_call() -> None:
    class MustNotRun:
        name = "must-not-run"
        provenance = Provenance.SYNTHETIC_MOCK

        def predict(self, state, schedule):  # pragma: no cover - failure is the assertion
            raise AssertionError("provider was called for a hard-rejected candidate")

    schedule = ControlSchedule(
        (
            ScheduleStep(date(2025, 1, 1), (WellControl("1", WellMode.PRODUCER, 10),)),
            ScheduleStep(date(2025, 2, 1), (WellControl("1", WellMode.INJECTOR, 10),)),
        )
    )
    evaluator = CandidateEvaluator(
        MustNotRun(),
        ConstraintEngine(
            ConstraintConfig(max_injection_rate=300, allow_producer_to_injector_conversion=False)
        ),
        OfficialChddAdapter(),
    )
    result = evaluator.evaluate(Candidate("invalid", schedule), _state())
    assert result.status is EvaluationStatus.REJECTED
    assert result.predicted_chdd_m is None


def test_beam_search_improves_supported_synthetic_objective() -> None:
    generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(beam_width=3, iterations=2, rate_step=10, regional_factors=(1.1,))
    )
    best, history = BeamSearchOptimizer(generator).optimize(_candidate(), _state(), _evaluator())
    assert len(history) > 1
    assert best.status is EvaluationStatus.SCORED
    assert best.risk_adjusted_score > history[0].risk_adjusted_score
    assert best.economic_value_status == "synthetic_mock_not_model_z"


def test_differential_evolution_is_reproducible_on_sphere() -> None:
    optimizer = DifferentialEvolution(population_size=16, generations=80, seed=11)
    first = optimizer.minimize(lambda vector: float(np.sum(vector**2)), [(-5, 5), (-5, 5)])
    second = optimizer.minimize(lambda vector: float(np.sum(vector**2)), [(-5, 5), (-5, 5)])
    assert first.objective < 1e-8
    assert np.allclose(first.vector, second.vector)
    assert first.evaluations == 16 * 81
