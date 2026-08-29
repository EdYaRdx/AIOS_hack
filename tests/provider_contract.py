from __future__ import annotations

from aios_track2.domain import ControlSchedule, FieldState, Provenance
from aios_track2.simulator import (
    REQUIRED_TRAJECTORY_METADATA_KEYS,
    TrajectoryProvider,
    TrajectoryValidator,
)


def assert_provider_conforms(
    provider: TrajectoryProvider,
    state: FieldState,
    schedule: ControlSchedule,
    *,
    expected_provenance: Provenance,
) -> None:
    status = provider.status()
    assert status.available
    assert not status.authoritative
    trajectory = provider.predict(state, schedule)
    assert trajectory.provider == provider.name
    assert trajectory.provenance is expected_provenance
    assert trajectory.points
    assert all(key in trajectory.metadata for key in REQUIRED_TRAJECTORY_METADATA_KEYS)
    TrajectoryValidator().validate(
        trajectory,
        expected_well_ids=schedule.well_ids,
        expected_dates=tuple(step.date for step in schedule.steps),
        expected_provider=provider.name,
        expected_provenance=expected_provenance,
        expected_units=getattr(provider, "trajectory_units", None),
    )
    assert not any(type(value).__module__.startswith(("torch", "tensorflow")) for value in trajectory.metadata.values())
