from datetime import date
import json
from pathlib import Path

from aios_track2.constraints import ConstraintConfig
from aios_track2.domain import (
    Candidate,
    ControlSchedule,
    FieldState,
    Provenance,
    ScheduleStep,
    WellControl,
    WellMode,
)
from aios_track2.optimization import (
    BeamSearchConfig,
    DEFAULT_HISTORICAL_SEARCH_PRIORS,
    HierarchicalCandidateGenerator,
    SearchBudget,
    SearchEventType,
    SearchPlan,
    RiskConfig,
)
from aios_track2.runtime import (
    ArtifactConfig,
    HorizonConfig,
    OptimizationScenario,
    ProviderConfig,
    SearchPlanCompiler,
    assess_search_plan_executability,
    ensure_executable_search_plan,
    optimize_scenario,
)
from aios_track2.mas import ProductionSearchIntent
from experiments.analyze_model_z_control_history import analyze_control_history


def _schedule() -> ControlSchedule:
    return ControlSchedule(
        tuple(
            ScheduleStep(
                date(2025, month, 1),
                (
                    WellControl("P1", WellMode.PRODUCER, 50.0),
                    WellControl("I1", WellMode.INJECTOR, 100.0),
                ),
            )
            for month in (1, 2)
        ),
        name="phase4d",
        provenance=Provenance.SYNTHETIC_MOCK,
    )


def _scenario(tmp_path: Path) -> OptimizationScenario:
    return OptimizationScenario(
        scenario_id="phase4d-synthetic",
        baseline_schedule=_schedule(),
        initial_state=FieldState(date(2025, 1, 1), ()),
        horizon=HorizonConfig(date(2025, 1, 1), 1),
        constraints=ConstraintConfig(max_producer_liquid_rate=500, max_injection_rate=500),
        provider=ProviderConfig("synthetic_mock"),
        optimizer=BeamSearchConfig(
            iterations=1,
            regional_factors=(),
            search_profile="normal",
            total_evaluation_budget=16,
        ),
        risk=RiskConfig(),
        artifacts=ArtifactConfig(output_root=tmp_path),
        region_mapping={"P1": "north", "I1": "south"},
    )


def test_schema_valid_regional_plan_is_detected_and_gets_one_deterministic_fallback(tmp_path: Path) -> None:
    scenario = _scenario(tmp_path)
    requested = SearchPlanCompiler().compile(
        scenario,
        production_intent=ProductionSearchIntent(
            candidate_wells=("P1",),
            allowed_events=(SearchEventType.PRODUCER_REGIONAL_SCALE,),
        ),
    )
    initial = assess_search_plan_executability(scenario, requested)
    resolution = ensure_executable_search_plan(scenario, requested)

    assert initial.executable is False
    assert "producer_regional_scale" in initial.reasons[0]
    assert resolution.fallback_used is True
    assert SearchEventType.RATE_PLATEAU_CHANGE in resolution.effective_plan.allowed_events
    assert resolution.effective.executable is True
    assert resolution.effective_plan.candidate_wells == ("P1",)

    result = optimize_scenario(
        scenario,
        production_intent=ProductionSearchIntent(
            candidate_wells=("P1",),
            allowed_events=(SearchEventType.PRODUCER_REGIONAL_SCALE,),
        ),
    )
    diagnostics = result.payload["optimizer_diagnostics"]
    assert diagnostics["search_plan_fallback_used"] is True
    assert diagnostics["initial_plan_executable"] is False
    assert diagnostics["generated_candidates"] > 0
    accounting = diagnostics["budget_accounting"]
    assert accounting["requested_evaluation_budget"] == 16
    assert accounting["effective_evaluation_budget"] == 16
    assert accounting["baseline_evaluations"] == 1
    assert accounting["evaluated_challengers"] == diagnostics["evaluation_budget_used"] - 1
    assert accounting["official_chdd_calls"] == diagnostics["chdd_evaluated"]
    assert any(trace["tool"] == "validate_search_plan_executability" for trace in result.payload["traces"])


def test_producer_and_injector_rate_actions_are_independently_scoped() -> None:
    plan = SearchPlan(
        candidate_wells=("P1", "I1"),
        allowed_events=(SearchEventType.RATE_PLATEAU_CHANGE,),
        producer_allowed_events=(SearchEventType.RATE_PLATEAU_CHANGE,),
        injector_allowed_events=(SearchEventType.RATE_PLATEAU_CHANGE,),
        producer_delta_candidates=(5.0,),
        injector_delta_candidates=(15.0,),
        budget=SearchBudget(max_selected_wells=8),
    )
    generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(search_profile="normal", regional_factors=()),
        search_plan=plan,
    )
    neighbors = generator.neighbors(Candidate("seed", _schedule()))
    producer_rates = {
        step.controls[0].target_rate for item in neighbors for step in item.schedule.steps
    }
    injector_rates = {
        step.controls[1].target_rate for item in neighbors for step in item.schedule.steps
    }
    assert {45.0, 55.0}.issubset(producer_rates)
    assert {85.0, 115.0}.issubset(injector_rates)
    assert any(
        item.schedule.steps[-1].controls[0].target_rate != 50.0
        and item.schedule.steps[-1].controls[1].target_rate == 100.0
        for item in neighbors
    )
    assert any(
        item.schedule.steps[-1].controls[0].target_rate == 50.0
        and item.schedule.steps[-1].controls[1].target_rate != 100.0
        for item in neighbors
    )


def test_profiles_are_typed_ordered_and_sign_symmetric() -> None:
    conservative = BeamSearchConfig(search_profile="conservative")
    normal = BeamSearchConfig(search_profile="normal")
    wide = BeamSearchConfig(search_profile="wide")
    assert conservative.search_profile.value == "conservative"
    assert normal.resolved_delta_candidates(WellMode.PRODUCER) == (5.0, 10.0)
    assert normal.resolved_delta_candidates(WellMode.INJECTOR) == (5.0, 10.0, 15.0, 20.0)
    assert set(wide.resolved_delta_candidates(WellMode.INJECTOR)).issuperset(
        normal.resolved_delta_candidates(WellMode.INJECTOR)
    )
    assert set(conservative.resolved_delta_candidates(WellMode.PRODUCER)).issubset(
        normal.resolved_delta_candidates(WellMode.PRODUCER)
    )
    assert DEFAULT_HISTORICAL_SEARCH_PRIORS.producer_delta_counts == {
        5.0: 76,
        10.0: 39,
        15.0: 1,
    }


def test_historical_analysis_reproduces_verified_control_stats() -> None:
    path = Path("external/organizer/model_z/original/extracted/Model_Z/Model_Z_sch.inc")
    result = analyze_control_history(path)
    assert result["monthly_steps"] == 224
    assert result["same_mode_pairs"] == {"pairs": 31197, "unchanged": 30788, "changed": 409}
    assert result["producer_delta_distribution"] == {"5.0": 76, "10.0": 39, "15.0": 1}
    assert result["injector_delta_distribution"] == {
        "5.0": 77,
        "10.0": 11,
        "15.0": 13,
        "20.0": 13,
        "25.0": 5,
        "35.0": 1,
        "95.0": 2,
    }


def test_run_report_keeps_fallback_diagnostics_stable_json(tmp_path: Path) -> None:
    payload = optimize_scenario(_scenario(tmp_path)).to_dict()
    first = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    second = json.dumps(json.loads(first), sort_keys=True, ensure_ascii=False)
    assert first == second
    assert payload["search_plan"]["search_profile"] == "normal"
    assert payload["historical_priors_ready"] is True
    assert payload["search_plan_executability_ready"] is True
