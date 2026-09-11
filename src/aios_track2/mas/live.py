from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
import hashlib
import json
from time import perf_counter
from typing import Any, Callable, Mapping

from pydantic import BaseModel, ConfigDict, Field

from .facade import AiosAgentTools
from .intents import (
    CoordinatorDecision,
    InjectionSearchIntent,
    ProductionSearchIntent,
    SearchIntentKind,
    to_jsonable,
)
from .llm import (
    LlmCallLimitExceeded,
    LlmConfigurationError,
    LlmError,
    LlmOutputInvalid,
    LlmProvider,
    LlmProviderUnavailable,
    LlmRequest,
    LlmResponse,
    LlmToolCall,
    LlmToolDenied,
    LlmToolLimitExceeded,
    PolzaLlmProvider,
)
from .schemas import AgentRole, ToolTrace
from .structured import (
    StructuredOutputFailure,
    parse_structured_output,
    parse_with_repair,
)
from aios_track2.optimization import SearchEventType


STABLE_PROMPT_PREFIX = """You are an AIOS Track 2 structured planning agent.
Your output is an orchestration intent, never a final well control. Every
target_regions value must be a region identifier from the supplied scenario;
every candidate_wells and selected_wells value must be an actual well identifier
from the supplied scenario. The priority object is keyed only by actual well
identifiers (for example P1), never by schema field names such as direction,
magnitude_class, priority, or reason_codes.
Keep typed JSON compact: for a field-wide scope, use target_regions and leave
candidate_wells, selected_wells, and priority empty; the bounded Python search
compiler expands a region scope. Enumerate wells only for a small, explicitly
targeted subset, and never repeat the full scenario well list.
The three available roles are Production Planner (producer search scope),
Injection Planner (injector search scope), and Coordinator (accept/stop and
bounded scope selection). Use the shared terminology producer, injector,
region, well, search window, direction, magnitude_class, priority,
reason_codes, confidence, intent_type, exploration, and accept/stop. Use only
the bounded intent_type vocabulary: exploit, explore, injection_balance,
production_adjustment, shut_test, regional_coordination.
Authority rules: the Python optimizer creates numerical controls; the trajectory
provider predicts trajectories; ConstraintEngine decides feasibility; official
CHDD is the only economic authority. You may use only the listed bounded tools.
Allowed tools are fixed: get_scenario_brief, get_field_summary,
get_region_summaries, get_region_summary, get_well_summary, get_search_priors,
get_constraint_summary, get_provider_status, compile_search_plan,
run_optimization, get_run_result, get_candidate_summary,
compare_candidate_ids, and export_selected_schedule.
Typed outputs are ProductionSearchIntent or InjectionSearchIntent with
target_regions, candidate_wells, start_date, window_months, allowed_events,
priority, direction, magnitude_class, reason_codes, confidence, intent_type,
and exploration; or
CoordinatorDecision with accepted, needs_optimization, continue_planning,
selected_regions, selected_wells, accept_stop, reason_codes, rationale, and
confidence. Return only fields from the requested schema.
Never return target_rate, oil rate, liquid rate, BHP target, a Candidate,
Schedule, raw trajectory, NPV, CHDD, filesystem path, shell, Python, SQL, or
arbitrary file operation. Do not reveal hidden reasoning. Return compact JSON
that matches the requested schema and use reason_codes/evidence references.
"""


ROLE_SYSTEM_PROMPTS: Mapping[str, str] = {
    "production_planner": """Role: Production Planner.
Analyze producing-well opportunities, current producer controls, recent bounded
features, and production-side risks. Propose producer-scoped typed intents and
evidence references. You may choose producer wells, regions, directions,
intent classes, and priorities, but you must never provide a final rate or
pretend that you evaluated a trajectory or CHDD value.
""",
    "injection_planner": """Role: Injection Planner.
Analyze injector controls, pressure/support context, regional balance, and
injection-side risks independently of the Production Planner. Propose
injector-scoped typed intents and evidence references. Do not copy, merge, or
resolve production proposals, and never provide a final injection rate,
trajectory, or CHDD value.
""",
    "coordinator": """Role: Field Coordinator.
Receive the independent Production Planner and Injection Planner proposals.
Compare their typed scopes, identify conflicts or budget pressure, preserve
both positions in the coordination evidence, and choose a bounded subset or
stop. Return only CoordinatorPayload. Do not invent a replacement unrestricted
plan and do not emit numerical controls; SearchPlanCompiler and the numerical
optimizer remain authoritative.
""",
    "coordinator_review": """Role: Field Coordinator review.
Review only the compact numerical outcome and bounded feedback supplied by the
runtime. Decide whether one additional bounded planning iteration is justified.
Return CoordinatorPayload and never emit rates, trajectories, NPV, or CHDD.
""",
}


def _role_system_prompt(role_name: str) -> str:
    role_prompt = ROLE_SYSTEM_PROMPTS.get(role_name)
    if role_prompt is None:
        raise ValueError(f"unknown MAS role prompt: {role_name}")
    return f"{STABLE_PROMPT_PREFIX}\n\n{role_prompt}"


def _tool(name: str, description: str, properties: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": dict(properties or {}),
                "additionalProperties": False,
            },
        },
    }


