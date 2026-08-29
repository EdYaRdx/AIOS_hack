from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from aios_track2.data import WellLocation
from aios_track2.graph import build_knn_graph

from .scenario import OptimizationScenario


@dataclass(frozen=True, slots=True)
class RegionMap:
    """Deterministic well-to-region mapping with explicit provenance.

    A spatial map is a grouping aid for search only. It is not a claim about
    pressure communication, connectivity, or hydrodynamic influence.
    """

    mapping: Mapping[str, str]
    mode: str
    provenance: str
    warning: str | None = None

    @property
    def region_ids(self) -> tuple[str, ...]:
        return tuple(sorted(set(self.mapping.values())))

    def to_dict(self) -> dict[str, object]:
        return {
            "mapping": dict(sorted(self.mapping.items())),
            "mode": self.mode,
            "provenance": self.provenance,
            "region_ids": list(self.region_ids),
            "warning": self.warning,
        }


def resolve_region_map(scenario: OptimizationScenario) -> RegionMap:
    well_ids = scenario.baseline_schedule.well_ids
    if scenario.region_mapping:
        mapping = {well_id: scenario.region_mapping.get(well_id, "field") for well_id in well_ids}
        provenance = (
            "scenario_explicit_region_map"
            if scenario.region_provenance == "field_wide_fallback"
            else scenario.region_provenance
        )
        return RegionMap(mapping, "explicit", provenance)

    if scenario.region_mode == "spatial" and scenario.well_locations:
        locations = tuple(
            WellLocation(well_id, "", coordinates[0], coordinates[1])
            for well_id, coordinates in sorted(scenario.well_locations.items())
        )
        graph = build_knn_graph(locations, k=1, region_size=scenario.region_size)
        mapping = {well_id: graph.regions.get(well_id, "field") for well_id in well_ids}
        return RegionMap(
            mapping,
            "spatial",
            (
                "project_spatial_region_generation"
                if scenario.region_provenance == "field_wide_fallback"
                else scenario.region_provenance
            ),
            "Geometric grouping is not a hydrodynamic connectivity claim.",
        )

    return RegionMap(
        {well_id: "field" for well_id in well_ids},
        "field",
        scenario.region_provenance or "field_wide_fallback",
        "Field-wide fallback has no regional hydrodynamic interpretation.",
    )
