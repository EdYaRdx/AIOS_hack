from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from aios_track2.domain import ControlSchedule


class ConstraintKind(StrEnum):
    HARD_REJECT = "hard_reject"
    REPAIRABLE = "repairable"
    WARNING = "warning"
    UNKNOWN_UNCONFIGURED = "unknown_unconfigured"


class ConstraintStatus(StrEnum):
    SATISFIED = "satisfied"
    VIOLATED = "violated"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class ConstraintViolation:
    constraint: str
    kind: ConstraintKind
    status: ConstraintStatus
    message: str
    well_id: str | None = None
    observed: float | None = None
    limit: float | None = None
    margin: float | None = None


@dataclass(frozen=True, slots=True)
class RepairOperation:
    constraint: str
    well_id: str
    date: str
    before: float
    after: float


@dataclass(frozen=True, slots=True)
class ConstraintReport:
    feasible: bool
    validation_ready: bool
    schedule: ControlSchedule
    violations: tuple[ConstraintViolation, ...]
    repairs: tuple[RepairOperation, ...]

    @property
    def hard_violations(self) -> tuple[ConstraintViolation, ...]:
        return tuple(item for item in self.violations if item.kind is ConstraintKind.HARD_REJECT)
