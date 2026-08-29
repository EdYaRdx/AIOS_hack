from __future__ import annotations

from datetime import date
import json
from pathlib import Path

import pytest

from aios_track2.constraints import ConstraintConfig
from aios_track2.domain import Candidate, ControlSchedule, FieldState, Provenance, ScheduleStep, WellControl, WellMode
from aios_track2.mas import (
    AiosAgentTools,
    ConstraintReview,
    InjectionSearchIntent,
    ProductionSearchIntent,
    SearchTimeWindow,
)
from aios_track2.optimization import (
    BeamSearchConfig,
    HierarchicalCandidateGenerator,
    SearchBudget,
    SearchEventType,
    SearchPlan,
)
from aios_track2.runtime import ArtifactConfig, HorizonConfig, OptimizationScenario, ProviderConfig, SearchPlanCompiler, load_optimization_scenario, optimize_scenario
from aios_track2.optimization import RiskConfig


def _schedule() -> ControlSchedule:
    return ControlSchedule(
        tuple(
            ScheduleStep(
                date(2025, month, 1),
                (
                    WellControl("P1", WellMode.PRODUCER, 50),
                    WellControl("I1", WellMode.INJECTOR, 100),
                    WellControl("P2", WellMode.PRODUCER, 20),
                ),
            )
            for month in (1, 2, 3)
        ),
        name="phase3a",
        provenance=Provenance.SYNTHETIC_MOCK,
    )


def _scenario(tmp_path: Path) -> OptimizationScenario:
    return OptimizationScenario(
        scenario_id="phase3a-synthetic",
        baseline_schedule=_schedule(),
        initial_state=FieldState(date(2025, 1, 1), ()),
        horizon=HorizonConfig(date(2025, 1, 1), 2),
        constraints=ConstraintConfig(max_producer_liquid_rate=500, max_injection_rate=500),
        provider=ProviderConfig("synthetic_mock"),
        optimizer=BeamSearchConfig(
            iterations=1,
            regional_factors=(1.1,),
            producer_regional_factors=(1.2,),
            injector_regional_factors=(1.3,),
        ),
        risk=RiskConfig(),
        artifacts=ArtifactConfig(output_root=tmp_path),
        region_mapping={"P1": "north", "I1": "south", "P2": "north"},
    )


def test_compiler_wires_targets_horizon_and_capabilities() -> None:
    scenario = _scenario(Path("outputs"))
    plan = SearchPlanCompiler().compile(
        scenario,
        production_intent=ProductionSearchIntent(
            target_regions=("north",),
            candidate_wells=("P1",),
            window_months=1,
        ),
        injection_intent=InjectionSearchIntent(
            target_regions=("south",),
            candidate_wells=("I1",),
            window_months=1,
        ),
    )
    assert plan.target_regions == ("north", "south")
    assert plan.candidate_wells == ("I1", "P1")
    assert plan.start_date == date(2025, 1, 1)
    assert plan.window_months == 1
    assert SearchEventType.PRODUCER_REGIONAL_SCALE in plan.allowed_events
    assert SearchEventType.INJECTOR_REGIONAL_SCALE in plan.allowed_events
    assert "target_rate" not in ProductionSearchIntent().to_dict()
    assert ProductionSearchIntent(time_window=SearchTimeWindow(date(2025, 1, 1), 1)).window_months == 1


def test_compiled_search_scope_changes_actual_neighbors() -> None:
    scenario = _scenario(Path("outputs"))
    plan = SearchPlanCompiler().compile(
        scenario,
        production_intent=ProductionSearchIntent(
            candidate_wells=("P2",),
            start_date=date(2025, 2, 1),
            window_months=1,
            allowed_events=(SearchEventType.RATE_PLATEAU_CHANGE,),
        ),
    )
    generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(rate_step=5, regional_factors=()),
        regions=scenario.region_mapping,
        search_plan=plan,
    )
    neighbors = generator.neighbors(Candidate("seed", _schedule()))
    assert neighbors
    changed = next(
        item.schedule
        for item in neighbors
        if item.schedule.steps[1].controls[2].target_rate == 25
    )
    assert [step.controls[0].target_rate for step in changed.steps] == [50, 50, 50]
    assert [step.controls[1].target_rate for step in changed.steps] == [100, 100, 100]
    assert [step.controls[2].target_rate for step in changed.steps] == [20, 25, 20]


