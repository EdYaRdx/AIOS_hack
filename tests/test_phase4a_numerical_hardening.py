from __future__ import annotations

from dataclasses import replace
from datetime import date
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from aios_track2.constraints import ConstraintConfig, ConstraintEngine
from aios_track2.domain import (
    Candidate,
    ControlSchedule,
    FieldState,
    Provenance,
    ScheduleStep,
    Trajectory,
    TrajectoryPoint,
    WellControl,
    WellMode,
)
from aios_track2.economics import ChddRuntimeConfig, OfficialChddAdapter
from aios_track2.mas import AiosAgentTools, InjectionSearchIntent, ProductionSearchIntent
from aios_track2.optimization import (
    BeamSearchConfig,
    BeamSearchOptimizer,
    CandidateEvaluator,
    HierarchicalCandidateGenerator,
    RiskConfig,
    SearchEventType,
    SearchPlan,
)
from aios_track2.runtime import (
    ArtifactConfig,
    HorizonConfig,
    OptimizationScenario,
    ProviderConfig,
    SearchPlanCompiler,
    load_optimization_scenario,
    optimize_scenario,
)
from aios_track2.runtime.report import npv_change_percent
from aios_track2.simulator import (
    SimulatorStatus,
    KnownStubTrajectoryProvider,
    KnownTrajectoryCase,
    SyntheticDeclineProvider,
    TrajectoryDuplicatePointError,
    TrajectoryHorizonMismatchError,
    TrajectoryValidator,
)


def _schedule() -> ControlSchedule:
    return ControlSchedule(
        tuple(
            ScheduleStep(
                date(2025, month, 1),
                (
                    WellControl("P1", WellMode.PRODUCER, 50),
                    WellControl("I1", WellMode.INJECTOR, 100),
                ),
            )
            for month in (1, 2, 3)
        ),
        provenance=Provenance.SYNTHETIC_MOCK,
    )


def _scenario(tmp_path: Path, *, economic: ChddRuntimeConfig | None = None) -> OptimizationScenario:
    return OptimizationScenario(
        scenario_id="phase4a",
        baseline_schedule=_schedule(),
        initial_state=FieldState(date(2025, 1, 1), ()),
        horizon=HorizonConfig(date(2025, 1, 1), 1),
        evaluation_horizon=HorizonConfig(date(2025, 1, 1), 2),
        constraints=ConstraintConfig(max_producer_liquid_rate=500, max_injection_rate=500),
        provider=ProviderConfig("synthetic_mock"),
        optimizer=BeamSearchConfig(iterations=1, regional_factors=(), rate_step=10),
        risk=RiskConfig(),
        artifacts=ArtifactConfig(output_root=tmp_path),
        region_mapping={"P1": "north", "I1": "north"},
        economic=economic or ChddRuntimeConfig(),
    )


class RecordingSyntheticProvider(SyntheticDeclineProvider):
    def __init__(self) -> None:
        super().__init__()
        self.invocation_count = 0
        self.calls: list[ControlSchedule] = []

    def predict(self, state: FieldState, schedule: ControlSchedule) -> Trajectory:
        self.invocation_count += 1
        self.calls.append(schedule)
        return super().predict(state, schedule)


class MissingPointProvider:
    name = "missing-point-provider"
    provenance = Provenance.SYNTHETIC_MOCK

    def status(self) -> SimulatorStatus:
        return SimulatorStatus(True, False, self.provenance, "test provider")

    def predict(self, state: FieldState, schedule: ControlSchedule) -> Trajectory:
        del state, schedule
        return Trajectory(
            (
                TrajectoryPoint(
                    date(2025, 1, 1),
                    "P1",
                    WellMode.PRODUCER,
                    wlpr=50,
                    womr=10,
                    monthly_liquid=1550,
                    monthly_oil=310,
                ),
            ),
            provider=self.name,
            provenance=self.provenance,
            metadata={
                "provider_version": "test-v1",
                "model_version": "test-model",
                "dataset_version": "test-data",
            },
        )


