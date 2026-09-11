from __future__ import annotations

from dataclasses import replace
from datetime import date
import json
from pathlib import Path

import pytest

from aios_track2.api import create_app
from aios_track2.domain import ControlSchedule, FieldState, Provenance, ScheduleStep, WellControl, WellMode
from aios_track2.mas import (
    AiosAgentTools,
    LlmConfigurationError,
    LlmOutputInvalid,
    LlmProviderUnavailable,
    LlmRequest,
    LlmResponse,
    LlmToolCall,
    LlmToolDenied,
    LlmUsage,
    LiveMasRunner,
    PolzaLlmProvider,
)
from aios_track2.runtime import ArtifactConfig, HorizonConfig, MasConfig, OptimizationScenario, ProviderConfig, optimize_scenario
from aios_track2.constraints import ConstraintConfig
from aios_track2.optimization import BeamSearchConfig, RiskConfig


def _scenario(tmp_path: Path, *, retries: int = 1) -> OptimizationScenario:
    schedule = ControlSchedule(
        (ScheduleStep(date(2025, 1, 1), (WellControl("P1", WellMode.PRODUCER, 50),)),),
        provenance=Provenance.SYNTHETIC_MOCK,
    )
    return OptimizationScenario(
        scenario_id="phase4b-live",
        baseline_schedule=schedule,
        initial_state=FieldState(date(2025, 1, 1), ()),
        horizon=HorizonConfig(date(2025, 1, 1), 1),
        constraints=ConstraintConfig(max_producer_liquid_rate=500, max_injection_rate=500),
        provider=ProviderConfig("synthetic_mock"),
        optimizer=BeamSearchConfig(iterations=1, regional_factors=(), seed=7, total_evaluation_budget=32),
        risk=RiskConfig(),
        mas=MasConfig(mode="live", max_llm_calls=8, max_tool_calls_per_agent=2, max_retries=retries),
        artifacts=ArtifactConfig(output_root=tmp_path),
        region_mapping={"P1": "north"},
    )


class FakeLlmProvider:
    name = "fake-llm"

    def __init__(self, *, tool_first: bool = False, invalid_first: bool = False, forbidden_field: bool = False) -> None:
        self.calls: list[LlmRequest] = []
        self.tool_first = tool_first
        self.invalid_first = invalid_first
        self.forbidden_field = forbidden_field

    def complete(self, request: LlmRequest) -> LlmResponse:
        self.calls.append(request)
        call_number = len(self.calls)
        if self.tool_first and call_number == 1:
            return LlmResponse(
                content=None,
                tool_calls=(LlmToolCall("call-1", "get_scenario_brief", {}),),
                model=request.model,
                provider_route=request.provider_route,
            )
        if self.invalid_first and call_number == 1:
            return LlmResponse(content="not-json", model=request.model, provider_route=request.provider_route)
        schema_title = str((request.response_schema or {}).get("title", ""))
        if self.forbidden_field:
            payload = {"target_rate": 100}
        elif "CoordinatorPayload" not in schema_title:
            if request.agent_name == "injection_planner":
                payload = {"candidate_wells": [], "target_regions": [], "reason_codes": ["no_injection_scope"]}
            else:
                payload = {"candidate_wells": ["P1"], "target_regions": ["north"], "reason_codes": ["scope"]}
        else:
            payload = {
                "accepted": True,
                "needs_optimization": True,
                "continue_planning": False,
                "selected_regions": ["north"],
                "selected_wells": ["P1"],
                "accept_stop": "accept",
                "reason_codes": ["bounded_scope"],
                "rationale": "run the bounded search",
                "confidence": 0.9,
            }
        return LlmResponse(content=json.dumps(payload), model=request.model, provider_route=request.provider_route)


class RepeatedToolLlmProvider(FakeLlmProvider):
    def complete(self, request: LlmRequest) -> LlmResponse:
        self.calls.append(request)
        call_number = len(self.calls)
        if call_number == 1:
            return LlmResponse(
                content=None,
                tool_calls=(LlmToolCall("call-1", "get_scenario_brief", {}),),
                model=request.model,
                provider_route=request.provider_route,
            )
        if call_number == 2:
            return LlmResponse(
                content=None,
                tool_calls=(LlmToolCall("call-2", "get_well_summary", {}),),
                model=request.model,
                provider_route=request.provider_route,
            )
        self.calls.pop()
        return super().complete(request)


