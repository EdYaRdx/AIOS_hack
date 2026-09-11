from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path

from aios_track2.domain import ControlSchedule, Provenance, ScheduleStep, WellControl, WellMode
import pytest

from aios_track2.mas import AiosAgentTools, LlmOutputInvalid, LlmProviderUnavailable, LlmResponse, LiveMasRunner
from aios_track2.mas.live import _build_coordination_evidence
from aios_track2.mas.intents import ProductionSearchIntent
from aios_track2.mas.schemas import AgentRole, ToolTrace
from aios_track2.runtime import optimize_scenario

from tests.test_phase4b_live_mas import FakeLlmProvider, _scenario


class AlwaysInvalidProvider:
    name = "always-invalid"

    def __init__(self) -> None:
        self.calls = []

    def complete(self, request):
        self.calls.append(request)
        return LlmResponse(content="not-json", model=request.model, provider_route=request.provider_route)


class UnknownWellProvider(FakeLlmProvider):
    def complete(self, request):
        if request.agent_name == "production_planner":
            self.calls.append(request)
            return LlmResponse(
                content=json.dumps({"candidate_wells": ["UNKNOWN"], "reason_codes": ["bad_scope"]}),
                model=request.model,
                provider_route=request.provider_route,
            )
        return super().complete(request)


class TimeoutProvider:
    name = "timeout-fake"

    def complete(self, request):
        raise LlmProviderUnavailable("provider timeout")


class ReviewFailureProvider(FakeLlmProvider):
    def complete(self, request):
        if request.agent_name == "coordinator":
            self.calls.append(request)
            return LlmResponse(
                content=json.dumps(
                    {
                        "accepted": True,
                        "needs_optimization": True,
                        "continue_planning": True,
                        "selected_regions": ["north"],
                        "selected_wells": ["P1"],
                        "accept_stop": "accept",
                        "reason_codes": ["bounded_review"],
                        "rationale": "request one bounded review",
                        "confidence": 0.9,
                    }
                ),
                model=request.model,
                provider_route=request.provider_route,
            )
        if request.agent_name == "coordinator_review":
            self.calls.append(request)
            return LlmResponse(
                content=json.dumps({"target_rate": 100}),
                model=request.model,
                provider_route=request.provider_route,
            )
        return super().complete(request)


def test_live_roles_have_independent_context_prompts_and_typed_trace(tmp_path: Path) -> None:
    scenario = _scenario(tmp_path)
    provider = FakeLlmProvider()
    runner = LiveMasRunner(scenario, AiosAgentTools(scenario), provider)
    result = runner.run()

    assert [request.agent_name for request in provider.calls] == [
        "production_planner",
        "injection_planner",
        "coordinator",
    ]
    assert len({request.request_id for request in provider.calls}) == 3
    assert provider.calls[0].messages[0]["content"] != provider.calls[1].messages[0]["content"]
    assert "production_search_intent" not in provider.calls[1].messages[1]["content"]
    assert "production_search_intent" in provider.calls[2].messages[1]["content"]
    assert "injection_search_intent" in provider.calls[2].messages[1]["content"]
    assert [trace.details["agent"] for trace in result.traces] == [
        "production_planner",
        "injection_planner",
        "coordinator",
    ]
    assert all(trace.details["direct_rates_generated_by_agent"] is False for trace in result.traces)


def test_coordination_evidence_records_direction_conflict_and_policy() -> None:
    from aios_track2.mas.intents import InjectionSearchIntent, ProductionSearchIntent

    production = ProductionSearchIntent(target_regions=("north",), direction="increase")
    injection = InjectionSearchIntent(target_regions=("north",), direction="decrease")
    production_trace = ToolTrace(AgentRole.PRODUCTION_PLANNING, "typed", "completed", {"invocation_id": "p"})
    injection_trace = ToolTrace(AgentRole.INJECTION_PPD_PLANNING, "typed", "completed", {"invocation_id": "i"})

    evidence = _build_coordination_evidence(
        production,
        injection,
        production_trace,
        injection_trace,
        max_selected_wells=2,
    )

    assert evidence["status"] == "CONFLICTS_DETECTED"
    assert evidence["conflicts"][0]["kind"] == "direction_mismatch"
    assert evidence["resolution_policy"].startswith("coordinator_selects_or_rejects")


