from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any


@dataclass(frozen=True, slots=True)
class SearchPreset:
    """Explicitly tested generator scope and candidate-admission settings."""

    preset_id: str
    label: str
    description: str
    max_selected_wells: int
    max_discrete_candidates: int

    def apply(self, optimizer: Any) -> Any:
        return replace(
            optimizer,
            max_selected_wells=self.max_selected_wells,
            max_discrete_candidates=self.max_discrete_candidates,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.preset_id,
            "label": self.label,
            "description": self.description,
            "max_selected_wells": self.max_selected_wells,
            "max_discrete_candidates": self.max_discrete_candidates,
        }


SEARCH_PRESETS = (
    SearchPreset(
        "benchmark_narrow",
        "Benchmark / Narrow",
        "Frozen Phase-10 candidate scope and admission cap",
        max_selected_wells=1,
        max_discrete_candidates=2,
    ),
    SearchPreset(
        "recommended_wide_16",
        "Recommended Wide-16",
        "Evidence-backed generator scope and admission cap",
        max_selected_wells=2,
        max_discrete_candidates=16,
    ),
)
_SEARCH_PRESET_BY_ID = {item.preset_id: item for item in SEARCH_PRESETS}


def resolve_search_preset(preset_id: str) -> SearchPreset:
    try:
        return _SEARCH_PRESET_BY_ID[preset_id]
    except KeyError as exc:
        raise ValueError(f"unsupported search_preset: {preset_id}") from exc


def infer_search_preset(optimizer: Any) -> str:
    for preset in SEARCH_PRESETS:
        if (
            optimizer.max_selected_wells == preset.max_selected_wells
            and optimizer.max_discrete_candidates == preset.max_discrete_candidates
        ):
            return preset.preset_id
    return "custom"
