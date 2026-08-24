from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray


FloatArray = NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class TrajectoryDataset:
    features: FloatArray
    targets: FloatArray
    feature_names: tuple[str, ...]
    target_names: tuple[str, ...]
    time_index: FloatArray
    provenance: str

    def __post_init__(self) -> None:
        if self.features.ndim != 2 or self.targets.ndim != 2:
            raise ValueError("features and targets must be 2D")
        if len(self.features) != len(self.targets) or len(self.features) != len(self.time_index):
            raise ValueError("features, targets, and time_index must have equal row counts")
        if self.features.shape[1] != len(self.feature_names):
            raise ValueError("feature_names do not match feature columns")
        if self.targets.shape[1] != len(self.target_names):
            raise ValueError("target_names do not match target columns")
        if not np.isfinite(self.features).all() or not np.isfinite(self.targets).all():
            raise ValueError("dataset contains NaN or infinite values")


@dataclass(frozen=True, slots=True)
class ChronologicalSplit:
    train: TrajectoryDataset
    validation: TrajectoryDataset
    test: TrajectoryDataset


def _subset(dataset: TrajectoryDataset, indices: NDArray[np.int64]) -> TrajectoryDataset:
    return TrajectoryDataset(
        dataset.features[indices],
        dataset.targets[indices],
        dataset.feature_names,
        dataset.target_names,
        dataset.time_index[indices],
        dataset.provenance,
    )


def chronological_split(
    dataset: TrajectoryDataset, *, train_fraction: float = 0.7, validation_fraction: float = 0.15
) -> ChronologicalSplit:
    if not 0 < train_fraction < 1 or not 0 < validation_fraction < 1:
        raise ValueError("split fractions must be in (0, 1)")
    if train_fraction + validation_fraction >= 1:
        raise ValueError("train + validation fractions must be below 1")
    count = len(dataset.features)
    if count < 6:
        raise ValueError("at least six rows are required for a three-way split")
    order = np.argsort(dataset.time_index, kind="stable")
    train_end = max(1, int(count * train_fraction))
    validation_end = max(train_end + 1, int(count * (train_fraction + validation_fraction)))
    validation_end = min(validation_end, count - 1)
    return ChronologicalSplit(
        _subset(dataset, order[:train_end]),
        _subset(dataset, order[train_end:validation_end]),
        _subset(dataset, order[validation_end:]),
    )