def test_compiler_rejects_unknown_wells_regions_and_time_windows() -> None:
    scenario = _scenario(Path("outputs"))
    with pytest.raises(ValueError, match="unknown wells"):
        SearchPlanCompiler().compile(scenario, production_intent=ProductionSearchIntent(candidate_wells=("X",)))
    with pytest.raises(ValueError, match="unknown regions"):
        SearchPlanCompiler().compile(scenario, production_intent=ProductionSearchIntent(target_regions=("west",)))
    with pytest.raises(ValueError, match="inside scenario horizon"):
        SearchPlanCompiler().compile(
            scenario,
            production_intent=ProductionSearchIntent(start_date=date(2024, 12, 1)),
        )
    with pytest.raises(ValueError, match="exceeds scenario horizon"):
        SearchPlanCompiler().compile(
            scenario,
            production_intent=ProductionSearchIntent(window_months=3),
        )
    with pytest.raises(ValueError, match="does not approve"):
        SearchPlanCompiler().compile(scenario, constraint_review=ConstraintReview(approved=False))


def test_production_and_injection_regional_actions_are_independent() -> None:
    plan = SearchPlan(
        target_regions=("north",),
        start_date=date(2025, 1, 1),
        window_months=1,
        allowed_events=(SearchEventType.PRODUCER_REGIONAL_SCALE, SearchEventType.INJECTOR_REGIONAL_SCALE),
        producer_regional_factors=(1.2,),
        injector_regional_factors=(1.3,),
        budget=SearchBudget(max_regions=1),
    )
    generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(regional_factors=()),
        regions={"P1": "north", "I1": "north", "P2": "south"},
        search_plan=plan,
    )
    neighbors = generator.neighbors(
        Candidate("seed", _schedule())
    )
    producer = next(item for item in neighbors if item.metadata["events"][0]["event_type"] == "producer_regional_scale")
    injector = next(item for item in neighbors if item.metadata["events"][0]["event_type"] == "injector_regional_scale")
    assert producer.schedule.steps[0].controls[0].target_rate == 60
    assert producer.schedule.steps[0].controls[1].target_rate == 100
    assert injector.schedule.steps[0].controls[0].target_rate == 50
    assert injector.schedule.steps[0].controls[1].target_rate == 130


def test_scenario_run_report_has_same_authority_delta_and_stable_top_k(tmp_path: Path) -> None:
    source = json.loads(Path("configs/phase1.known_stub.json").read_text(encoding="utf-8"))
    source["artifacts"] = {"output_root": str(tmp_path / "runs"), "top_k": 3}
    source["regions"] = {"P1": "north"}
    scenario_path = tmp_path / "scenario.json"
    scenario_path.write_text(json.dumps(source), encoding="utf-8")
    scenario = load_optimization_scenario(scenario_path)
    first = optimize_scenario(scenario)
    second = optimize_scenario(scenario)
    payload = first.to_dict()
    assert payload["baseline_chdd_m"] == payload["baseline_npv_m"]
    assert payload["delta_chdd_m"] == payload["optimized_chdd_m"] - payload["baseline_chdd_m"]
    assert payload["delta_npv_m"] == payload["delta_chdd_m"]
    assert payload["baseline"]["trajectory_provider"] == payload["optimized"]["trajectory_provider"]
    assert payload["economic_authority"] == "official-organizer-python"
    assert len(payload["top_candidates"]) == 3
    assert json.dumps(first.to_dict(), sort_keys=True) == json.dumps(second.to_dict(), sort_keys=True)
    assert payload["flags"]["harness_domain_boundary_ready"] is True


def test_facade_outputs_transport_serializable_values(tmp_path: Path) -> None:
    scenario = _scenario(tmp_path)
    tools = AiosAgentTools(scenario)
    assert json.dumps(tools.get_scenario_brief().to_dict(), sort_keys=True)
    assert json.dumps(tools.get_provider_status().to_dict(), sort_keys=True)
    plan = tools.compile_search_plan()
    assert json.dumps(plan.to_dict(), sort_keys=True)
    assert tools.get_region_summary("north").region_id == "north"
    result = tools.run_optimization()
    assert json.dumps(result.to_dict(), sort_keys=True)
    assert tools.get_run_result() is result
