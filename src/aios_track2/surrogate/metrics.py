from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray


FloatArray = NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class RegressionMetrics:
    target_names: tuple[str, ...]
    mae: tuple[float, ...]
    rmse: tuple[float, ...]
    normalized_rmse: tuple[float, ...]

    def as_dict(self) -> dict[str, dict[str, float]]:
        return {
            name: {"mae": self.mae[index], "rmse": self.rmse[index], "normalized_rmse": self.normalized_rmse[index]}
            for index, name in enumerate(self.target_names)
        }


def regression_metrics(
    actual: FloatArray, predicted: FloatArray, target_names: tuple[str, ...]
) -> RegressionMetrics:
    if actual.shape != predicted.shape or actual.ndim != 2:
        raise ValueError("actual and predicted must be aligned 2D arrays")
    if actual.shape[1] != len(target_names):
        raise ValueError("target_names do not match columns")
    error = predicted - actual
    mae = np.mean(np.abs(error), axis=0)
    rmse = np.sqrt(np.mean(error**2, axis=0))
    scale = np.ptp(actual, axis=0)
    scale[scale < 1e-12] = 1.0
    normalized = rmse / scale
    return RegressionMetrics(
        target_names,
        tuple(float(value) for value in mae),
        tuple(float(value) for value in rmse),
        tuple(float(value) for value in normalized),
    )
