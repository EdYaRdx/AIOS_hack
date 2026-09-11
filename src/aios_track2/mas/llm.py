from __future__ import annotations

from dataclasses import dataclass, replace
from html import unescape
import json
import os
import random
import re
from time import sleep
from time import perf_counter
from enum import StrEnum
from typing import Any, Mapping, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from aios_track2.config import get_polza_settings

from .coordinator import OfflineFieldCoordinator
from .schemas import AgentRole, CoordinationDecision, CoordinationRequest, ToolTrace


_DSML_MARKER = "\N{FULLWIDTH VERTICAL LINE}"
_DSML_TOOL_CALLS_RE = re.compile(
    rf"<{_DSML_MARKER}DSML{_DSML_MARKER}tool_calls>(?P<body>.*?)</{_DSML_MARKER}DSML{_DSML_MARKER}tool_calls>",
    re.DOTALL,
)
_DSML_INVOKE_RE = re.compile(
    rf'<{_DSML_MARKER}DSML{_DSML_MARKER}invoke\s+name="(?P<name>[^"]+)">'
    rf"(?P<body>.*?)</{_DSML_MARKER}DSML{_DSML_MARKER}invoke>",
    re.DOTALL,
)
_DSML_PARAMETER_RE = re.compile(
    rf'<{_DSML_MARKER}DSML{_DSML_MARKER}parameter\s+name="(?P<name>[^"]+)"'
    rf'(?:\s+string="(?P<string>true|false)")?>(?P<value>.*?)'
    rf'</{_DSML_MARKER}DSML{_DSML_MARKER}parameter>',
    re.DOTALL,
)


class CoordinatorAction(StrEnum):
    REQUEST_DIAGNOSTICS = "request_diagnostics"
    REQUEST_OPTIMIZATION = "request_optimization"
    COMPARE_ALTERNATIVES = "compare_alternatives"
    REQUEST_VERIFICATION = "request_verification"


@dataclass(frozen=True, slots=True)
class ReasoningContext:
    request_id: str
    objective: str
    candidate_id: str
    available_actions: tuple[CoordinatorAction, ...] = tuple(CoordinatorAction)


@dataclass(frozen=True, slots=True)
class CoordinatorDirective:
    request_id: str
    actions: tuple[CoordinatorAction, ...]
    rationale_tags: tuple[str, ...] = ()


class StructuredReasoner(Protocol):
    """External LLM adapter contract; it cannot carry numerical controls."""

    def plan(self, context: ReasoningContext) -> CoordinatorDirective:
        ...


class ToolDrivenLlmCoordinator:
    """Optional reasoning wrapper; numerical work remains deterministic."""

    def __init__(self, offline: OfflineFieldCoordinator, reasoner: StructuredReasoner) -> None:
        self.offline = offline
        self.reasoner = reasoner

    def coordinate(self, request: CoordinationRequest) -> CoordinationDecision:
        directive = self.reasoner.plan(
            ReasoningContext(
                request.request_id,
                request.objective,
                request.initial_candidate.candidate_id,
            )
        )
        if directive.request_id != request.request_id:
            raise ValueError("reasoner directive request_id mismatch")
        required = {
            CoordinatorAction.REQUEST_OPTIMIZATION,
            CoordinatorAction.REQUEST_VERIFICATION,
        }
        if not required.issubset(directive.actions):
            raise ValueError("reasoner directive must retain numerical optimization and verification")
        decision = self.offline.coordinate(request)
        trace = ToolTrace(
            AgentRole.FIELD_COORDINATOR,
            "structured_reasoning_plan",
            "accepted",
            {
                "actions": [action.value for action in directive.actions],
                "rationale_tags": list(directive.rationale_tags),
                "contains_numerical_controls": False,
            },
        )
        return replace(decision, traces=(trace, *decision.traces), mode="structured_llm_tools")


class LlmError(RuntimeError):
    """Base error for the provider-neutral live reasoning boundary."""

    code = "LLM_ERROR"

    def __init__(
        self,
        message: str,
        *,
        details: Mapping[str, Any] | None = None,
        network_retry_count: int = 0,
    ) -> None:
        super().__init__(message)
        self.details = dict(details or {})
        self.network_retry_count = network_retry_count


