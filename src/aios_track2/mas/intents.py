from __future__ import annotations

from dataclasses import dataclass, field, fields, is_dataclass
from datetime import date
from enum import Enum, StrEnum
import json
import math
from typing import Any, Mapping

from aios_track2.optimization import SearchEventType


def to_jsonable(value: Any) -> Any:
    """Convert project contracts to stable transport-neutral JSON values."""
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Mapping):
        return {str(key): to_jsonable(item) for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))}
    if is_dataclass(value):
        return {item.name: to_jsonable(getattr(value, item.name)) for item in fields(value)}
    if isinstance(value, (tuple, list)):
        return [to_jsonable(item) for item in value]
    if isinstance(value, set):
        return [to_jsonable(item) for item in sorted(value, key=str)]
    return value


def stable_json(value: Any) -> str:
    return json.dumps(to_jsonable(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


@dataclass(frozen=True, slots=True)
class SearchTimeWindow:
    start: date
    months: int

    def __post_init__(self) -> None:
        if self.months < 1:
            raise ValueError("search time window months must be positive")

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


class SearchIntentKind(StrEnum):
    """Bounded intent vocabulary; intent metadata never contains numeric controls."""

    EXPLOIT = "exploit"
    EXPLORE = "explore"
    INJECTION_BALANCE = "injection_balance"
    PRODUCTION_ADJUSTMENT = "production_adjustment"
    SHUT_TEST = "shut_test"
    REGIONAL_COORDINATION = "regional_coordination"


@dataclass(frozen=True, slots=True)
class _SearchIntent:
    target_regions: tuple[str, ...] = ()
    candidate_wells: tuple[str, ...] = ()
    start_date: date | None = None
    window_months: int | None = None
    time_window: SearchTimeWindow | None = None
    allowed_events: tuple[SearchEventType, ...] = ()
    priority: Mapping[str, float] = field(default_factory=dict)
    direction: str = "increase"
    magnitude_class: str = "moderate"
    reason_codes: tuple[str, ...] = ()
    confidence: float = 0.0
    intent_type: SearchIntentKind = SearchIntentKind.EXPLOIT
    exploration: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "allowed_events", tuple(SearchEventType(item) for item in self.allowed_events))
        if self.time_window is not None:
            if self.start_date is not None and self.start_date != self.time_window.start:
                raise ValueError("start_date conflicts with time_window.start")
            if self.window_months is not None and self.window_months != self.time_window.months:
                raise ValueError("window_months conflicts with time_window.months")
            object.__setattr__(self, "start_date", self.time_window.start)
            object.__setattr__(self, "window_months", self.time_window.months)
        if self.window_months is not None and self.window_months < 1:
            raise ValueError("window_months must be positive when provided")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be in [0, 1]")
        if any(not str(item).strip() for item in (*self.target_regions, *self.candidate_wells)):
            raise ValueError("intent targets must not be blank")
        if any(not math.isfinite(float(value)) for value in self.priority.values()):
            raise ValueError("intent priorities must be finite")
        object.__setattr__(self, "intent_type", SearchIntentKind(self.intent_type))

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True, slots=True)
class ProductionSearchIntent(_SearchIntent):
    allowed_events: tuple[SearchEventType, ...] = (
        SearchEventType.STOP,
        SearchEventType.RATE_PLATEAU_CHANGE,
        SearchEventType.PRODUCER_REGIONAL_SCALE,
    )


@dataclass(frozen=True, slots=True)
class InjectionSearchIntent(_SearchIntent):
    allowed_events: tuple[SearchEventType, ...] = (
        SearchEventType.STOP,
        SearchEventType.RATE_PLATEAU_CHANGE,
        SearchEventType.INJECTOR_REGIONAL_SCALE,
    )


@dataclass(frozen=True, slots=True)
class ConstraintReview:
    approved: bool = True
    allowed_events: tuple[SearchEventType, ...] = ()
    allowed_event_types: tuple[SearchEventType, ...] = ()
    unknowns: tuple[str, ...] = ()
    unknown_constraints: tuple[str, ...] = ()
    reason_codes: tuple[str, ...] = ()
    provenance: str = "offline_constraint_review"

    def __post_init__(self) -> None:
        object.__setattr__(self, "allowed_events", tuple(SearchEventType(item) for item in self.allowed_events))
        object.__setattr__(self, "allowed_event_types", tuple(SearchEventType(item) for item in self.allowed_event_types))

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True, slots=True)
class EconomicsReview:
    approved: bool = True
    authority: str = "official-organizer-python"
    baseline_economic_value_status: str = "unavailable"
    reason_codes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True, slots=True)
class CoordinatorDecision:
    production_intent: ProductionSearchIntent | None = None
    injection_intent: InjectionSearchIntent | None = None
    constraint_review: ConstraintReview = ConstraintReview()
    economics_review: EconomicsReview = EconomicsReview()
    accepted: bool = True
    rationale: str = "offline deterministic coordinator"
    needs_optimization: bool = True
    continue_planning: bool = False
    selected_regions: tuple[str, ...] = ()
    selected_wells: tuple[str, ...] = ()
    accept_stop: str = "accept"
    reason_codes: tuple[str, ...] = ()
    confidence: float = 0.0

    def __post_init__(self) -> None:
        if self.accept_stop not in {"accept", "stop"}:
            raise ValueError("accept_stop must be 'accept' or 'stop'")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be in [0, 1]")

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)
