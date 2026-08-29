from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable, Mapping

from aios_track2.domain import (
    ControlSchedule,
    FieldState,
    Provenance,
    Trajectory,
    TrajectoryPoint,
    WellControl,
    WellMode,
)

from .base import ProviderPredictionError, SimulatorStatus, TRAJECTORY_UNITS


ScheduleControlKey = tuple[tuple[str, str, str, float], ...]


@dataclass(frozen=True, slots=True)
class KnownTrajectoryCase:
    match_controls: tuple[WellControl, ...]
    trajectory: Trajectory

    @property
    def key(self) -> ScheduleControlKey:
        return schedule_control_key(self.match_controls)


def schedule_control_key(controls: Iterable[WellControl]) -> ScheduleControlKey:
    return tuple(
        sorted(
            (
                control.well_id,
                control.mode.value,
                control.control_mode,
                round(float(control.target_rate), 10),
            )
            for control in controls
        )
    )


def schedule_key(schedule: ControlSchedule) -> ScheduleControlKey:
    return schedule_control_key(control for step in schedule.steps for control in step.controls)


class KnownStubTrajectoryProvider:
    """Exact lookup provider for offline integration tests.

    This provider contains no reservoir response formula. It returns predefined
    trajectories only when the repaired schedule controls exactly match a known
    case.
    """

    name = "known-stub-trajectory-provider"
    provenance = Provenance.SYNTHETIC_MOCK
    trajectory_units = TRAJECTORY_UNITS

    def __init__(
        self,
        cases: Iterable[KnownTrajectoryCase],
        *,
        provider_version: str = "known-stub-provider-v1",
    ) -> None:
        self.provider_version = provider_version
        self._cases: Mapping[ScheduleControlKey, Trajectory] = {
            case.key: self._with_contract_metadata(case.trajectory) for case in cases
        }
        if not self._cases:
            raise ValueError("KnownStubTrajectoryProvider requires at least one trajectory case")
        self.invocation_count = 0

    def status(self) -> SimulatorStatus:
        return SimulatorStatus(
            available=True,
            authoritative=False,
            provenance=self.provenance,
            detail="Exact predefined trajectory lookup for offline tests; not reservoir physics.",
        )

    def predict(self, state: FieldState, schedule: ControlSchedule) -> Trajectory:
        del state
        self.invocation_count += 1
        key = schedule_key(schedule)
        trajectory = self._cases.get(key)
        if trajectory is None:
            raise ProviderPredictionError(f"no known stub trajectory for schedule key: {key!r}")
        return trajectory

    def _with_contract_metadata(self, trajectory: Trajectory) -> Trajectory:
        metadata = dict(trajectory.metadata)
        metadata.setdefault("provider_version", self.provider_version)
        metadata.setdefault("model_version", "not_applicable_known_stub")
        metadata.setdefault("dataset_version", "not_applicable_known_stub")
        metadata.setdefault("units", dict(TRAJECTORY_UNITS))
        metadata.setdefault("warning", "KNOWN STUB; predefined integration fixture, not Model Z physics")
        return Trajectory(
            trajectory.points,
            provider=self.name,
            provenance=Provenance.SYNTHETIC_MOCK,
            metadata=metadata,
        )


def make_trajectory_point(payload: Mapping[str, object]) -> TrajectoryPoint:
    return TrajectoryPoint(
        date.fromisoformat(str(payload["date"])),
        str(payload["well_id"]),
        WellMode(str(payload["mode"])),
        wlpr=float(payload.get("wlpr", 0.0)),
        womr=float(payload.get("womr", 0.0)),
        wwir=float(payload.get("wwir", 0.0)),
        bhp=float(payload.get("bhp", 0.0)),
        thp=float(payload.get("thp", 0.0)),
        monthly_liquid=float(payload.get("monthly_liquid", 0.0)),
        monthly_oil=float(payload.get("monthly_oil", 0.0)),
        monthly_injection=float(payload.get("monthly_injection", 0.0)),
        weff=float(payload.get("weff", 1.0)),
    )