class LlmConfigurationError(LlmError):
    code = "LLM_CONFIGURATION_ERROR"


class LlmProviderUnavailable(LlmError):
    code = "LLM_PROVIDER_UNAVAILABLE"


class LlmOutputInvalid(LlmError):
    code = "LLM_OUTPUT_INVALID"


class LlmToolDenied(LlmError):
    code = "LLM_TOOL_DENIED"


class LlmToolLimitExceeded(LlmError):
    code = "LLM_TOOL_LIMIT_EXCEEDED"


class LlmCallLimitExceeded(LlmError):
    code = "LLM_CALL_LIMIT_EXCEEDED"


@dataclass(frozen=True, slots=True)
class LlmUsage:
    prompt_tokens: int | None = None
    cached_prompt_tokens: int | None = None
    completion_tokens: int | None = None
    reasoning_tokens: int | None = None
    cost_rub: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "prompt_tokens": self.prompt_tokens,
            "cached_prompt_tokens": self.cached_prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "reasoning_tokens": self.reasoning_tokens,
            "cost_rub": self.cost_rub,
        }


@dataclass(frozen=True, slots=True)
class LlmToolCall:
    call_id: str
    name: str
    arguments: Mapping[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "call_id": self.call_id,
            "name": self.name,
            "arguments": dict(self.arguments),
        }


@dataclass(frozen=True, slots=True)
class LlmRequest:
    messages: tuple[Mapping[str, Any], ...]
    model: str
    provider_route: str | None
    allow_fallbacks: bool
    temperature: float
    reasoning: str
    max_output_tokens: int
    timeout_seconds: float
    response_schema: Mapping[str, Any] | None = None
    tools: tuple[Mapping[str, Any], ...] = ()
    seed: int | None = None
    routing_mode: str = "strict"
    # Optional transport-neutral provenance for one logical agent invocation.
    # Providers may ignore these fields; the run report must still preserve them.
    agent_name: str | None = None
    request_id: str | None = None
    iteration: int = 1
    call_index: int = 1


@dataclass(frozen=True, slots=True)
class LlmResponse:
    content: str | None
    tool_calls: tuple[LlmToolCall, ...] = ()
    model: str | None = None
    provider_route: str | None = None
    fallback_used: bool = False
    usage: LlmUsage = LlmUsage()
    latency_ms: float | None = None
    reported_provider_route: str | None = None
    provider_match_status: str = "unverified"
    network_retry_count: int = 0
    finish_reason: str | None = None
    fallback_reason: str | None = None


class LlmProvider(Protocol):
    """Project-owned boundary for structured reasoning providers."""

    name: str

    def complete(self, request: LlmRequest) -> LlmResponse:
        ...


