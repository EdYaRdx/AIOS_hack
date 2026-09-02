from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
import math
from typing import Any, Mapping


class WellMode(StrEnum):
    PRODUCER = "producer"
    INJECTOR = "injector"
    SHUT = "shut"


class Provenance(StrEnum):
    ORGANIZER = "organizer"
    VERIFIED_HIGH_FIDELITY = "verified_high_fidelity"
    PREDICTED = "predicted"
    SYNTHETIC_MOCK = "synthetic_mock"


def _finite_nonnegative(name: str, value: float) -> None:
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and non-negative, got {value!r}")


@dataclass(frozen=True, slots=True)
class WellControl:
    well_id: str
    mode: WellMode
    target_rate: float = 0.0
    control_mode: str = "RATE"
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.well_id.strip():
            raise ValueError("well_id must not be blank")
        _finite_nonnegative("target_rate", self.target_rate)
        if self.mode is WellMode.SHUT and self.target_rate != 0:
            raise ValueError("a shut well must have target_rate=0")


@dataclass(frozen=True, slots=True)
class ScheduleStep:
    date: date
    controls: tuple[WellControl, ...]

    def __post_init__(self) -> None:
        ids = [control.well_id for control in self.controls]
        if len(ids) != len(set(ids)):
            raise ValueError(f"duplicate well controls on {self.date.isoformat()}")


@dataclass(frozen=True, slots=True)
class ControlSchedule:
    steps: tuple[ScheduleStep, ...]
    name: str = "candidate"
    provenance: Provenance = Provenance.PREDICTED

    def __post_init__(self) -> None:
        dates = [step.date for step in self.steps]
        if dates != sorted(dates):
            raise ValueError("schedule steps must be ordered by date")
        if len(dates) != len(set(dates)):
            raise ValueError("schedule dates must be unique")

    @property
    def well_ids(self) -> tuple[str, ...]:
        return tuple(sorted({control.well_id for step in self.steps for control in step.controls}))


@dataclass(frozen=True, slots=True)
class WellState:
    well_id: str
    mode: WellMode
    wlpr: float = 0.0
    womr: float = 0.0
    wwir: float = 0.0
    bhp: float = 0.0
    thp: float = 0.0

    def __post_init__(self) -> None:
        if not self.well_id.strip():
            raise ValueError("well_id must not be blank")
        for name in ("wlpr", "womr", "wwir", "bhp", "thp"):
            _finite_nonnegative(name, getattr(self, name))


@dataclass(frozen=True, slots=True)
class FieldState:
    date: date
    wells: tuple[WellState, ...]
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        ids = [well.well_id for well in self.wells]
        if len(ids) != len(set(ids)):
            raise ValueError(f"duplicate well states on {self.date.isoformat()}")


@dataclass(frozen=True, slots=True)
class TrajectoryPoint:
    date: date
    well_id: str
    mode: WellMode
    wlpr: float = 0.0
    womr: float = 0.0
    wwir: float = 0.0
    bhp: float = 0.0
    thp: float = 0.0
    monthly_liquid: float = 0.0
    monthly_oil: float = 0.0
    monthly_injection: float = 0.0
    weff: float = 1.0

    def __post_init__(self) -> None:
        if not self.well_id.strip():
            raise ValueError("well_id must not be blank")
        for name in (
            "wlpr",
            "womr",
            "wwir",
            "bhp",
            "thp",
            "monthly_liquid",
            "monthly_oil",
            "monthly_injection",
            "weff",
        ):
            _finite_nonnegative(name, getattr(self, name))


@dataclass(frozen=True, slots=True)
class Trajectory:
    points: tuple[TrajectoryPoint, ...]
    provider: str
    provenance: Provenance
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        keys = [(point.date, point.well_id) for point in self.points]
        if len(keys) != len(set(keys)):
            raise ValueError("trajectory has duplicate date/well points")
        if keys != sorted(keys):
            raise ValueError("trajectory points must be ordered by date and well_id")


@dataclass(frozen=True, slots=True)
class Candidate:
    candidate_id: str
    schedule: ControlSchedule
    parent_id: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.candidate_id.strip():
            raise ValueError("candidate_id must not be blank")