class CountingChdd:
    def __init__(self) -> None:
        self.records_calls = 0
        self.evaluate_calls = 0

    def records_from_trajectory(self, trajectory: Trajectory):
        self.records_calls += 1
        return [{"trajectory": trajectory}]

    def evaluate(self, records, **kwargs):  # pragma: no cover - invalid path must stop earlier
        self.evaluate_calls += 1
        raise AssertionError("CHDD must not run for invalid trajectory")


def test_economic_config_reaches_official_adapter_and_changes_result() -> None:
    trajectory = SyntheticDeclineProvider().predict(FieldState(date(2025, 1, 1), ()), _schedule())
    default_adapter = OfficialChddAdapter()
    explicit_adapter = OfficialChddAdapter(
        runtime_config=ChddRuntimeConfig(
            calculation_start_date="2025-01-01",
            assumptions={"oilPriceRubT": 1.0},
        )
    )
    records = default_adapter.records_from_trajectory(trajectory)
    default_result = default_adapter.evaluate(records, start_date="2025-01-01")
    explicit_result = explicit_adapter.evaluate(records)

    assert explicit_result.total_chdd_m != default_result.total_chdd_m
    assert explicit_adapter.effective_configuration()["source"] == "scenario_inline"
    assert explicit_adapter.effective_configuration()["assumptions"]["oilPriceRubT"] == 1.0
    assert explicit_adapter.effective_configuration()["calculation_start_date"] == "2025-01-01"


def test_trajectory_validator_blocks_chdd_and_retains_typed_failure() -> None:
    chdd = CountingChdd()
    evaluator = CandidateEvaluator(
        MissingPointProvider(),
        ConstraintEngine(ConstraintConfig(max_injection_rate=500)),
        chdd,
        evaluation_start=date(2025, 1, 1),
        evaluation_end=date(2025, 2, 1),
    )
    result = evaluator.evaluate(Candidate("invalid-trajectory", _schedule()), FieldState(date(2025, 1, 1), ()))

    assert result.status.value == "failed"
    assert result.failure_type == "TRAJECTORY_MISSING_POINT"
    assert result.trajectory_validated is False
    assert result.trajectory is not None
    assert result.trajectory.metadata["provider_version"] == "test-v1"
    assert chdd.records_calls == 0
    assert chdd.evaluate_calls == 0


def test_optimizer_continues_after_failed_candidate_evaluation() -> None:
    baseline = _schedule()
    baseline_trajectory = SyntheticDeclineProvider().predict(FieldState(date(2025, 1, 1), ()), baseline)
    provider = KnownStubTrajectoryProvider(
        (
            KnownTrajectoryCase(
                tuple(control for step in baseline.steps for control in step.controls),
                baseline_trajectory,
            ),
        )
    )
    evaluator = CandidateEvaluator(
        provider,
        ConstraintEngine(ConstraintConfig(max_injection_rate=500)),
        OfficialChddAdapter(),
    )
    optimizer = BeamSearchOptimizer(
        HierarchicalCandidateGenerator(BeamSearchConfig(iterations=1, regional_factors=(), rate_step=10))
    )

    best, history = optimizer.optimize(
        Candidate("baseline", baseline),
        FieldState(date(2025, 1, 1), ()),
        evaluator,
    )

    assert best.status.value == "scored"
    assert any(item.status.value == "failed" for item in history)
    assert provider.invocation_count > 1


