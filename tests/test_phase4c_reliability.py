from __future__ import annotations

from email.message import Message
import json
from urllib.error import HTTPError

import pytest
from pydantic import BaseModel, ConfigDict

from aios_track2.mas import (
    LlmRequest,
    LlmProviderUnavailable,
    PolzaLlmProvider,
    StructuredOutputFailure,
    parse_structured_output,
    parse_with_repair,
    sanitize_raw_output,
)


class ExamplePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ok: bool
    event: str


def test_fenced_json_is_safely_normalized_without_repair() -> None:
    payload = parse_structured_output(ExamplePayload, '```json\n{"ok":true,"event":"stop"}\n```')

    assert payload.ok is True
    assert payload.event == "stop"


def test_prose_around_json_uses_one_repair_request() -> None:
    calls: list[tuple[str, dict[str, object], str]] = []

    def repair(raw: str, schema: dict[str, object], error: str) -> str:
        calls.append((raw, schema, error))
        return '{"ok":true,"event":"stop"}'

    result = parse_with_repair(
        ExamplePayload,
        'Here is the requested object: {"ok":true,"event":"stop"}',
        schema=ExamplePayload.model_json_schema(),
        repair=repair,
    )

    assert result.value.event == "stop"
    assert result.repair_attempted is True
    assert result.repair_success is True
    assert result.initial_failure_category == "C"
    assert calls and calls[0][0].startswith("Here is")


@pytest.mark.parametrize(
    ("raw", "category"),
    [
        ('{"ok":true,"event":', "D"),
        ('{"ok":true}', "F"),
        ('{"ok":true,"event":["stop"]}', "H"),
        ('{"ok":true,"event":"stop","extra":1}', "E"),
        ('{"ok":true,"event":"stop"}{"ok":true,"event":"stop"}', "K"),
    ],
)
def test_structured_failures_are_classified_and_repaired(raw: str, category: str) -> None:
    result = parse_with_repair(
        ExamplePayload,
        raw,
        schema=ExamplePayload.model_json_schema(),
        repair=lambda _raw, _schema, _error: '{"ok":true,"event":"stop"}',
    )

    assert result.repair_success is True
    assert result.initial_failure_category == category


def test_invalid_repair_becomes_typed_failure() -> None:
    with pytest.raises(StructuredOutputFailure) as error:
        parse_with_repair(
            ExamplePayload,
            "not-json",
            schema=ExamplePayload.model_json_schema(),
            repair=lambda _raw, _schema, _error: "still-not-json",
        )

    assert error.value.category == "D"
    assert error.value.repair_attempted is True
    assert error.value.repair_success is False
    assert error.value.repair_failure_reason == "D"


def _request() -> LlmRequest:
    return LlmRequest(
        messages=({"role": "user", "content": "Return OK."},),
        model="deepseek/deepseek-v4-flash-0731",
        provider_route="fireworks",
        allow_fallbacks=True,
        temperature=0.0,
        reasoning="none",
        max_output_tokens=32,
        timeout_seconds=5.0,
        routing_mode="auto",
    )


class _Response:
    def __init__(self, content: bytes) -> None:
        self.content = content

    def __enter__(self) -> "_Response":
        return self

    def __exit__(self, *args: object) -> bool:
        return False

    def read(self) -> bytes:
        return self.content


def test_provider_retries_transient_http_and_preserves_count(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POLZA_API_KEY", "secret-value")
    attempts = {"count": 0}

    def fake_urlopen(_request: object, timeout: float) -> _Response:
        assert timeout == 5.0
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise HTTPError("https://polza.ai", 503, "unavailable", Message(), None)
        return _Response(json.dumps({
            "model": "deepseek/deepseek-v4-flash-0731",
            "provider": "openrouter",
            "choices": [{"message": {"content": "OK"}}],
        }).encode())

    monkeypatch.setattr("aios_track2.mas.llm.urlopen", fake_urlopen)
    monkeypatch.setattr("aios_track2.mas.llm.sleep", lambda _seconds: None)
    monkeypatch.setattr("aios_track2.mas.llm.random.uniform", lambda _left, _right: 0.0)

    response = PolzaLlmProvider(base_url="https://polza.ai/api/v1").complete(_request())

    assert attempts["count"] == 3
    assert response.network_retry_count == 2


def test_provider_does_not_retry_bad_request(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POLZA_API_KEY", "secret-value")
    attempts = {"count": 0}

    def fake_urlopen(_request: object, timeout: float) -> _Response:
        attempts["count"] += 1
        raise HTTPError("https://polza.ai", 400, "bad request", Message(), None)

    monkeypatch.setattr("aios_track2.mas.llm.urlopen", fake_urlopen)
    monkeypatch.setattr("aios_track2.mas.llm.sleep", lambda _seconds: pytest.fail("400 must not retry"))

    with pytest.raises(LlmProviderUnavailable) as error:
        PolzaLlmProvider(base_url="https://polza.ai/api/v1").complete(_request())

    assert attempts["count"] == 1
    assert error.value.network_retry_count == 0


def test_sanitized_structured_diagnostics_never_contain_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POLZA_API_KEY", "secret-value")

    sanitized = sanitize_raw_output('{"debug":"secret-value", "authorization":"Bearer secret-value"}')

    assert "secret-value" not in sanitized
    assert "<redacted>" in sanitized
