from __future__ import annotations

import calendar
from dataclasses import dataclass
from math import exp

from aios_track2.domain import (
    ControlSchedule,
    FieldState,
    Provenance,
    Trajectory,
    TrajectoryPoint,
    WellMode,
)

from .base import SimulatorStatus, TRAJECTORY_UNITS


@dataclass(frozen=True, slots=True)
class SyntheticProviderConfig:
    oil_fraction: float = 0.35
    monthly_decline: float = 0.01
    producer_bhp: float = 120.0
    injector_bhp: float = 250.0
    thp: float = 30.0

    def __post_init__(self) -> None:
        if not 0 <= self.oil_fraction <= 1:
            raise ValueError("oil_fraction must be in [0, 1]")
        if self.monthly_decline < 0:
            raise ValueError("monthly_decline must be non-negative")


class SyntheticDeclineProvider:
    """Deterministic mock for integration tests; never a Model Z truth source."""

    name = "synthetic-decline-mock"
    provenance = Provenance.SYNTHETIC_MOCK
    trajectory_units = TRAJECTORY_UNITS

    def __init__(self, config: SyntheticProviderConfig | None = None) -> None:
        self.config = config or SyntheticProviderConfig()

    def status(self) -> SimulatorStatus:
        return SimulatorStatus(
            available=True,
            authoritative=False,
            provenance=self.provenance,
            detail="Deterministic synthetic/mock trajectory provider for tests and demos only.",
        )

    def predict(self, state: FieldState, schedule: ControlSchedule) -> Trajectory:
        del state
        points: list[TrajectoryPoint] = []
        for month_index, step in enumerate(schedule.steps):
            days = calendar.monthrange(step.date.year, step.date.month)[1]
            decline = exp(-self.config.monthly_decline * month_index)
            for control in step.controls:
                if control.mode is WellMode.PRODUCER:
                    liquid_rate = control.target_rate
                    oil_rate = liquid_rate * self.config.oil_fraction * decline
                    point = TrajectoryPoint(
                        step.date,
                        control.well_id,
                        WellMode.PRODUCER,
                        wlpr=liquid_rate,
                        womr=oil_rate,
                        bhp=self.config.producer_bhp,
                        thp=self.config.thp,
                        monthly_liquid=liquid_rate * days,
                        monthly_oil=oil_rate * days,
                    )
                elif control.mode is WellMode.INJECTOR:
                    injection_rate = control.target_rate
                    point = TrajectoryPoint(
                        step.date,
                        control.well_id,
                        WellMode.INJECTOR,
                        wwir=injection_rate,
                        bhp=self.config.injector_bhp,
                        thp=self.config.thp,
                        monthly_injection=injection_rate * days,
                    )
                else:
                    point = TrajectoryPoint(step.date, control.well_id, WellMode.SHUT, weff=0.0)
                points.append(point)
        return Trajectory(
            tuple(sorted(points, key=lambda item: (item.date, item.well_id))),
            provider=self.name,
            provenance=self.provenance,
            metadata={
                "provider_version": "synthetic-decline-provider-v1",
                "model_version": "not_applicable_synthetic_mock",
                "dataset_version": "not_applicable_synthetic_mock",
                "units": dict(TRAJECTORY_UNITS),
                "warning": "SYNTHETIC/MOCK; not verified against Model Z",
            },
        )
