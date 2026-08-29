from __future__ import annotations

from dataclasses import dataclass
import json
import os
import re
from typing import Any, Callable, Mapping

from pydantic import BaseModel, ValidationError


STRUCTURED_FAILURE_CATEGORIES = {
    "A": "empty output",
    "B": "markdown fenced JSON",
    "C": "prose before/after JSON",
    "D": "malformed JSON syntax",
    "E": "valid JSON but wrong schema",
    "F": "missing required field",
    "G": "wrong enum/literal",
    "H": "wrong field type",
    "I": "truncated output / max token",
    "J": "reasoning leaked into content",
    "K": "multiple JSON objects",
    "L": "provider returned unexpected response shape",
    "M": "other",
}


@dataclass(frozen=True, slots=True)
class StructuredOutputResult:
    value: Any
    repair_attempted: bool = False
    repair_success: bool = False
    initial_failure_category: str | None = None
    raw_output: str | None = None
    repair_failure_reason: str | None = None


class StructuredOutputFailure(ValueError):
    """Safe, typed failure for the shared structured-output boundary."""

    def __init__(
        self,
        message: str,
        *,
        category: str,
        raw_output: Any,
        validation_error: str | None = None,
        repair_attempted: bool = False,
        repair_success: bool = False,
        repair_failure_reason: str | None = None,
        initial_failure_category: str | None = None,
    ) -> None:
        super().__init__(message)
        self.category = category if category in STRUCTURED_FAILURE_CATEGORIES else "M"
        self.raw_output = sanitize_raw_output(raw_output)
        self.validation_error = _safe_text(validation_error)
        self.repair_attempted = repair_attempted
        self.repair_success = repair_success
        self.repair_failure_reason = _safe_text(repair_failure_reason)
        self.initial_failure_category = initial_failure_category

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "category_name": STRUCTURED_FAILURE_CATEGORIES[self.category],
            "raw_output_sanitized": self.raw_output,
            "validation_error": self.validation_error,
            "repair_attempted": self.repair_attempted,
            "repair_success": self.repair_success,
            "repair_failure_reason": self.repair_failure_reason,
            "initial_failure_category": self.initial_failure_category,
        }


RepairCallback = Callable[[str, Mapping[str, Any], str], str | None]


def normalize_structured_content(content: Any) -> tuple[str, str | None]:
    """Apply only documented, deterministic content normalization steps."""
    if content is None:
        raise StructuredOutputFailure("structured output is empty", category="A", raw_output=content)
    if isinstance(content, Mapping):
        for field_name in ("structured_output", "structured_content"):
            if field_name in content:
                content = content[field_name]
                break
        else:
            raise StructuredOutputFailure(
                "structured output has no documented content field",
                category="L",
                raw_output=content,
            )
    if not isinstance(content, str):
        raise StructuredOutputFailure("structured output is not text", category="H", raw_output=content)
    text = content.strip()
    if not text:
        raise StructuredOutputFailure("structured output is empty", category="A", raw_output=content)
    if text.startswith("```") and text.endswith("```"):
        lines = text.splitlines()
        if len(lines) >= 2 and lines[0].strip().startswith("```") and lines[-1].strip() == "```":
            return "\n".join(lines[1:-1]).strip(), "B"
    return text, None


