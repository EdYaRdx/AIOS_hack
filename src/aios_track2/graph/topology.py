from __future__ import annotations

from dataclasses import dataclass
from math import hypot

from aios_track2.data.model_z import WellLocation


@dataclass(frozen=True, slots=True)
class WellEdge:
    source: str
    target: str
    distance: float


@dataclass(frozen=True, slots=True)
class WellGraph:
    nodes: tuple[WellLocation, ...]
    edges: tuple[WellEdge, ...]
    regions: dict[str, str]

    def neighbors(self, well_id: str) -> tuple[str, ...]:
        return tuple(
            edge.target if edge.source == well_id else edge.source
            for edge in self.edges
            if edge.source == well_id or edge.target == well_id
        )


def build_knn_graph(
    locations: tuple[WellLocation, ...], *, k: int = 4, region_size: int = 20
) -> WellGraph:
    if k < 1:
        raise ValueError("k must be positive")
    if region_size < 1:
        raise ValueError("region_size must be positive")
    by_id = {location.well_id: location for location in locations}
    pairs: dict[tuple[str, str], float] = {}
    for location in locations:
        distances = sorted(
            (
                (hypot(location.i - other.i, location.j - other.j), other.well_id)
                for other in locations
                if other.well_id != location.well_id
            ),
            key=lambda item: (item[0], item[1]),
        )
        for distance, other_id in distances[: min(k, len(distances))]:
            pair = tuple(sorted((location.well_id, other_id)))
            pairs[pair] = min(distance, pairs.get(pair, distance))
    edges = tuple(WellEdge(source, target, distance) for (source, target), distance in sorted(pairs.items()))
    regions = {
        well_id: f"r{location.i // region_size}_{location.j // region_size}"
        for well_id, location in by_id.items()
    }
    return WellGraph(tuple(sorted(locations, key=lambda item: item.well_id)), edges, regions)