class PolzaLlmProvider:
    """Small OpenAI-compatible Polza adapter with no SDK/domain dependency."""

    name = "polza"
    _RETRYABLE_HTTP_CODES = frozenset({429, 500, 502, 503, 504})
    _MAX_NETWORK_RETRIES = 2

    def __init__(
        self,
        *,
        base_url: str | None = None,
    ) -> None:
        settings = get_polza_settings()
        self._api_key = os.environ.get("POLZA_API_KEY")
        self.base_url = (base_url if base_url is not None else settings.base_url).rstrip("/")
        if not self.base_url:
            raise LlmConfigurationError("Polza base URL is empty")
        if not self._api_key:
            raise LlmConfigurationError("POLZA_API_KEY is not configured")

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    def complete(self, request: LlmRequest) -> LlmResponse:
        if request.routing_mode not in {"auto", "strict"}:
            raise LlmConfigurationError("unsupported Polza routing mode")
        if request.allow_fallbacks != (request.routing_mode == "auto"):
            raise LlmConfigurationError("Polza routing mode and fallback policy do not match")
        if request.routing_mode == "strict" and not request.provider_route:
            raise LlmConfigurationError("strict Polza routing requires a provider")
        payload: dict[str, Any] = {
            "model": request.model,
            "messages": [dict(message) for message in request.messages],
            "max_completion_tokens": request.max_output_tokens,
            "temperature": request.temperature,
            "provider": {"allow_fallbacks": request.allow_fallbacks},
            "reasoning": {
                "effort": request.reasoning,
                "summary": "concise",
                "enabled": request.reasoning not in {"none", "minimal"},
                "exclude": True,
            },
            "stream": False,
        }
        if request.routing_mode == "strict":
            payload["provider"]["only"] = [request.provider_route]
        if request.seed is not None:
            payload["seed"] = request.seed
        if request.response_schema is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": str(request.response_schema.get("title", "aios_agent_output")),
                    "schema": dict(request.response_schema),
                    "strict": True,
                },
            }
        if request.tools:
            payload["tools"] = [dict(tool) for tool in request.tools]
            payload["tool_choice"] = "auto"

        started = perf_counter()
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        http_request = Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        raw, network_retry_count = self._read_with_retries(
            http_request,
            timeout=request.timeout_seconds,
            operation="request",
        )

        try:
            result = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise LlmProviderUnavailable("Polza returned a non-JSON response") from exc
        if not isinstance(result, Mapping):
            raise LlmProviderUnavailable("Polza returned an invalid response envelope")
        choices = result.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], Mapping):
            raise LlmProviderUnavailable("Polza response contains no choices")
        message = choices[0].get("message", {})
        if not isinstance(message, Mapping):
            raise LlmProviderUnavailable("Polza response contains an invalid message")
        message_content = _extract_message_content(message)
        tool_calls = tuple(
            self._parse_tool_call(item) for item in message.get("tool_calls", ()) if isinstance(item, Mapping)
        )
        if not tool_calls:
            tool_calls, message_content = _parse_dsml_tool_calls(message_content)
        actual_provider = result.get("provider")
        if isinstance(actual_provider, Mapping):
            actual_provider = actual_provider.get("name") or actual_provider.get("id")
        actual_provider_text = str(actual_provider) if actual_provider else None
        provider_differs = bool(
            actual_provider_text
            and request.provider_route
            and actual_provider_text.casefold() != request.provider_route.casefold()
        )
        if provider_differs and request.routing_mode == "strict":
            raise LlmProviderUnavailable(
                f"Polza returned provider route {actual_provider_text!r} instead of "
                f"requested {request.provider_route!r}"
            )
        fallback_used = provider_differs and request.routing_mode == "auto"
        provider_match_status = (
            "unverified"
            if not actual_provider_text
            else "fallback"
            if fallback_used
            else "matched"
        )
        return LlmResponse(
            content=message_content,
            tool_calls=tool_calls,
            model=str(result.get("model")) if result.get("model") else request.model,
            provider_route=actual_provider_text or request.provider_route,
            fallback_used=fallback_used,
            usage=self._parse_usage(result.get("usage")),
            latency_ms=(perf_counter() - started) * 1000.0,
            reported_provider_route=actual_provider_text,
            provider_match_status=provider_match_status,
            network_retry_count=network_retry_count,
            finish_reason=str(choices[0].get("finish_reason")) if choices[0].get("finish_reason") else None,
            fallback_reason=(
                "resolved_provider_differs_from_requested_provider"
                if fallback_used
                else None
            ),
        )

    def list_models(self, *, timeout_seconds: float = 15.0) -> Mapping[str, Any]:
        """Return provider metadata without exposing the authorization value."""
        request = Request(
            f"{self.base_url}/models",
            headers={"Authorization": f"Bearer {self._api_key}", "Accept": "application/json"},
            method="GET",
        )
        raw, _ = self._read_with_retries(request, timeout=timeout_seconds, operation="models request")
        try:
            result = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise LlmProviderUnavailable("Polza models response is not JSON") from exc
        if not isinstance(result, Mapping):
            raise LlmProviderUnavailable("Polza models response is invalid")
        return result

    @classmethod
    def _read_with_retries(
        cls,
        request: Request,
        *,
        timeout: float,
        operation: str,
    ) -> tuple[bytes, int]:
        retry_count = 0
        while True:
            try:
                with urlopen(request, timeout=timeout) as response:
                    return response.read(), retry_count
            except HTTPError as exc:
                if exc.code not in cls._RETRYABLE_HTTP_CODES or retry_count >= cls._MAX_NETWORK_RETRIES:
                    raise LlmProviderUnavailable(
                        f"Polza {operation} failed with HTTP {exc.code}",
                        network_retry_count=retry_count,
                    ) from exc
            except (URLError, TimeoutError, ConnectionError, OSError) as exc:
                if retry_count >= cls._MAX_NETWORK_RETRIES:
                    raise LlmProviderUnavailable(
                        f"Polza {operation} could not be completed",
                        network_retry_count=retry_count,
                    ) from exc
            retry_count += 1
            sleep(1.0 * (2 ** (retry_count - 1)) + random.uniform(0.0, 0.1))

    @staticmethod
    def _parse_tool_call(payload: Mapping[str, Any]) -> LlmToolCall:
        function = payload.get("function", {})
        if not isinstance(function, Mapping) or not function.get("name"):
            raise LlmProviderUnavailable("Polza returned an invalid tool call")
        arguments = function.get("arguments", {})
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError as exc:
                raise LlmProviderUnavailable("Polza returned invalid tool arguments") from exc
        if not isinstance(arguments, Mapping):
            raise LlmProviderUnavailable("Polza returned non-object tool arguments")
        return LlmToolCall(str(payload.get("id", "tool-call")), str(function["name"]), dict(arguments))

    @staticmethod
    def _parse_usage(payload: Any) -> LlmUsage:
        if not isinstance(payload, Mapping):
            return LlmUsage()
        prompt_details = payload.get("prompt_tokens_details", {})
        completion_details = payload.get("completion_tokens_details", {})
        return LlmUsage(
            prompt_tokens=_int_or_none(payload.get("prompt_tokens")),
            cached_prompt_tokens=_int_or_none(
                prompt_details.get("cached_tokens") if isinstance(prompt_details, Mapping) else None
            ),
            completion_tokens=_int_or_none(payload.get("completion_tokens")),
            reasoning_tokens=_int_or_none(
                completion_details.get("reasoning_tokens") if isinstance(completion_details, Mapping) else None
            ),
            cost_rub=_float_or_none(payload.get("cost_rub", payload.get("cost"))),
        )