def test_trajectory_validator_rejects_duplicate_and_out_of_horizon_points() -> None:
    point = TrajectoryPoint(date(2025, 1, 1), "P1", WellMode.PRODUCER)
    metadata = {"provider_version": "v", "model_version": "m", "dataset_version": "d"}
    validator = TrajectoryValidator()
    duplicate = SimpleNamespace(
        points=(point, point), provider="provider", provenance=Provenance.SYNTHETIC_MOCK, metadata=metadata
    )
    outside = Trajectory(
        (TrajectoryPoint(date(2025, 2, 1), "P1", WellMode.PRODUCER),),
        provider="provider",
        provenance=Provenance.SYNTHETIC_MOCK,
        metadata=metadata,
    )

    with pytest.raises(TrajectoryDuplicatePointError):
        validator.validate(duplicate, expected_points=((date(2025, 1, 1), "P1"),))
    with pytest.raises(TrajectoryHorizonMismatchError):
        validator.validate(outside, expected_points=((date(2025, 1, 1), "P1"),))


def test_evaluation_horizon_is_provider_window_and_optimization_horizon_is_search_window(tmp_path: Path) -> None:
    provider = RecordingSyntheticProvider()
    result = optimize_scenario(_scenario(tmp_path), provider=provider)

    assert provider.calls
    assert all(step.date in {date(2025, 1, 1), date(2025, 2, 1)} for schedule in provider.calls for step in schedule.steps)
    assert result.payload["optimization_horizon"] == {
        "start": "2025-01-01",
        "months": 1,
        "end": "2025-02-01",
    }
    assert result.payload["evaluation_horizon"] == {
        "start": "2025-01-01",
        "months": 2,
        "end": "2025-03-01",
    }
    assert result.payload["not_validation_ready"] is True
    assert result.payload["validation_status"] == "NOT_VALIDATION_READY"
    assert result.payload["submission_ready"] is False


def test_run_report_exposes_explicit_economic_configuration(tmp_path: Path) -> None:
    result = optimize_scenario(
        _scenario(
            tmp_path,
            economic=ChddRuntimeConfig(assumptions={"oilPriceRubT": 1.0}),
        )
    )

    assert result.report.economic_configuration["source"] == "scenario_inline"
    assert result.report.economic_configuration["assumptions"]["oilPriceRubT"] == 1.0
    assert result.report.baseline_economic_value_status == "synthetic_mock_not_model_z"
    assert result.report.optimized_economic_value_status == "synthetic_mock_not_model_z"


def test_facade_run_uses_one_injected_provider_instance(tmp_path: Path) -> None:
    provider = RecordingSyntheticProvider()
    tools = AiosAgentTools(_scenario(tmp_path), provider=provider)
    result = tools.run_optimization()

    assert provider.invocation_count > 0
    assert result.report.provider_invocation_count == provider.invocation_count
    assert all(call is not None for call in provider.calls)


def test_compiled_production_and_injection_events_do_not_cross_roles() -> None:
    scenario = _scenario(Path("outputs"))
    plan = SearchPlanCompiler().compile(
        scenario,
        production_intent=ProductionSearchIntent(candidate_wells=("P1",)),
        injection_intent=InjectionSearchIntent(candidate_wells=("I1",)),
    )
    generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(iterations=1, regional_factors=(), rate_step=10),
        regions=scenario.region_mapping,
        search_plan=plan,
    )
    baseline = _schedule()

    for neighbor in generator.neighbors(Candidate("seed", baseline)):
        event = neighbor.metadata["events"][0]
        changed = {
            control.well_id
            for before, after in zip(baseline.steps, neighbor.schedule.steps, strict=True)
            for control, updated in zip(before.controls, after.controls, strict=True)
            if control != updated
        }
        if event["event_type"] in {"stop", "rate_plateau_change"}:
            assert changed == {event["well_id"]}


