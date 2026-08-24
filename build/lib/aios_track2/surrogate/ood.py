from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray


FloatArray = NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class OodAssessment:
    scores: FloatArray
    is_ood: NDArray[np.bool_]
    threshold: float


class StandardizedDistanceOod:
    def __init__(self, *, quantile: float = 0.99) -> None:
        if not 0.5 < quantile < 1:
            raise ValueError("quantile must be between 0.5 and 1")
        self.quantile = quantile
        self.mean_: FloatArray | None = None
        self.scale_: FloatArray | None = None
        self.threshold_: float | None = None

    def fit(self, features: FloatArray) -> "StandardizedDistanceOod":
        if features.ndim != 2 or len(features) < 2 or not np.isfinite(features).all():
            raise ValueError("finite 2D training features are required")
        self.mean_ = features.mean(axis=0)
        self.scale_ = features.std(axis=0)
        self.scale_[self.scale_ < 1e-12] = 1.0
        scores = self._scores(features)
        self.threshold_ = float(np.quantile(scores, self.quantile))
        return self

    def _scores(self, features: FloatArray) -> FloatArray:
        if self.mean_ is None or self.scale_ is None:
            raise RuntimeError("OOD detector is not fitted")
        normalized = (features - self.mean_) / self.scale_
        return np.sqrt(np.mean(normalized**2, axis=1))

    def assess(self, features: FloatArray) -> OodAssessment:
        if self.threshold_ is None:
            raise RuntimeError("OOD detector is not fitted")
        scores = self._scores(features)
        return OodAssessment(scores, scores > self.threshold_, self.threshold_)
