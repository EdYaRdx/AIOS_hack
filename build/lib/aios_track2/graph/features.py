from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np
from numpy.typing import NDArray

from .topology import WellGraph


def augment_with_neighbor_mean(
    features: Mapping[str, Sequence[float]], graph: WellGraph
) -> dict[str, NDArray[np.float64]]:
    """Append neighbor means; graph conditioning remains experimental."""
    result: dict[str, NDArray[np.float64]] = {}
    for well_id, values in features.items():
        own = np.asarray(values, dtype=np.float64)
        neighbor_values = [np.asarray(features[item], dtype=np.float64) for item in graph.neighbors(well_id) if item in features]
        neighbor_mean = np.mean(neighbor_values, axis=0) if neighbor_values else np.zeros_like(own)
        result[well_id] = np.concatenate((own, neighbor_mean))
    return result