def _int_or_none(value: Any) -> int | None:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _float_or_none(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _extract_message_content(message: Mapping[str, Any]) -> str | None:
    content = message.get("content")
    if isinstance(content, str):
        return content
    for field_name in ("structured_output", "structured_content"):
        structured = message.get(field_name)
        if isinstance(structured, str):
            return structured
        if isinstance(structured, Mapping):
            return json.dumps(structured, ensure_ascii=False, separators=(",", ":"))
    return None


def _parse_dsml_tool_calls(content: str | None) -> tuple[tuple[LlmToolCall, ...], str | None]:
    """Parse the observed DeepSeek DSML tool-call envelope from text content."""
    if not isinstance(content, str):
        return (), content
    envelope = _DSML_TOOL_CALLS_RE.search(content)
    if envelope is None:
        return (), content
    calls: list[LlmToolCall] = []
    for index, invocation in enumerate(_DSML_INVOKE_RE.finditer(envelope.group("body")), start=1):
        arguments: dict[str, Any] = {}
        for parameter in _DSML_PARAMETER_RE.finditer(invocation.group("body")):
            value = unescape(parameter.group("value")).strip()
            if parameter.group("string") != "true":
                try:
                    value = json.loads(value)
                except json.JSONDecodeError:
                    pass
            arguments[parameter.group("name")] = value
        calls.append(LlmToolCall(f"dsml-tool-call-{index}", invocation.group("name"), arguments))
    if not calls:
        return (), content
    cleaned = (content[: envelope.start()] + content[envelope.end() :]).strip() or None
    return tuple(calls), cleaned
