from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Mapping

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
    NOT_APPLICABLE = "not_applicable"


class ConstraintKnowledge(StrEnum):
    KNOWN = "known"
    UNKNOWN = "unknown"
    NOT_APPLICABLE = "not_applicable"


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
    knowledge: ConstraintKnowledge = ConstraintKnowledge.KNOWN


@dataclass(frozen=True, slots=True)
class RepairOperation:
    constraint: str
    well_id: str
    date: str
    before: float
    after: float
    before_mode: str | None = None
    after_mode: str | None = None


@dataclass(frozen=True, slots=True)
class ConstraintReport:
    feasible: bool
    validation_ready: bool
    schedule: ControlSchedule
    violations: tuple[ConstraintViolation, ...]
    repairs: tuple[RepairOperation, ...]
    constraint_status: Mapping[str, ConstraintStatus] = field(default_factory=dict)
    unknown_constraints: tuple[str, ...] = ()
    trajectory_checked: bool = False
    diagnostics: Mapping[str, Any] = field(default_factory=dict)

    @property
    def hard_violations(self) -> tuple[ConstraintViolation, ...]:
        return tuple(item for item in self.violations if item.kind is ConstraintKind.HARD_REJECT)

    @property
    def known_constraint_failures(self) -> tuple[ConstraintViolation, ...]:
        return tuple(
            item
            for item in self.violations
            if item.status is ConstraintStatus.VIOLATED
            and item.knowledge is ConstraintKnowledge.KNOWN
        )

    @property
    def submission_feasible(self) -> bool:
        return not self.hard_violations and not self.unknown_constraints

    def merge_trajectory(self, report: "TrajectoryConstraintReport") -> "ConstraintReport":
        statuses = dict(self.constraint_status)
        statuses.update(report.constraint_status)
        unknown = tuple(dict.fromkeys((*self.unknown_constraints, *report.unknown_constraints)))
        violations = (*self.violations, *report.violations)
        diagnostics = dict(self.diagnostics)
        diagnostics.update(report.diagnostics)
        hard = any(item.kind is ConstraintKind.HARD_REJECT for item in violations)
        return ConstraintReport(
            feasible=not hard,
            validation_ready=not hard and not unknown,
            schedule=self.schedule,
            violations=violations,
            repairs=self.repairs,
            constraint_status=statuses,
            unknown_constraints=unknown,
            trajectory_checked=True,
            diagnostics=diagnostics,
        )


@dataclass(frozen=True, slots=True)
class TrajectoryConstraintReport:
    feasible: bool
    constraint_status: Mapping[str, ConstraintStatus] = field(default_factory=dict)
    violations: tuple[ConstraintViolation, ...] = ()
    unknown_constraints: tuple[str, ...] = ()
    diagnostics: Mapping[str, Any] = field(default_factory=dict)