def parse_structured_output(
    output_type: type[Any],
    content: Any,
    *,
    payload_model: type[BaseModel] | None = None,
    finish_reason: str | None = None,
) -> Any:
    """Parse JSON and validate the requested Pydantic or project model."""
    text, _ = normalize_structured_content(content)
    if finish_reason == "length":
        raise StructuredOutputFailure(
            "structured output was truncated",
            category="I",
            raw_output=text,
        )
    decoder = json.JSONDecoder()
    try:
        payload, end = decoder.raw_decode(text)
    except json.JSONDecodeError as exc:
        category = "C" if _looks_like_prose_wrapped_json(text) else "D"
        if _looks_like_reasoning(text):
            category = "J"
        raise StructuredOutputFailure(
            "structured output is not valid JSON",
            category=category,
            raw_output=text,
            validation_error=str(exc),
        ) from exc
    trailing = text[end:].strip()
    if trailing:
        category = "K" if trailing.startswith(("{", "[")) else "C"
        raise StructuredOutputFailure(
            "structured output contains trailing content",
            category=category,
            raw_output=text,
        )
    if not isinstance(payload, Mapping):
        raise StructuredOutputFailure(
            "structured output must be an object",
            category="E",
            raw_output=text,
        )
    model = payload_model
    if model is None and isinstance(output_type, type) and issubclass(output_type, BaseModel):
        model = output_type
    if model is None:
        return payload
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        category = _validation_category(exc)
        raise StructuredOutputFailure(
            "structured output failed schema validation",
            category=category,
            raw_output=text,
            validation_error=_validation_summary(exc),
        ) from exc


def parse_with_repair(
    output_type: type[Any],
    content: Any,
    *,
    schema: Mapping[str, Any],
    repair: RepairCallback | None = None,
    payload_model: type[BaseModel] | None = None,
    finish_reason: str | None = None,
) -> StructuredOutputResult:
    """Parse once, then allow exactly one bounded structured repair request."""
    try:
        return StructuredOutputResult(
            value=parse_structured_output(
                output_type,
                content,
                payload_model=payload_model,
                finish_reason=finish_reason,
            )
        )
    except StructuredOutputFailure as initial:
        if repair is None:
            raise
        repaired_content = repair(
            initial.raw_output or "",
            schema,
            initial.validation_error or STRUCTURED_FAILURE_CATEGORIES[initial.category],
        )
        try:
            value = parse_structured_output(output_type, repaired_content, payload_model=payload_model)
        except StructuredOutputFailure as repaired:
            raise StructuredOutputFailure(
                "structured repair remained invalid",
                category=repaired.category,
                raw_output=repaired.raw_output,
                validation_error=repaired.validation_error,
                repair_attempted=True,
                repair_failure_reason=repaired.category,
                initial_failure_category=initial.category,
            ) from repaired
        return StructuredOutputResult(
            value=value,
            repair_attempted=True,
            repair_success=True,
            initial_failure_category=initial.category,
            raw_output=initial.raw_output,
        )


def sanitize_raw_output(value: Any, *, limit: int = 4000) -> str:
    """Keep diagnostics useful while removing known secret/header material."""
    try:
        text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        text = str(value)
    api_key = os.environ.get("POLZA_API_KEY")
    if api_key:
        text = text.replace(api_key, "<redacted>")
    text = re.sub(r"(?i)(authorization\s*[:=]\s*bearer\s+)[^\s\"']+", r"\1<redacted>", text)
    if len(text) > limit:
        text = text[: limit - 14] + "...[truncated]"
    return text


def _validation_category(error: ValidationError) -> str:
    error_types = {str(item.get("type", "")) for item in error.errors()}
    if "missing" in error_types:
        return "F"
    if any("literal" in item or item == "enum" for item in error_types):
        return "G"
    if any(item.endswith("_type") or item in {"int_parsing", "float_parsing", "bool_parsing"} for item in error_types):
        return "H"
    return "E"


def _validation_summary(error: ValidationError) -> str:
    return "; ".join(
        f"{'.'.join(str(part) for part in item.get('loc', ()))}:{item.get('type', 'validation')}"
        for item in error.errors()[:4]
    )


def _looks_like_prose_wrapped_json(text: str) -> bool:
    first = min((index for index in (text.find("{"), text.find("[")) if index >= 0), default=-1)
    return first > 0


def _looks_like_reasoning(text: str) -> bool:
    lowered = text.lower()
    return "<think>" in lowered or "analysis:" in lowered or "reasoning:" in lowered


def _safe_text(value: Any) -> str | None:
    return None if value is None else sanitize_raw_output(str(value), limit=1000)