def test_live_mas_uses_three_typed_roles_and_same_numerical_path(tmp_path: Path) -> None:
    fake = FakeLlmProvider(tool_first=True)
    result = optimize_scenario(_scenario(tmp_path), llm_provider=fake)

    assert len(fake.calls) == 4
    assert fake.calls[0].tools
    assert not fake.calls[1].tools
    assert result.report.mas_enabled
    assert result.report.mode == "live_mas"
    assert result.report.flags["real_llm_mas_ready"]
    assert result.report.llm_provenance["provider"] == "fake-llm"
    assert result.report.mas_decision["selected_wells"] == ["P1"]
    assert len(result.report.agent_trace) == 8
    contract = result.report.agent_trace[0]["details"]["mas_contract"]
    assert contract["requested_provider"] == "fireworks"
    assert contract["agent_roles"] == ["production_planner", "injection_planner", "coordinator"]
    assert contract["compiled_search_plan"]["budget"]["total_evaluation_budget"] == 32
    assert result.report.economic_authority == "official-organizer-python"


def test_live_mas_default_output_budget_fits_region_scoped_intents(tmp_path: Path) -> None:
    fake = FakeLlmProvider()

    optimize_scenario(_scenario(tmp_path), llm_provider=fake)

    assert fake.calls
    assert all(request.max_output_tokens == 2048 for request in fake.calls)


def test_live_mas_finalizes_after_unexpected_repeated_tool_call(tmp_path: Path) -> None:
    fake = RepeatedToolLlmProvider()
    result = optimize_scenario(_scenario(tmp_path), llm_provider=fake)

    assert result.report.mas_enabled
    assert len(fake.calls) == 5
    assert not fake.calls[2].tools