def test_regional_conversion_and_start_scopes_are_role_isolated() -> None:
    regional_plan = SearchPlan(
        target_regions=("north",),
        start_date=date(2025, 1, 1),
        window_months=1,
        allowed_events=(SearchEventType.REGIONAL_SCALE,),
        producer_allowed_events=(SearchEventType.REGIONAL_SCALE,),
        injector_allowed_events=(),
    )
    regional_generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(regional_factors=(1.1,), iterations=1),
        regions={"P1": "north", "I1": "north"},
        search_plan=regional_plan,
    )
    regional = regional_generator.neighbors(Candidate("regional", _schedule()))[0]
    assert regional.schedule.steps[0].controls[0].target_rate == pytest.approx(55)
    assert regional.schedule.steps[0].controls[1].target_rate == 100

    conversion_plan = SearchPlan(
        start_date=date(2025, 1, 1),
        window_months=1,
        allowed_events=(SearchEventType.PRODUCER_TO_INJECTOR,),
        producer_allowed_events=(SearchEventType.PRODUCER_TO_INJECTOR,),
    )
    conversion_generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(allow_conversion=True, regional_factors=(), iterations=1),
        search_plan=conversion_plan,
    )
    converted = conversion_generator.neighbors(Candidate("conversion", _schedule()))[0]
    assert converted.schedule.steps[0].controls[0].mode is WellMode.INJECTOR
    assert converted.schedule.steps[0].controls[1].mode is WellMode.INJECTOR
    start_plan = SearchPlan(
        allowed_events=(SearchEventType.START,),
        producer_allowed_events=(SearchEventType.START,),
        injector_allowed_events=(),
    )
    start_generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(regional_factors=(), iterations=1),
        search_plan=start_plan,
    )
    assert start_generator._role_allows(SearchEventType.START, WellMode.PRODUCER)
    assert not start_generator._role_allows(SearchEventType.START, WellMode.INJECTOR)
    assert not start_generator.neighbors(Candidate("start", _schedule()))


def test_npv_percentage_semantics_are_explicit_for_all_baseline_signs() -> None:
    assert npv_change_percent(100.0, 125.0) == (25.0, "computed_positive_baseline", 25.0)
    assert npv_change_percent(-100.0, -75.0) == (None, "undefined_negative_baseline", None)
    assert npv_change_percent(0.0, 25.0) == (None, "undefined_zero_baseline", None)
    assert npv_change_percent(None, 25.0) == (None, "unavailable", None)


def test_scenario_rejects_invalid_horizon_combinations() -> None:
    scenario = _scenario(Path("outputs"))

    with pytest.raises(ValueError, match="contained in evaluation horizon"):
        replace(scenario, horizon=HorizonConfig(date(2025, 1, 1), 3))
    with pytest.raises(ValueError, match="does not cover evaluation horizon"):
        replace(scenario, evaluation_horizon=HorizonConfig(date(2025, 1, 1), 4))


def test_json_loader_reads_split_horizons(tmp_path: Path) -> None:
    payload = {
        "scenario_id": "split-horizon-json",
        "optimization_horizon": {"start": "2025-01-01", "months": 1},
        "evaluation_horizon": {"start": "2025-01-01", "months": 2},
        "baseline_schedule": {
            "provenance": "synthetic_mock",
            "steps": [
                {"date": "2025-01-01", "controls": [{"well_id": "P1", "mode": "producer", "target_rate": 50}]},
                {"date": "2025-02-01", "controls": [{"well_id": "P1", "mode": "producer", "target_rate": 50}]},
            ],
        },
        "initial_state": {"date": "2025-01-01", "wells": []},
        "constraints": {"max_injection_rate": 300},
        "provider": {"type": "synthetic_mock"},
        "optimizer": {"regional_factors": []},
        "risk": {},
        "economic": {"calculation_start_date": "2025-01-01", "assumptions": {"oilPriceRubT": 1}},
        "artifacts": {"output_root": str(tmp_path / "runs")},
    }
    path = tmp_path / "scenario.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    scenario = load_optimization_scenario(path)

    assert scenario.optimization_horizon.months == 1
    assert scenario.evaluation_horizon.months == 2
    assert scenario.economic.calculation_start_date == "2025-01-01"
    assert scenario.economic.assumptions["oilPriceRubT"] == 1
