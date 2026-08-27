from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import numpy as np

from aios_track2.domain import (
    ControlSchedule,
    FieldState,
    Provenance,
    Trajectory,
    TrajectoryPoint,
    WellMode,
)
from aios_track2.graph import WellGraph
from aios_track2.simulator.base import SimulatorStatus

from .dataset import TrajectoryDataset
from .ensemble import RidgeEnsemble
from .ood import StandardizedDistanceOod


@dataclass(frozen=True, slots=True)
class TrajectorySurrogateConfig:
    members: int = 5
    alpha: float = 1.0
    seed: int = 42
    ood_quantile: float = 0.99


class EnsembleTrajectoryProvider:
    """Compact or graph-conditioned tabular trajectory ensemble adapter."""

    provenance = Provenance.PREDICTED
    _supported_features = {
        "target_rate",
        "is_producer",
        "is_injector",
        "previous_wlpr",
        "previous_womr",
        "previous_wwir",
        "month_index",
        "neighbor_wlpr",
        "neighbor_womr",
        "neighbor_wwir",
    }
    _supported_targets = {
        "wlpr",
        "womr",
        "wwir",
        "bhp",
        "thp",
        "monthly_liquid",
        "monthly_oil",
        "monthly_injection",
        "weff",
    }

    def __init__(
        self,
        config: TrajectorySurrogateConfig | None = None,
        *,
        graph: WellGraph | None = None,
    ) -> None:
        self.config = config or TrajectorySurrogateConfig()
        self.graph = graph
        self.name = "graph-ridge-trajectory-ensemble" if graph is not None else "compact-ridge-trajectory-ensemble"
        self._ensemble = RidgeEnsemble(
            members=self.config.members, alpha=self.config.alpha, seed=self.config.seed
        )
        self._ood = StandardizedDistanceOod(quantile=self.config.ood_quantile)
        self._feature_names: tuple[str, ...] = ()
        self._target_names: tuple[str, ...] = ()
        self._fitted = False

    def fit(self, dataset: TrajectoryDataset) -> "EnsembleTrajectoryProvider":
        unknown_features = set(dataset.feature_names) - self._supported_features
        unknown_targets = set(dataset.target_names) - self._supported_targets
        if unknown_features or unknown_targets:
            raise ValueError(
                f"unsupported schema; features={sorted(unknown_features)}, targets={sorted(unknown_targets)}"
            )
        if self.graph is None and any(name.startswith("neighbor_") for name in dataset.feature_names):
            raise ValueError("neighbor features require a graph")
        self._ensemble.fit(dataset.features, dataset.targets)
        self._ood.fit(dataset.features)
        self._feature_names = dataset.feature_names
        self._target_names = dataset.target_names
        self._fitted = True
        return self

    def status(self) -> SimulatorStatus:
        return SimulatorStatus(
            available=self._fitted,
            authoritative=False,
            provenance=self.provenance,
            detail=(
                "Fitted trajectory surrogate; predictions are unverified by Model Z."
                if self._fitted
                else "Trajectory surrogate is not fitted."
            ),
        )

    def predict(self, state: FieldState, schedule: ControlSchedule) -> Trajectory:
        if not self._fitted:
            raise RuntimeError("trajectory surrogate is not fitted")
        state_by_well = {well.well_id: well for well in state.wells}
        rows: list[list[float]] = []
        keys: list[tuple[object, str, WellMode]] = []
        for month_index, step in enumerate(schedule.steps):
            for control in step.controls:
                previous = state_by_well.get(control.well_id)
                neighbors = self._neighbor_state(control.well_id, state_by_well)
                values = {
                    "target_rate": control.target_rate,
                    "is_producer": float(control.mode is WellMode.PRODUCER),
                    "is_injector": float(control.mode is WellMode.INJECTOR),
                    "previous_wlpr": previous.wlpr if previous else 0.0,
                    "previous_womr": previous.womr if previous else 0.0,
                    "previous_wwir": previous.wwir if previous else 0.0,
                    "month_index": float(month_index),
                    "neighbor_wlpr": neighbors[0],
                    "neighbor_womr": neighbors[1],
                    "neighbor_wwir": neighbors[2],
                }
                rows.append([values[name] for name in self._feature_names])
                keys.append((step.date, control.well_id, control.mode))
        features = np.asarray(rows, dtype=np.float64)
        prediction = self._ensemble.predict(features)
        ood = self._ood.assess(features)
        points: list[TrajectoryPoint] = []
        clipped = 0
        for key, target_row in zip(keys, prediction.mean, strict=True):
            values: dict[str, float] = {}
            for name, value in zip(self._target_names, target_row, strict=True):
                if value < 0:
                    clipped += 1
                values[name] = max(0.0, float(value))
            points.append(TrajectoryPoint(key[0], key[1], key[2], **values))
        return Trajectory(
            tuple(sorted(points, key=lambda item: (item.date, item.well_id))),
            provider=self.name,
            provenance=self.provenance,
            metadata={
                "provider_version": "ridge-ensemble-provider-v1",
                "model_version": self.name,
                "dataset_version": "fitted_runtime_dataset",
                "feature_schema_version": ",".join(self._feature_names),
                "ensemble_disagreement": float(np.max(prediction.disagreement, initial=0.0)),
                "ood_score": float(np.max(ood.scores, initial=0.0)),
                "ood_threshold": ood.threshold,
                "trust_region_distance": float(np.max(ood.scores, initial=0.0)),
                "is_ood": bool(np.any(ood.is_ood)),
                "negative_predictions_clipped": clipped,
                "warning": "Predicted trajectory; unverified by high-fidelity Model Z.",
            },
        )

    def _neighbor_state(
        self, well_id: str, state_by_well: Mapping[str, object]
    ) -> tuple[float, float, float]:
        if self.graph is None:
            return 0.0, 0.0, 0.0
        states = [state_by_well[item] for item in self.graph.neighbors(well_id) if item in state_by_well]
        if not states:
            return 0.0, 0.0, 0.0
        return (
            float(np.mean([item.wlpr for item in states])),
            float(np.mean([item.womr for item in states])),
            float(np.mean([item.wwir for item in states])),
        )