TOOL_DEFINITIONS: tuple[Mapping[str, Any], ...] = (
    _tool("get_scenario_brief", "Read the bounded scenario brief."),
    _tool("get_field_summary", "Read bounded field counts and dates."),
    _tool("get_region_summaries", "Read bounded region summaries."),
    _tool("get_region_summary", "Read one region summary.", {"region_id": {"type": "string"}}),
    _tool("get_well_summary", "Read one well summary.", {"well_id": {"type": "string"}}),
    _tool("get_search_priors", "Read research priors; they are not hard constraints."),
    _tool("get_constraint_summary", "Read configured constraint status."),
    _tool("get_provider_status", "Read trajectory provider status."),
    _tool("compile_search_plan", "Compile a validated search plan from current bounded defaults."),
    _tool("run_optimization", "Run the existing deterministic numerical path."),
    _tool("get_run_result", "Read the current bounded run result."),
    _tool("get_candidate_summary", "Read one candidate summary.", {"candidate_id": {"type": "string"}}),
    _tool(
        "compare_candidate_ids",
        "Compare candidate summaries by id.",
        {"candidate_ids": {"type": "array", "items": {"type": "string"}, "maxItems": 8}},
    ),
    _tool("export_selected_schedule", "Confirm that the backend selected schedule artifact is available."),
)


class SearchIntentPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_regions: tuple[str, ...] = Field(default=(), description="Region identifiers from the supplied scenario only.")
    candidate_wells: tuple[str, ...] = Field(default=(), description="Actual well identifiers from the supplied scenario only.")
    start_date: date | None = None
    window_months: int | None = Field(default=None, ge=1)
    allowed_events: tuple[SearchEventType, ...] = ()
    priority: dict[str, float] = Field(
        default_factory=dict,
        description="Finite priorities keyed only by actual well identifiers, never schema field names.",
    )
    direction: str = "increase"
    magnitude_class: str = "moderate"
    reason_codes: tuple[str, ...] = ()
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    intent_type: SearchIntentKind = SearchIntentKind.EXPLOIT
    exploration: bool = False

    def to_intent(self, intent_type: type[ProductionSearchIntent] | type[InjectionSearchIntent]):
        return intent_type(
            target_regions=self.target_regions,
            candidate_wells=self.candidate_wells,
            start_date=self.start_date,
            window_months=self.window_months,
            allowed_events=self.allowed_events or intent_type().allowed_events,
            priority=self.priority,
            direction=self.direction,
            magnitude_class=self.magnitude_class,
            reason_codes=self.reason_codes,
            confidence=self.confidence,
            intent_type=self.intent_type,
            exploration=self.exploration,
        )


class CoordinatorPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    accepted: bool = True
    needs_optimization: bool = True
    continue_planning: bool = False
    selected_regions: tuple[str, ...] = ()
    selected_wells: tuple[str, ...] = ()
    accept_stop: str = Field(default="accept", pattern="^(accept|stop)$")
    reason_codes: tuple[str, ...] = ()
    rationale: str = "structured live MAS decision"
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    accepted_intents: tuple[str, ...] = ()
    rejected_intents: tuple[str, ...] = ()
    conflict_ids: tuple[str, ...] = ()
    resolution_summary: str = "bounded coordinator selection"


@dataclass(frozen=True, slots=True)
class PlannerConflict:
    """Structured disagreement evidence; it is never a numerical decision."""

    conflict_id: str
    kind: str
    severity: str
    agents: tuple[str, ...]
    scope: tuple[str, ...]
    detail: str
    resolution_options: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True, slots=True)
class LiveMasResult:
    production_intent: ProductionSearchIntent
    injection_intent: InjectionSearchIntent
    coordinator: CoordinatorDecision
    traces: tuple[ToolTrace, ...]
    provenance: Mapping[str, Any]
    diagnostics: Mapping[str, Any]
    coordination: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


class _BoundedToolRegistry:
    def __init__(self, tools: AiosAgentTools) -> None:
        self.tools = tools
        self._actions: dict[str, Callable[..., Any]] = {
            "get_scenario_brief": lambda: tools.get_scenario_brief().to_dict(),
            "get_field_summary": lambda: tools.get_field_summary().to_dict(),
            "get_region_summaries": lambda: [item.to_dict() for item in tools.get_region_summaries()],
            "get_region_summary": lambda region_id: tools.get_region_summary(str(region_id)).to_dict(),
            "get_well_summary": lambda well_id: tools.get_well_summary(str(well_id)).to_dict(),
            "get_search_priors": lambda: tools.get_search_priors().to_dict(),
            "get_constraint_summary": lambda: tools.get_constraint_summary().to_dict(),
            "get_provider_status": lambda: tools.get_provider_status().to_dict(),
            "compile_search_plan": lambda: tools.compile_search_plan().to_dict(),
            "run_optimization": lambda: {"status": "deferred_until_typed_intents"},
            "get_run_result": lambda: _run_result_payload(tools.get_run_result()),
            "get_candidate_summary": lambda candidate_id: tools.get_candidate_summary(str(candidate_id)),
            "compare_candidate_ids": lambda candidate_ids: tools.compare_candidate_ids(tuple(str(item) for item in candidate_ids)),
            "export_selected_schedule": lambda: tools.export_selected_schedule(),
        }

    def invoke(self, call: LlmToolCall) -> Any:
        action = self._actions.get(call.name)
        if action is None:
            raise LlmToolDenied(f"tool is not allowed: {call.name}")
        try:
            return action(**dict(call.arguments))
        except TypeError as exc:
            raise LlmToolDenied(f"invalid arguments for tool: {call.name}") from exc


def _run_result_payload(result: Any) -> Any:
    if result is None:
        return None
    if hasattr(result, "to_dict"):
        return result.to_dict()
    return result


