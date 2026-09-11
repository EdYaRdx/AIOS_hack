from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from aios_track2.domain import ControlSchedule, FieldState, Provenance, Trajectory
from aios_track2.domain import TrajectoryPoint
from aios_track2.simulator import SimulatorStatus, TRAJECTORY_UNITS, TrajectoryProvider

from .wellst_backend import WellSTBackend, WellSTArtifactInfo


class TeamSurrogateTrajectoryProvider:
    """Product adapter for the team's replaceable provisional WellST artifact."""

    name = "team_surrogate"
    provenance = Provenance.PREDICTED
    trajectory_units = TRAJECTORY_UNITS

    def __init__(
        self,
        artifact_path: str | Path,
        *,
        device: str = "auto",
        provider_name: str = "team_surrogate",
    ) -> None:
        self.artifact_path = Path(artifact_path).resolve()
        self.backend = WellSTBackend(self.artifact_path, device=device)
        self.name = provider_name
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


class EnsembleTeamSurrogateTrajectoryProvider:
    """Mean prediction adapter for a fixed set of compatible WellST artifacts.

    The ensemble is deliberately a trajectory provider, not an economic or
    search component.  Disagreement is diagnostic only because these package
    manifests do not provide calibrated uncertainty.
    """

    name = "team_surrogate_ensemble"
    provenance = Provenance.PREDICTED
    trajectory_units = TRAJECTORY_UNITS
    _TARGET_FIELDS = (
        "wlpr",
        "womr",
        "wwir",
        "bhp",
        "thp",
        "monthly_liquid",
        "monthly_oil",
        "monthly_injection",
        "weff",
    )

    def __init__(self, artifact_paths: tuple[str | Path, ...], *, device: str = "auto") -> None:
        if len(artifact_paths) < 2:
            raise ValueError("surrogate ensemble requires at least two artifacts")
        self.artifact_paths = tuple(Path(path).resolve() for path in artifact_paths)
        self.backends = tuple(WellSTBackend(path, device=device) for path in self.artifact_paths)
        self.invocation_count = 0
        self.last_member_trajectories: tuple[Trajectory, ...] = ()
        first = self.backends[0]
        identity = (
            first.config.num_wells,
            first.info.feature_schema_version,
            first.info.target_schema_version,
            first.config.prediction_mode,
        )
        for backend in self.backends[1:]:
            current = (
                backend.config.num_wells,
                backend.info.feature_schema_version,
                backend.info.target_schema_version,
                backend.config.prediction_mode,
            )
            if current != identity:
                raise ValueError("surrogate ensemble artifacts are not contract-compatible")

    def provider_metadata(self) -> dict[str, Any]:
        members = [backend.info.to_dict() for backend in self.backends]
        return {
            "provider": self.name,
            "artifact_id": [item["artifact_id"] for item in members],
            "member_artifacts": members,
            "ensemble_members": len(members),
            "ensemble_weights": [1.0 / len(members)] * len(members),
            "prediction_mode": self.backends[0].config.prediction_mode,
            "uncertainty_available": False,
            "uncertainty_calibrated": False,
            "ood_status": "not_available_in_uncalibrated_ensemble",
        }

    def status(self) -> SimulatorStatus:
        member_ids = ", ".join(backend.info.artifact_id for backend in self.backends)
        return SimulatorStatus(
            available=True,
            authoritative=False,
            provenance=Provenance.PREDICTED,
            detail=f"Loaded provisional WellST ensemble ({member_ids}).",
        )

    def predict(self, state: FieldState, schedule: ControlSchedule) -> Trajectory:
        self.invocation_count += 1
        predictions = tuple(backend.predict(state, schedule, provider_name=self.name) for backend in self.backends)
        self.last_member_trajectories = predictions
        reference_points = predictions[0].points
        for prediction in predictions[1:]:
            if tuple((point.date, point.well_id, point.mode) for point in prediction.points) != tuple(
                (point.date, point.well_id, point.mode) for point in reference_points
            ):
                raise ValueError("surrogate ensemble members returned incompatible trajectories")
        values = np.asarray(
            [[getattr(point, field) for field in self._TARGET_FIELDS] for prediction in predictions for point in prediction.points],
            dtype=np.float64,
        ).reshape(len(predictions), len(reference_points), len(self._TARGET_FIELDS))
        mean = values.mean(axis=0)
        std = values.std(axis=0)
        points = tuple(
            TrajectoryPoint(
                point.date,
                point.well_id,
                point.mode,
                **{field: float(mean[index, field_index]) for field_index, field in enumerate(self._TARGET_FIELDS)},
            )
            for index, point in enumerate(reference_points)
        )
        metadata = dict(predictions[0].metadata)
        metadata.update(
            {
                "provider_version": "team-surrogate-wellst-ensemble-v1",
                "model_version": "+".join(backend.info.artifact_id for backend in self.backends),
                "artifact_id": [backend.info.artifact_id for backend in self.backends],
                "member_artifacts": [backend.info.to_dict() for backend in self.backends],
                "ensemble_members": len(self.backends),
                "ensemble_weights": [1.0 / len(self.backends)] * len(self.backends),
                "ensemble_disagreement": float(np.max(std)),
                "ensemble_disagreement_by_target": {
                    field: float(std[:, field_index].max())
                    for field_index, field in enumerate(self._TARGET_FIELDS)
                },
                "uncertainty_available": False,
                "uncertainty_calibrated": False,
                "ood_status": "not_available_in_uncalibrated_ensemble",
                "available_fields": list(self._TARGET_FIELDS),
            }
        )
        return Trajectory(
            points,
            provider=self.name,
            provenance=Provenance.PREDICTED,
            metadata=metadata,
        )


__all__ = ["EnsembleTeamSurrogateTrajectoryProvider", "TeamSurrogateTrajectoryProvider"]
