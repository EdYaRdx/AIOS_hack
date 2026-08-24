from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from aios_track2.domain import ControlSchedule, FieldState, Provenance, Trajectory


class HighFidelityUnavailableError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class SimulatorStatus:
    available: bool
    authoritative: bool
    provenance: Provenance
    detail: str
    blocker_id: str | None = None


class TrajectoryProvider(Protocol):
    name: str
    provenance: Provenance

    def predict(self, state: FieldState, schedule: ControlSchedule) -> Trajectory:
        ...

    def status(self) -> SimulatorStatus:
        ...