class LiveMasRunner:
    """Three-role live MAS whose only numerical action is calling the core tools."""

    def __init__(
        self,
        scenario: Any,
        tools: AiosAgentTools,
        reasoner: LlmProvider | None = None,
    ) -> None:
        self.scenario = scenario
        self.tools = tools
        self.provider = reasoner or PolzaLlmProvider(base_url=scenario.mas.llm_base_url)
        self.registry = _BoundedToolRegistry(tools)
        self.total_calls = 0
        self.total_tool_calls = 0
        self._responses: list[LlmResponse] = []
        self._response_records: list[tuple[str, str, LlmResponse, int, int]] = []
        self._completed_traces: list[ToolTrace] = []
        self._call_sequence = 0

    @property
    def completed_traces(self) -> tuple[ToolTrace, ...]:
        """Return completed role traces for truthful partial-failure evidence."""

        return tuple(self._completed_traces)

    def _invocation_id(self, role_name: str, iteration: int = 1) -> str:
        return f"{self.scenario.effective_run_id}:mas:{iteration}:{role_name}"

    def run(self) -> LiveMasResult:
        production, production_trace = self._run_agent(
            AgentRole.PRODUCTION_PLANNING,
            "production_planner",
            ProductionSearchIntent,
            self._production_context(),
            reasoning="none",
            invocation_id=self._invocation_id("production_planner"),
        )
        self._validate_planner_intent(production, producer=True)
        injection, injection_trace = self._run_agent(
            AgentRole.INJECTION_PPD_PLANNING,
            "injection_planner",
            InjectionSearchIntent,
            self._injection_context(),
            reasoning="none",
            invocation_id=self._invocation_id("injection_planner"),
        )
        self._validate_planner_intent(injection, producer=False)
        coordination = _build_coordination_evidence(
            production,
            injection,
            production_trace,
            injection_trace,
            max_selected_wells=self.scenario.optimizer.max_selected_wells,
        )
        coordinator_payload, coordinator_trace = self._run_agent(
            AgentRole.FIELD_COORDINATOR,
            "coordinator",
            CoordinatorPayload,
            self._coordinator_context(production, injection, coordination),
            reasoning="none",
            invocation_id=self._invocation_id("coordinator"),
        )
        self._validate_selection(coordinator_payload)
        coordinator_trace = ToolTrace(
            coordinator_trace.role,
            coordinator_trace.tool,
            coordinator_trace.outcome,
            {
                **coordinator_trace.details,
                "coordination_evidence": coordination,
                "conflict_resolution": {
                    "accepted_intents": list(coordinator_payload.accepted_intents),
                    "rejected_intents": list(coordinator_payload.rejected_intents),
                    "conflict_ids": list(coordinator_payload.conflict_ids),
                    "resolution_summary": coordinator_payload.resolution_summary,
                },
            },
        )
        if self._completed_traces:
            self._completed_traces[-1] = coordinator_trace
        production = _apply_coordinator_scope(production, coordinator_payload, self.tools, producer=True)
        injection = _apply_coordinator_scope(injection, coordinator_payload, self.tools, producer=False)
        coordinator = CoordinatorDecision(
            production_intent=production,
            injection_intent=injection,
            accepted=coordinator_payload.accepted,
            rationale=coordinator_payload.rationale,
            needs_optimization=coordinator_payload.needs_optimization,
            continue_planning=coordinator_payload.continue_planning,
            selected_regions=coordinator_payload.selected_regions,
            selected_wells=coordinator_payload.selected_wells,
            accept_stop=coordinator_payload.accept_stop,
            reason_codes=coordinator_payload.reason_codes,
            confidence=coordinator_payload.confidence,
        )
        actual_routes = [response.provider_route for response in self._responses if response.provider_route]
        reported_routes = [response.reported_provider_route for response in self._responses if response.reported_provider_route]
        fallback_used = any(response.fallback_used for response in self._responses)
        provider_statuses = [response.provider_match_status for response in self._responses]
        provider_match_status = (
            "fallback"
            if fallback_used
            else "matched"
            if provider_statuses and all(status == "matched" for status in provider_statuses)
            else "unverified"
        )
        diagnostics = {
            "llm_calls": self.total_calls,
            "tool_calls": self.total_tool_calls,
            "responses": [
                {
                    "requested_model": self.scenario.mas.llm_model,
                    "model": response.model or self.scenario.mas.llm_model,
                    "actual_model": response.model or self.scenario.mas.llm_model,
                    "routing_mode": self.scenario.mas.routing_mode,
                    "requested_provider": self.scenario.mas.llm_provider,
                    "configured_provider": self.scenario.mas.llm_provider,
                    "reported_provider": response.reported_provider_route,
                    "provider_route": response.provider_route or self.scenario.mas.llm_provider,
                    "fallback_allowed": self.scenario.mas.allow_fallbacks,
                    "fallback_used": response.fallback_used,
                    "provider_match_status": response.provider_match_status,
                    "fallback_reason": response.fallback_reason,
                    "usage": response.usage.to_dict(),
                    "latency_ms": response.latency_ms,
                    "retry_count": retry_count,
                    "network_retry_count": response.network_retry_count,
                    "finish_reason": response.finish_reason,
                    "agent_name": role_name,
                    "request_id": invocation_id,
                    "call_index": call_index,
                }
                for role_name, invocation_id, response, retry_count, call_index in self._response_records
            ],
        }
        provenance = {
            "provider": self.provider.name,
            "model": self.scenario.mas.llm_model,
            "requested_model": self.scenario.mas.llm_model,
            "actual_models": [
                response.model or self.scenario.mas.llm_model for response in self._responses
            ],
            "routing_mode": self.scenario.mas.routing_mode,
            "configured_provider": self.scenario.mas.llm_provider,
            "requested_provider": self.scenario.mas.llm_provider,
            "requested_provider_route": (
                self.scenario.mas.llm_provider
            ),
            "actual_provider_routes": actual_routes,
            "reported_provider": reported_routes[-1] if reported_routes else None,
            "reported_provider_routes": reported_routes,
            "provider_match_status": provider_match_status,
            "provider_match_statuses": provider_statuses,
            "fallback_allowed": self.scenario.mas.allow_fallbacks,
            "fallback_used": fallback_used,
            "fallback_reason": next(
                (response.fallback_reason for response in self._responses if response.fallback_reason),
                None,
            ),
            "allow_fallbacks": self.scenario.mas.allow_fallbacks,
            "reasoning": {
                "production_planner": "none",
                "injection_planner": "none",
                "coordinator": "none",
            },
            "agent_count": 3,
            "agent_names": ["production_planner", "injection_planner", "coordinator"],
            "invocation_ids": [
                self._invocation_id("production_planner"),
                self._invocation_id("injection_planner"),
                self._invocation_id("coordinator"),
            ],
            "max_iterations": self.scenario.mas.max_iterations,
            "max_retries": self.scenario.mas.max_retries,
            "coordination": coordination,
            "network_retry_count": sum(response.network_retry_count for response in self._responses),
            "repair_attempts": sum(
                1 for trace in (production_trace, injection_trace, coordinator_trace)
                if trace.details.get("repair_attempted")
            ),
        }
        return LiveMasResult(
            production,
            injection,
            coordinator,
            (production_trace, injection_trace, coordinator_trace),
            provenance,
            diagnostics,
            coordination,
        )

    def review(self, result_summary: Mapping[str, Any]) -> tuple[CoordinatorPayload, ToolTrace]:
        """Run one bounded coordinator review after the numerical result exists."""
        payload, trace = self._run_agent(
            AgentRole.FIELD_COORDINATOR,
            "coordinator_review",
            CoordinatorPayload,
            {
                "role": "coordinator_review",
                "scenario": _bounded_brief(self.tools.get_scenario_brief().to_dict()),
                "result_summary": _bounded_json(result_summary),
                "task": "accept the result or request one typed scope refinement",
                "iteration_summary": {"iteration": 2, "max_iterations": 2},
            },
            reasoning="none",
            tools_enabled=False,
            iteration=2,
            invocation_id=self._invocation_id("coordinator_review", iteration=2),
        )
        self._validate_selection(payload)
        return payload, trace

    def _run_agent(
        self,
        role: AgentRole,
        role_name: str,
        output_type: type[BaseModel] | type[ProductionSearchIntent] | type[InjectionSearchIntent],
        context: Mapping[str, Any],
        *,
        reasoning: str = "low",
        tools_enabled: bool = True,
        iteration: int = 1,
        invocation_id: str,
    ) -> tuple[Any, ToolTrace]:
        started = perf_counter()
        messages: list[Mapping[str, Any]] = [
            {"role": "system", "content": _role_system_prompt(role_name)},
            {"role": "user", "content": _json_context(context)},
        ]
        requested_tools: list[str] = []
        tool_summaries: list[Mapping[str, Any]] = []
        agent_responses: list[LlmResponse] = []
        agent_tool_calls = 0
        tool_round_used = False
        finalization_attempted = False
        retries = 0
        schema_status = "valid"
        parsed: Any = None
        while True:
            response = self._complete(
                messages,
                output_type,
                reasoning=reasoning,
                tools=TOOL_DEFINITIONS if tools_enabled and retries == 0 and not tool_round_used else (),
                role_name=role_name,
                invocation_id=invocation_id,
                iteration=iteration,
            )
            self._responses.append(response)
            agent_responses.append(response)
            self._response_records.append((role_name, invocation_id, response, retries, self._call_sequence))
            if response.tool_calls:
                if tool_round_used:
                    if finalization_attempted:
                        raise LlmToolLimitExceeded(f"{role_name} returned tools after finalization request")
                    finalization_attempted = True
                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                "The tool results are complete. Return ONLY the requested typed JSON object now. "
                                "Do not call any tools; all required evidence is already available."
                            ),
                        }
                    )
                    continue
                tool_round_used = True
                for call in response.tool_calls:
                    agent_tool_calls += 1
                    self.total_tool_calls += 1
                    if agent_tool_calls > self.scenario.mas.max_tool_calls_per_agent:
                        raise LlmToolLimitExceeded(f"{role_name} tool-call limit exceeded")
                    requested_tools.append(call.name)
                    tool_result = self.registry.invoke(call)
                    summary = _bounded_json(tool_result)
                    tool_summaries.append({"tool": call.name, "result": summary})
                    messages.append(
                        {
                            "role": "assistant",
                            "content": response.content or "",
                            "tool_calls": [
                                {
                                    "id": item.call_id,
                                    "type": "function",
                                    "function": {
                                        "name": item.name,
                                        "arguments": json.dumps(dict(item.arguments), separators=(",", ":")),
                                    },
                                }
                                for item in response.tool_calls
                            ],
                        }
                    )
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": call.call_id,
                            "name": call.name,
                            "content": summary,
                        }
                    )
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "The tool results are complete. Return ONLY the requested typed JSON object now. "
                            "Do not call any tools; all required evidence is already available."
                        ),
                    }
                )
                continue
            schema = output_type.model_json_schema() if issubclass(output_type, BaseModel) else _intent_schema(output_type)

            def repair_content(raw_output: str, repair_schema: Mapping[str, Any], validation_error: str) -> str | None:
                repair_messages = [
                    *messages,
                    {"role": "assistant", "content": raw_output},
                    {
                        "role": "user",
                        "content": (
                            "Return ONLY corrected JSON matching the schema. Do not change the intended planning "
                            "meaning unless required by schema validity. Do not add numerical controls.\n"
                            f"Schema: {_json_context(repair_schema)}\nValidation error: {validation_error}"
                        ),
                    },
                ]
                repaired_response = self._complete(
                    repair_messages,
                    output_type,
                    reasoning=reasoning,
                    tools=(),
                    role_name=role_name,
                    invocation_id=invocation_id,
                    iteration=iteration,
                )
                self._responses.append(repaired_response)
                agent_responses.append(repaired_response)
                self._response_records.append((role_name, invocation_id, repaired_response, 1, self._call_sequence))
                return repaired_response.content

            try:
                parsed_result = parse_with_repair(
                    output_type,
                    response.content,
                    schema=schema,
                    repair=repair_content if self.scenario.mas.max_retries > 0 else None,
                    payload_model=SearchIntentPayload if output_type in {ProductionSearchIntent, InjectionSearchIntent} else None,
                    finish_reason=response.finish_reason,
                )
                parsed = parsed_result.value
                retries = int(parsed_result.repair_attempted)
                schema_status = "invalid_then_repaired" if parsed_result.repair_attempted else "valid"
                structured_result = parsed_result
                break
            except StructuredOutputFailure as exc:
                raise LlmOutputInvalid(
                    f"{role_name} returned invalid structured output",
                    details=exc.to_dict(),
                ) from exc
        final_intent = parsed.model_dump(mode="json") if isinstance(parsed, BaseModel) else parsed.to_dict()
        details = {
            "iteration": iteration,
            "agent": role_name,
            "llm_model": self.scenario.mas.llm_model,
            "llm_provider": self.provider.name,
            "routing_mode": self.scenario.mas.routing_mode,
            "requested_provider_route": self.scenario.mas.llm_provider,
            "configured_provider": self.scenario.mas.llm_provider,
            "reported_provider": self._responses[-1].reported_provider_route,
            "actual_provider_route": self._responses[-1].provider_route,
            "provider_match_status": self._responses[-1].provider_match_status,
            "fallback_allowed": self.scenario.mas.allow_fallbacks,
            "fallback_used": any(response.fallback_used for response in agent_responses),
            "fallback_reason": next(
                (response.fallback_reason for response in agent_responses if response.fallback_reason),
                None,
            ),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tools_requested": requested_tools,
            "bounded_tool_result_summary": tool_summaries,
            "final_typed_intent": final_intent,
            "schema_validation_status": schema_status,
            "structured_failure_category": getattr(structured_result, "initial_failure_category", None),
            "raw_output_sanitized": getattr(structured_result, "raw_output", None),
            "repair_attempted": bool(getattr(structured_result, "repair_attempted", False)),
            "repair_success": bool(getattr(structured_result, "repair_success", False)),
            "repair_failure_reason": getattr(structured_result, "repair_failure_reason", None),
            "reason_codes": list(getattr(parsed, "reason_codes", ())),
            "retry_count": retries,
            "network_retry_count": sum(response.network_retry_count for response in agent_responses),
            "latency_ms": (perf_counter() - started) * 1000.0,
            "token_usage": [response.usage.to_dict() for response in agent_responses],
            "cache_usage": {
                "cached_prompt_tokens": agent_responses[-1].usage.cached_prompt_tokens,
            },
            "cost_rub": agent_responses[-1].usage.cost_rub,
            "contains_hidden_chain_of_thought": False,
            "direct_rates_generated_by_agent": False,
            "llm_numerical_authority": False,
            "request_id": invocation_id,
            "invocation_id": invocation_id,
            "prompt_id": role_name,
            "prompt_sha256": hashlib.sha256(_role_system_prompt(role_name).encode("utf-8")).hexdigest(),
            "input_summary": _bounded_json(context),
            "input_size_chars": len(_json_context(context)),
            "output_size_chars": len(_json_context(final_intent)),
            "independent_invocation": role_name in {"production_planner", "injection_planner"},
        }
        result = parsed.to_intent(ProductionSearchIntent) if output_type is ProductionSearchIntent else (
            parsed.to_intent(InjectionSearchIntent) if output_type is InjectionSearchIntent else parsed
        )
        trace = ToolTrace(role, f"llm_{role_name}", "completed", details)
        self._completed_traces.append(trace)
        return result, trace

    def _complete(
        self,
        messages: list[Mapping[str, Any]],
        output_type: Any,
        *,
        reasoning: str,
        tools: tuple[Mapping[str, Any], ...],
        role_name: str,
        invocation_id: str,
        iteration: int,
    ) -> LlmResponse:
        self.total_calls += 1
        self._call_sequence += 1
        if self.total_calls > self.scenario.mas.max_llm_calls:
            raise LlmCallLimitExceeded("MAS LLM-call limit exceeded")
        schema = output_type.model_json_schema() if issubclass(output_type, BaseModel) else _intent_schema(output_type)
        request = LlmRequest(
            messages=tuple(messages),
            model=self.scenario.mas.llm_model,
            provider_route=self.scenario.mas.llm_provider,
            allow_fallbacks=self.scenario.mas.allow_fallbacks,
            temperature=0.0,
            reasoning=reasoning,
            max_output_tokens=self.scenario.mas.max_output_tokens,
            timeout_seconds=self.scenario.mas.timeout_seconds,
            response_schema=schema,
            tools=tools,
            seed=self.scenario.optimizer.seed,
            routing_mode=self.scenario.mas.routing_mode,
            agent_name=role_name,
            request_id=invocation_id,
            iteration=iteration,
            call_index=self._call_sequence,
        )
        try:
            return self.provider.complete(request)
        except (LlmConfigurationError, LlmProviderUnavailable, LlmError):
            raise
        except Exception as exc:
            raise LlmProviderUnavailable("LLM provider call failed") from exc

    def _production_context(self) -> Mapping[str, Any]:
        brief = self.tools.get_scenario_brief().to_dict()
        return {
            "role": "production_planner",
            "role_contract": "producer opportunities and typed production intents only",
            "scenario": _bounded_brief(brief),
            "producer_well_summaries": self._role_well_summaries("producer"),
            "task": "select a bounded producer search scope and explain opportunities",
            "context_limits": {"max_wells": self.scenario.mas.max_context_wells, "raw_trajectories": False},
        }

    def _injection_context(self) -> Mapping[str, Any]:
        brief = self.tools.get_scenario_brief().to_dict()
        return {
            "role": "injection_planner",
            "role_contract": "injector pressure/support opportunities and typed injection intents only",
            "scenario": _bounded_brief(brief),
            "injector_well_summaries": self._role_well_summaries("injector"),
            "injection_summaries": [item.to_dict() for item in self.tools.get_region_summaries()[:16]],
            "task": "select a bounded injector search scope and explain pressure/support hypotheses",
            "context_limits": {"max_wells": self.scenario.mas.max_context_wells, "raw_trajectories": False},
        }

    def _coordinator_context(
        self,
        production: ProductionSearchIntent,
        injection: InjectionSearchIntent,
        coordination: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        return {
            "role": "coordinator",
            "role_contract": "compare independent proposals, resolve conflicts, and return bounded scope",
            "scenario": _bounded_brief(self.tools.get_scenario_brief().to_dict()),
            "production_search_intent": production.to_dict(),
            "injection_search_intent": injection.to_dict(),
            "coordination_evidence": coordination,
            "provider_status": self.tools.get_provider_status().to_dict(),
            "constraint_status": self.tools.get_constraint_summary().to_dict(),
            "iteration_summary": {"iteration": 1, "max_iterations": self.scenario.mas.max_iterations, "previous_result": None},
            "task": "preserve both planner positions, resolve conflicts explicitly, and accept or stop bounded optimization planning",
        }

    def _role_well_summaries(self, role: str) -> list[Mapping[str, Any]]:
        controls = self.scenario.baseline_schedule.steps[0].controls if self.scenario.baseline_schedule.steps else ()
        well_ids = sorted(control.well_id for control in controls if control.mode.value == role)
        limit = self.scenario.mas.max_context_wells
        return [self.tools.get_well_summary(well_id).to_dict() for well_id in well_ids[:limit]]

    def _validate_planner_intent(
        self,
        intent: ProductionSearchIntent | InjectionSearchIntent,
        *,
        producer: bool,
    ) -> None:
        known_wells = set(self.scenario.baseline_schedule.well_ids)
        known_regions = {item.region_id for item in self.tools.get_region_summaries()} | {"field"}
        if len(intent.candidate_wells) != len(set(intent.candidate_wells)):
            raise LlmOutputInvalid("planner returned duplicate candidate wells")
        if len(intent.target_regions) != len(set(intent.target_regions)):
            raise LlmOutputInvalid("planner returned duplicate target regions")
        if len(intent.candidate_wells) > self.scenario.optimizer.max_selected_wells:
            raise LlmOutputInvalid("planner returned more wells than the bounded search scope")
        requested_wells = set(intent.candidate_wells) | set(intent.priority)
        if requested_wells - known_wells:
            raise LlmOutputInvalid(f"planner returned unknown wells: {sorted(requested_wells - known_wells)}")
        if set(intent.target_regions) - known_regions:
            raise LlmOutputInvalid(f"planner returned unknown regions: {sorted(set(intent.target_regions) - known_regions)}")
        role = "producer" if producer else "injector"
        wrong_role = {
            well_id
            for well_id in requested_wells
            if self.tools.get_well_summary(well_id).mode != role
        }
        if wrong_role:
            raise LlmOutputInvalid(f"planner returned wells outside its role: {sorted(wrong_role)}")
        allowed = (
            {
                SearchEventType.STOP,
                SearchEventType.START,
                SearchEventType.RATE_PLATEAU_CHANGE,
                SearchEventType.PRODUCER_REGIONAL_SCALE,
                SearchEventType.PRODUCER_TO_INJECTOR,
            }
            if producer
            else {
                SearchEventType.STOP,
                SearchEventType.START,
                SearchEventType.RATE_PLATEAU_CHANGE,
                SearchEventType.INJECTOR_REGIONAL_SCALE,
            }
        )
        unsupported = set(intent.allowed_events) - allowed
        if unsupported:
            raise LlmOutputInvalid(
                "planner returned role-incompatible action families: "
                f"{sorted(item.value for item in unsupported)}"
            )

    def _validate_selection(self, payload: CoordinatorPayload) -> None:
        regions = {item.region_id for item in self.tools.get_region_summaries()}
        wells = set(self.scenario.baseline_schedule.well_ids)
        if set(payload.selected_regions) - regions or set(payload.selected_wells) - wells:
            raise LlmOutputInvalid("coordinator selected an unknown region or well")
        if len(payload.selected_wells) > self.scenario.optimizer.max_selected_wells:
            raise LlmOutputInvalid("coordinator selected more wells than the bounded search scope")


class OfflineTypedMasRunner:
    """Deterministic implementation of the same planner/coordinator contract."""

    def __init__(self, scenario: Any, tools: AiosAgentTools) -> None:
        self.scenario = scenario
        self.tools = tools

    def run(self) -> LiveMasResult:
        production = ProductionSearchIntent(
            allowed_events=_typed_role_events(self.scenario, producer=True),
            intent_type=SearchIntentKind.PRODUCTION_ADJUSTMENT,
            reason_codes=("offline_typed_production_scope",),
            confidence=0.5,
        )
        injection = InjectionSearchIntent(
            allowed_events=_typed_role_events(self.scenario, producer=False),
            intent_type=SearchIntentKind.INJECTION_BALANCE,
            reason_codes=("offline_typed_injection_scope",),
            confidence=0.5,
        )
        production_trace = _offline_typed_trace(
            AgentRole.PRODUCTION_PLANNING,
            "production_planner",
            production,
            self.tools,
            self.scenario,
        )
        injection_trace = _offline_typed_trace(
            AgentRole.INJECTION_PPD_PLANNING,
            "injection_planner",
            injection,
            self.tools,
            self.scenario,
        )
        coordination = _build_coordination_evidence(
            production,
            injection,
            production_trace,
            injection_trace,
            max_selected_wells=self.scenario.optimizer.max_selected_wells,
        )
        coordinator = CoordinatorDecision(
            production_intent=production,
            injection_intent=injection,
            accepted=True,
            needs_optimization=True,
            continue_planning=False,
            rationale="offline typed coordinator preserved role scopes and delegated numbers to the compiler",
            reason_codes=("offline_typed_bounded_scope",),
            confidence=1.0,
        )
        coordinator_trace = ToolTrace(
            AgentRole.FIELD_COORDINATOR,
            "typed_coordinator",
            "OFFLINE_TYPED",
            {
                "iteration": 1,
                "agent": "coordinator",
                "request_id": f"{self.scenario.effective_run_id}:mas:1:coordinator",
                "invocation_id": f"{self.scenario.effective_run_id}:mas:1:coordinator",
                "received_planner_outputs": [
                    production.to_dict(),
                    injection.to_dict(),
                ],
                "coordination_evidence": coordination,
                "decision": coordinator.to_dict(),
                "direct_rates_generated_by_agent": False,
                "contains_hidden_chain_of_thought": False,
            },
        )
        return LiveMasResult(
            production,
            injection,
            coordinator,
            (production_trace, injection_trace, coordinator_trace),
            {
                "status": "OFFLINE_TYPED",
                "provider": "deterministic",
                "model": None,
                "routing_mode": "offline",
                "fallback_used": False,
                "agent_count": 3,
                "agent_names": ["production_planner", "injection_planner", "coordinator"],
                "invocation_ids": [
                    f"{self.scenario.effective_run_id}:mas:1:production_planner",
                    f"{self.scenario.effective_run_id}:mas:1:injection_planner",
                    f"{self.scenario.effective_run_id}:mas:1:coordinator",
                ],
            },
            {
                "status": "OFFLINE_TYPED",
                "llm_calls": 0,
                "tool_calls": 0,
                "typed_planner_calls": 2,
                "agent_count": 3,
                "max_iterations": self.scenario.mas.max_iterations,
                "max_retries": 0,
                "coordination": coordination,
            },
            coordination,
        )


def _typed_role_events(scenario: Any, *, producer: bool) -> tuple[SearchEventType, ...]:
    events = [SearchEventType.STOP, SearchEventType.RATE_PLATEAU_CHANGE]
    if producer and scenario.optimizer.producer_regional_factors:
        events.append(SearchEventType.PRODUCER_REGIONAL_SCALE)
    if not producer and scenario.optimizer.injector_regional_factors:
        events.append(SearchEventType.INJECTOR_REGIONAL_SCALE)
    if producer and scenario.optimizer.allow_conversion and scenario.constraints.allow_producer_to_injector_conversion:
        events.append(SearchEventType.PRODUCER_TO_INJECTOR)
    return tuple(dict.fromkeys(events))


def _offline_typed_trace(
    role: AgentRole,
    role_name: str,
    intent: ProductionSearchIntent | InjectionSearchIntent,
    tools: AiosAgentTools,
    scenario: Any,
) -> ToolTrace:
    invocation_id = f"{scenario.effective_run_id}:mas:1:{role_name}"
    context = _bounded_brief(tools.get_scenario_brief().to_dict())
    return ToolTrace(
        role,
        "typed_" + role_name,
        "OFFLINE_TYPED",
        {
            "iteration": 1,
            "agent": role_name,
            "request_id": invocation_id,
            "invocation_id": invocation_id,
            "input_summary": _bounded_json({"role": role_name, "scenario": context}),
            "final_typed_intent": intent.to_dict(),
            "schema_validation_status": "typed_local",
            "direct_rates_generated_by_agent": False,
            "contains_hidden_chain_of_thought": False,
        },
    )


def _build_coordination_evidence(
    production: ProductionSearchIntent,
    injection: InjectionSearchIntent,
    production_trace: ToolTrace,
    injection_trace: ToolTrace,
    *,
    max_selected_wells: int,
) -> dict[str, Any]:
    """Build an explicit, bounded coordination record before the coordinator call."""

    conflicts: list[PlannerConflict] = []
    production_wells = set(production.candidate_wells)
    injection_wells = set(injection.candidate_wells)
    overlap = tuple(sorted(production_wells & injection_wells))
    if overlap:
        conflicts.append(
            PlannerConflict(
                "well_scope_overlap",
                "scope_overlap",
                "high",
                ("production_planner", "injection_planner"),
                overlap,
                "Both planners named the same well; coordinator must preserve role safety and reject or reconcile it.",
                ("reject_wrong_role", "keep_role_owner_only"),
            )
        )
    production_regions = set(production.target_regions) or {"field"}
    injection_regions = set(injection.target_regions) or {"field"}
    if production_regions & injection_regions and production.direction != injection.direction:
        conflicts.append(
            PlannerConflict(
                "direction_mismatch_shared_region",
                "direction_mismatch",
                "medium",
                ("production_planner", "injection_planner"),
                tuple(sorted(production_regions & injection_regions)),
                f"Planner directions differ in a shared region: {production.direction!r} vs {injection.direction!r}.",
                ("preserve_both_role_scopes", "choose_bounded_priority", "stop"),
            )
        )
    union_wells = production_wells | injection_wells
    if len(union_wells) > max_selected_wells:
        conflicts.append(
            PlannerConflict(
                "combined_scope_budget",
                "bounded_scope",
                "medium",
                ("production_planner", "injection_planner", "coordinator"),
                tuple(sorted(union_wells)),
                f"Explicit planner scopes contain {len(union_wells)} wells; bounded optimizer scope is {max_selected_wells}.",
                ("rank_by_confidence", "preserve_role_diversity", "stop"),
            )
        )
    proposals = [
        {
            "agent": "production_planner",
            "invocation_id": production_trace.details.get("invocation_id"),
            "intent_type": production.intent_type.value,
            "scope": list(production.candidate_wells) or list(production.target_regions) or ["field"],
            "direction": production.direction,
            "magnitude_class": production.magnitude_class,
            "priority": dict(production.priority),
            "reason_codes": list(production.reason_codes),
            "confidence": production.confidence,
            "typed_message": "ProductionSearchIntent",
        },
        {
            "agent": "injection_planner",
            "invocation_id": injection_trace.details.get("invocation_id"),
            "intent_type": injection.intent_type.value,
            "scope": list(injection.candidate_wells) or list(injection.target_regions) or ["field"],
            "direction": injection.direction,
            "magnitude_class": injection.magnitude_class,
            "priority": dict(injection.priority),
            "reason_codes": list(injection.reason_codes),
            "confidence": injection.confidence,
            "typed_message": "InjectionSearchIntent",
        },
    ]
    return {
        "schema_version": "aios.track2.mas.coordination.v1",
        "planner_proposals": proposals,
        "conflicts": [item.to_dict() for item in conflicts],
        "conflict_count": len(conflicts),
        "status": "CONFLICTS_DETECTED" if conflicts else "NO_CONFLICTS_DETECTED",
        "bounded_scope": {
            "max_selected_wells": max_selected_wells,
            "explicit_union_well_count": len(union_wells),
            "role_scoped": True,
        },
        "resolution_policy": "coordinator_selects_or_rejects_bounded_intents; compiler_and_optimizer_remain_authoritative",
    }


def _parse_output(output_type: Any, content: str | None) -> Any:
    """Compatibility wrapper around the shared structured-output parser."""
    return parse_structured_output(
        output_type,
        content,
        payload_model=SearchIntentPayload if output_type in {ProductionSearchIntent, InjectionSearchIntent} else None,
    )


def _intent_schema(output_type: Any) -> Mapping[str, Any]:
    schema = SearchIntentPayload.model_json_schema()
    schema["title"] = output_type.__name__
    return schema


def _json_context(value: Mapping[str, Any]) -> str:
    return json.dumps(to_jsonable(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _bounded_json(value: Any, limit: int = 2400) -> str:
    text = json.dumps(to_jsonable(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    if len(text) <= limit:
        return text
    return json.dumps({"truncated": True, "preview": text[: limit - 40]}, ensure_ascii=False, separators=(",", ":"))


def _bounded_brief(brief: Mapping[str, Any]) -> Mapping[str, Any]:
    regions = brief.get("region_summaries", brief.get("region_counts", ()))
    bounded_regions = []
    for item in list(regions)[:16]:
        if not isinstance(item, Mapping):
            continue
        bounded_regions.append({
            "region_id": item.get("region_id"),
            "well_ids": list(item.get("well_ids", ()))[:12],
            "producer_count": item.get("producer_count", 0),
            "injector_count": item.get("injector_count", 0),
            "total_target_rate": item.get("total_target_rate", 0.0),
        })
    return {
        "scenario_id": brief.get("scenario_id"),
        "objective": brief.get("objective"),
        "horizon": brief.get("horizon"),
        "field_summary": brief.get("field_summary", brief.get("field_counts")),
        "region_summaries": bounded_regions,
        "well_role_counts": brief.get("well_role_counts", brief.get("well_counts", {})),
        "search_priors": brief.get("search_priors", brief.get("priors")),
        "constraint_summary": brief.get("constraint_summary", brief.get("constraints")),
        "provider_status": brief.get("provider_status"),
    }


def _apply_coordinator_scope(
    intent: ProductionSearchIntent | InjectionSearchIntent,
    payload: CoordinatorPayload,
    tools: AiosAgentTools,
    *,
    producer: bool,
) -> ProductionSearchIntent | InjectionSearchIntent:
    selected_regions = set(payload.selected_regions)
    selected_wells = set(payload.selected_wells)
    role = "producer" if producer else "injector"
    role_wells = {
        item.well_id
        for item in (tools.get_well_summary(well_id) for well_id in tools.scenario.baseline_schedule.well_ids)
        if item.mode == role
    }
    if selected_wells:
        candidate_wells = tuple(item for item in intent.candidate_wells if item in selected_wells and item in role_wells)
    else:
        candidate_wells = intent.candidate_wells
    if selected_regions:
        target_regions = tuple(item for item in intent.target_regions if item in selected_regions)
    else:
        target_regions = intent.target_regions
    return type(intent)(
        target_regions=target_regions,
        candidate_wells=candidate_wells,
        start_date=intent.start_date,
        window_months=intent.window_months,
        allowed_events=intent.allowed_events,
        priority=intent.priority,
        direction=intent.direction,
        magnitude_class=intent.magnitude_class,
        reason_codes=intent.reason_codes,
        confidence=intent.confidence,
        intent_type=intent.intent_type,
        exploration=intent.exploration,
    )
