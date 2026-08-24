from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray


FloatArray = NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class EnsemblePrediction:
    mean: FloatArray
    std: FloatArray
    members: FloatArray

    @property
    def disagreement(self) -> FloatArray:
        return np.max(self.std, axis=1)


class _RidgeModel:
    def __init__(self, alpha: float) -> None:
        self.alpha = alpha
        self.mean_: FloatArray | None = None
        self.scale_: FloatArray | None = None
        self.coefficients_: FloatArray | None = None

    def fit(self, features: FloatArray, targets: FloatArray) -> None:
        self.mean_ = features.mean(axis=0)
        self.scale_ = features.std(axis=0)
        self.scale_[self.scale_ < 1e-12] = 1.0
        normalized = (features - self.mean_) / self.scale_
        design = np.column_stack((np.ones(len(normalized)), normalized))
        penalty = np.eye(design.shape[1]) * self.alpha
        penalty[0, 0] = 0.0
        self.coefficients_ = np.linalg.solve(design.T @ design + penalty, design.T @ targets)

    def predict(self, features: FloatArray) -> FloatArray:
        if self.mean_ is None or self.scale_ is None or self.coefficients_ is None:
            raise RuntimeError("model is not fitted")
        normalized = (features - self.mean_) / self.scale_
        return np.column_stack((np.ones(len(normalized)), normalized)) @ self.coefficients_


class RidgeEnsemble:
    def __init__(self, *, members: int = 5, alpha: float = 1.0, seed: int = 42) -> None:
        if members < 2:
            raise ValueError("an uncertainty ensemble requires at least two members")
        if alpha < 0:
            raise ValueError("alpha must be non-negative")
        self.member_count = members
        self.alpha = alpha
        self.seed = seed
        self._models: list[_RidgeModel] = []

    def fit(self, features: FloatArray, targets: FloatArray) -> "RidgeEnsemble":
        if features.ndim != 2 or targets.ndim != 2 or len(features) != len(targets):
            raise ValueError("features and targets must be aligned 2D arrays")
        if not np.isfinite(features).all() or not np.isfinite(targets).all():
            raise ValueError("training data contains NaN or infinite values")
        rng = np.random.default_rng(self.seed)
        self._models = []
        for _ in range(self.member_count):
            indices = rng.integers(0, len(features), size=len(features))
            model = _RidgeModel(self.alpha)
            model.fit(features[indices], targets[indices])
            self._models.append(model)
        return self

    def predict(self, features: FloatArray) -> EnsemblePrediction:
        if not self._models:
            raise RuntimeError("ensemble is not fitted")
        if not np.isfinite(features).all():
            raise ValueError("prediction features contain NaN or infinite values")
        members = np.stack([model.predict(features) for model in self._models], axis=0)
        return EnsemblePrediction(members.mean(axis=0), members.std(axis=0), members)