def test_planner_validation_rejects_duplicate_and_oversized_intents(tmp_path: Path) -> None:
    scenario = replace(
        _scenario(tmp_path),
        optimizer=replace(_scenario(tmp_path).optimizer, max_selected_wells=1),
    )
    runner = LiveMasRunner(scenario, AiosAgentTools(scenario), FakeLlmProvider())

    with pytest.raises(LlmOutputInvalid, match="duplicate candidate wells"):
        runner._validate_planner_intent(ProductionSearchIntent(candidate_wells=("P1", "P1")), producer=True)
    with pytest.raises(LlmOutputInvalid, match="more wells than the bounded search scope"):
        runner._validate_planner_intent(ProductionSearchIntent(candidate_wells=("P1", "P2")), producer=True)


def test_offline_typed_mas_runs_three_role_analogue_without_llm(tmp_path: Path) -> None:
    scenario = replace(_scenario(tmp_path), mas=replace(_scenario(tmp_path).mas, mode="offline"))
    report = optimize_scenario(scenario).report

    assert report.mode == "offline_typed_mas"
    assert report.diagnostics["mas_execution_status"] == "OFFLINE_TYPED"
    assert report.llm_diagnostics["llm_calls"] == 0
    assert [item["details"]["agent"] for item in report.agent_trace[:3]] == [
        "production_planner",
        "injection_planner",
        "coordinator",
    ]


def test_live_invalid_output_preserves_failure_fallback_and_coverage_floor(tmp_path: Path) -> None:
    report = optimize_scenario(_scenario(tmp_path), llm_provider=AlwaysInvalidProvider()).report
    outcomes = {item["outcome"] for item in report.agent_trace}

    assert report.mas_enabled is False
    assert report.diagnostics["mas_execution_status"] == "LIVE_FAILED_OFFLINE_FALLBACK"
    assert {"LIVE_FAILED", "OFFLINE_FALLBACK", "DETERMINISTIC_COVERAGE"}.issubset(outcomes)
    assert report.diagnostics["mas_agent_count"] == 3
    assert report.economic_authority == "official-organizer-python"
    assert report.llm_diagnostics["failure"]["secret_exposed"] is False
    assert report.llm_diagnostics["failure"]["details"]["repair_attempted"] is True


def test_unknown_well_and_timeout_failures_use_the_same_safe_boundary(tmp_path: Path) -> None:
    for provider in (UnknownWellProvider(), TimeoutProvider()):
        report = optimize_scenario(_scenario(tmp_path), llm_provider=provider).report
        outcomes = {item["outcome"] for item in report.agent_trace}
        assert report.diagnostics["mas_execution_status"] == "LIVE_FAILED_OFFLINE_FALLBACK"
        assert {"LIVE_FAILED", "OFFLINE_FALLBACK", "DETERMINISTIC_COVERAGE"}.issubset(outcomes)
        assert report.mas_enabled is False


def test_second_iteration_failure_falls_back_and_never_becomes_success(tmp_path: Path) -> None:
    scenario = replace(_scenario(tmp_path), mas=replace(_scenario(tmp_path).mas, max_iterations=2))
    report = optimize_scenario(scenario, llm_provider=ReviewFailureProvider()).report
    outcomes = {item["outcome"] for item in report.agent_trace}

    assert report.diagnostics["mas_iterations"] == 1
    assert report.diagnostics["mas_execution_status"] == "LIVE_FAILED_OFFLINE_FALLBACK"
    assert "OFFLINE_FALLBACK" in outcomes
    assert report.llm_provenance["fallback_used"] is True
