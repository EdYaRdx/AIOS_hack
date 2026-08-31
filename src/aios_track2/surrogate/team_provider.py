from __future__ import annotations

from pathlib import Path
from typing import Any

from aios_track2.domain import ControlSchedule, FieldState, Provenance, Trajectory
from aios_track2.simulator import SimulatorStatus, TRAJECTORY_UNITS, TrajectoryProvider

from .wellst_backend import WellSTBackend, WellSTArtifactInfo


class TeamSurrogateTrajectoryProvider:
    """Product adapter for the team's replaceable provisional WellST artifact."""

    name = "team_surrogate"
    provenance = Provenance.PREDICTED
    trajectory_units = TRAJECTORY_UNITS

    def __init__(self, artifact_path: str | Path, *, device: str = "auto") -> None:
        self.artifact_path = Path(artifact_path).resolve()
        self.backend = WellSTBackend(self.artifact_path, device=device)
        self.invocation_count = 0

    @property
    def artifact_info(self) -> WellSTArtifactInfo:
        return self.backend.info

    def provider_metadata(self) -> dict[str, Any]:
        return self.artifact_info.to_dict()

    def status(self) -> SimulatorStatus:
        return self.backend.status()

    def predict(self, state: FieldState, schedule: ControlSchedule) -> Trajectory:
        self.invocation_count += 1
        return self.backend.predict(state, schedule, provider_name=self.name)


__all__ = ["TeamSurrogateTrajectoryProvider"]