def test_mas_off_stays_offline_even_when_llm_key_exists(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POLZA_API_KEY", "must-not-be-read")
    scenario = replace(_scenario(tmp_path), mas=MasConfig(mode="offline_deterministic"))

    result = optimize_scenario(scenario)

    assert result.report.mas_enabled is False
    assert result.report.agent_trace == ()
    assert result.report.llm_provenance == {}
    assert "must-not-be-read" not in json.dumps(result.to_dict())


def test_live_mas_retries_one_invalid_structured_output(tmp_path: Path) -> None:
    fake = FakeLlmProvider(invalid_first=True)
    result = optimize_scenario(_scenario(tmp_path), llm_provider=fake)
    production_trace = result.report.agent_trace[0]
    assert production_trace["details"]["retry_count"] == 1
    assert production_trace["details"]["schema_validation_status"] == "invalid_then_repaired"


def test_live_mas_rejects_forbidden_numerical_output(tmp_path: Path) -> None:
    scenario = _scenario(tmp_path, retries=0)
    with pytest.raises(LlmOutputInvalid, match="invalid structured output"):
        LiveMasRunner(scenario, AiosAgentTools(scenario), FakeLlmProvider(forbidden_field=True)).run()


def test_live_mas_rejects_non_whitelisted_tool(tmp_path: Path) -> None:
    class UnknownTool(FakeLlmProvider):
        def complete(self, request: LlmRequest) -> LlmResponse:
            self.calls.append(request)
            return LlmResponse(
                content=None,
                tool_calls=(LlmToolCall("bad", "read_filesystem", {}),),
                model=request.model,
                provider_route=request.provider_route,
            )

    scenario = _scenario(tmp_path, retries=0)
    with pytest.raises(LlmToolDenied):
        LiveMasRunner(scenario, AiosAgentTools(scenario), UnknownTool()).run()


def test_polza_provider_requires_environment_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("POLZA_API_KEY", raising=False)
    with pytest.raises(LlmConfigurationError, match="POLZA_API_KEY"):
        PolzaLlmProvider()


def test_polza_provider_uses_pinned_route_and_preserves_usage(monkeypatch: pytest.MonkeyPatch) -> None:
    from aios_track2.mas.llm import LlmRequest

    monkeypatch.setenv("POLZA_API_KEY", "secret-value")
    captured: dict[str, object] = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps(
                {
                    "model": "deepseek/deepseek-v4-flash-0731",
                    "provider": "Fireworks",
                    "choices": [{"message": {"content": '{"ok":true}'}}],
                    "usage": {
                        "prompt_tokens": 10,
                        "completion_tokens": 4,
                        "prompt_tokens_details": {"cached_tokens": 3},
                        "completion_tokens_details": {"reasoning_tokens": 1},
                        "cost_rub": 0.01,
                    },
                }
            ).encode()

    def fake_urlopen(request, timeout):
        captured["timeout"] = timeout
        captured["headers"] = dict(request.header_items())
        captured["body"] = json.loads(request.data.decode())
        return Response()

    monkeypatch.setattr("aios_track2.mas.llm.urlopen", fake_urlopen)
    response = PolzaLlmProvider().complete(
        LlmRequest(
            messages=({"role": "user", "content": "Return JSON."},),
            model="deepseek/deepseek-v4-flash-0731",
            provider_route="fireworks",
            allow_fallbacks=False,
            temperature=0.0,
            reasoning="low",
            max_output_tokens=64,
            timeout_seconds=5.0,
        )
    )
    assert response.provider_route == "Fireworks"
    assert response.fallback_used is False
    assert response.usage == LlmUsage(10, 3, 4, 1, 0.01)
    assert captured["body"]["provider"] == {"only": ["fireworks"], "allow_fallbacks": False}
    assert "secret-value" not in repr(response)


def test_polza_provider_auto_route_allows_reported_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    from aios_track2.mas.llm import LlmRequest

    monkeypatch.setenv("POLZA_API_KEY", "secret-value")
    captured: dict[str, object] = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps(
                {
                    "model": "deepseek/deepseek-v4-flash-0731",
                    "provider": "openrouter",
                    "choices": [{"message": {"content": "OK"}}],
                }
            ).encode()

    def fake_urlopen(request, timeout):
        captured["body"] = json.loads(request.data.decode())
        return Response()

    monkeypatch.setattr("aios_track2.mas.llm.urlopen", fake_urlopen)
    response = PolzaLlmProvider().complete(
        LlmRequest(
            messages=({"role": "user", "content": "Reply OK."},),
            model="deepseek/deepseek-v4-flash-0731",
            provider_route="fireworks",
            allow_fallbacks=True,
            temperature=0.0,
            reasoning="low",
            max_output_tokens=16,
            timeout_seconds=5.0,
            routing_mode="auto",
        )
    )
    assert captured["body"]["provider"] == {"allow_fallbacks": True}
    assert response.reported_provider_route == "openrouter"
    assert response.provider_match_status == "fallback"
    assert response.fallback_used is True


def test_polza_provider_parses_observed_dsml_tool_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POLZA_API_KEY", "secret-value")

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            marker = "\N{FULLWIDTH VERTICAL LINE}"
            content = (
                "Inspect the selected wells.\n"
                f"<{marker}DSML{marker}tool_calls>"
                f'<{marker}DSML{marker}invoke name="get_well_summary">'
                f'<{marker}DSML{marker}parameter name="well_id" string="true">1'
                f'</{marker}DSML{marker}parameter>'
                f"</{marker}DSML{marker}invoke>"
                f"</{marker}DSML{marker}tool_calls>"
            )
            return json.dumps(
                {
                    "model": "deepseek/deepseek-v4-flash-0731",
                    "provider": "openrouter",
                    "choices": [{"finish_reason": "length", "message": {"content": content}}],
                }
            ).encode()

    monkeypatch.setattr("aios_track2.mas.llm.urlopen", lambda request, timeout: Response())
    response = PolzaLlmProvider().complete(
        LlmRequest(
            messages=({"role": "user", "content": "Use the tool."},),
            model="deepseek/deepseek-v4-flash-0731",
            provider_route="fireworks",
            allow_fallbacks=True,
            temperature=0.0,
            reasoning="none",
            max_output_tokens=128,
            timeout_seconds=5.0,
            tools=({"type": "function"},),
            routing_mode="auto",
        )
    )
    assert response.content == "Inspect the selected wells."
    assert response.tool_calls[0].name == "get_well_summary"
    assert response.tool_calls[0].arguments == {"well_id": "1"}
    assert response.finish_reason == "length"


def test_polza_provider_fails_closed_on_unexpected_route(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POLZA_API_KEY", "secret-value")

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps(
                {
                    "model": "deepseek/deepseek-v4-flash-0731",
                    "provider": "openrouter",
                    "choices": [{"message": {"content": "{\"ok\":true}"}}],
                }
            ).encode()

    monkeypatch.setattr("aios_track2.mas.llm.urlopen", lambda request, timeout: Response())
    with pytest.raises(LlmProviderUnavailable, match="openrouter"):
        PolzaLlmProvider().complete(
            LlmRequest(
                messages=({"role": "user", "content": "Return JSON."},),
                model="deepseek/deepseek-v4-flash-0731",
                provider_route="fireworks",
                allow_fallbacks=False,
                temperature=0.0,
                reasoning="low",
                max_output_tokens=16,
                timeout_seconds=5.0,
            )
        )


def test_experiment_api_runs_and_downloads_backend_artifact(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    client = TestClient(create_app(repo_root=Path.cwd(), output_root=tmp_path))
    assert client.get("/api/scenarios").status_code == 200
    assert client.get("/api/providers").status_code == 200
    presets = client.get("/api/search-presets")
    assert presets.status_code == 200
    assert [(item["id"], item["max_selected_wells"], item["max_discrete_candidates"]) for item in presets.json()] == [
        ("benchmark_narrow", 1, 2),
        ("recommended_wide_16", 2, 16),
        ("evidence_fixed_mas", 8, 16),
    ]
    response = client.post(
        "/api/runs",
        json={
            "scenario": "phase1.known_stub.json",
            "trajectory_provider": "known_stub",
            "mas_enabled": False,
            "seed": 42,
            "optimization_budget": 32,
            "search_width": 4,
        },
    )
    assert response.status_code == 200
    payload = response.json()
    run_id = payload["run_id"]
    assert payload["mas_enabled"] is False
    assert payload["optimizer_diagnostics"]["budget_accounting"]["max_discrete_candidates"] == 4
    assert payload["optimizer_diagnostics"]["budget_accounting"]["max_selected_wells"] == 8
    assert payload["optimizer_diagnostics"]["search_preset"] == "custom"
    assert client.get(f"/api/runs/{run_id}").status_code == 200
    assert client.get("/api/runs").json()[0]["run_id"] == run_id
    download = client.get(f"/api/runs/{run_id}/schedule")
    assert download.status_code == 200
    assert b"WCONPROD" in download.content
    assert "POLZA_API_KEY" not in client.get("/").text


def test_experiment_api_search_preset_sets_generator_and_admission_width(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    client = TestClient(create_app(repo_root=Path.cwd(), output_root=tmp_path))
    response = client.post(
        "/api/runs",
        json={
            "scenario": "phase1.known_stub.json",
            "trajectory_provider": "known_stub",
            "mas_enabled": False,
            "seed": 42,
            "optimization_budget": 2,
            "search_preset": "recommended_wide_16",
        },
    )

    assert response.status_code == 200, response.text
    accounting = response.json()["optimizer_diagnostics"]["budget_accounting"]
    assert response.json()["optimizer_diagnostics"]["search_preset"] == "recommended_wide_16"
    assert accounting["max_selected_wells"] == 2
    assert accounting["max_discrete_candidates"] == 16


def test_experiment_api_fails_live_mas_without_key(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    monkeypatch.delenv("POLZA_API_KEY", raising=False)
    client = TestClient(create_app(repo_root=Path.cwd(), output_root=tmp_path))
    response = client.post("/api/runs", json={"scenario": "phase1.known_stub.json", "mas_enabled": True})
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["mas_enabled"] is False
    assert payload["optimizer_diagnostics"]["mas_execution_status"] == "LIVE_FAILED_OFFLINE_FALLBACK"
    outcomes = {item["outcome"] for item in payload["agent_trace"]}
    assert {"LIVE_FAILED", "DETERMINISTIC_COVERAGE"}.issubset(outcomes)
    assert "secret-value" not in response.text


def test_experiment_api_rejects_unknown_request_fields(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    client = TestClient(create_app(repo_root=Path.cwd(), output_root=tmp_path))
    response = client.post("/api/runs", json={"scenario": "phase1.known_stub.json", "api_key": "secret-value"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "REQUEST_INVALID"
    assert "secret-value" not in response.text
