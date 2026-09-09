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
    diversity_strategy: str = "legacy"
    multiwell_enabled: bool = False
    single_candidate_share: float = 0.4
    pair_candidate_share: float = 0.35
    triplet_candidate_share: float = 0.15
    exploration_candidate_share: float = 0.1

    def apply(self, optimizer: Any) -> Any:
        return replace(
            optimizer,
            max_selected_wells=self.max_selected_wells,
            max_discrete_candidates=self.max_discrete_candidates,
            diversity_strategy=self.diversity_strategy,
            multiwell_enabled=self.multiwell_enabled,
            single_candidate_share=self.single_candidate_share,
            pair_candidate_share=self.pair_candidate_share,
            triplet_candidate_share=self.triplet_candidate_share,
            exploration_candidate_share=self.exploration_candidate_share,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.preset_id,
            "label": self.label,
            "description": self.description,
            "max_selected_wells": self.max_selected_wells,
            "max_discrete_candidates": self.max_discrete_candidates,
            "diversity_strategy": self.diversity_strategy,
            "multiwell_enabled": self.multiwell_enabled,
            "candidate_stage_shares": {
                "single": self.single_candidate_share,
                "pair": self.pair_candidate_share,
                "triplet": self.triplet_candidate_share,
                "exploration": self.exploration_candidate_share,
            },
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
    SearchPreset(
        "evidence_fixed_mas",
        "Evidence MAS / Balanced Multi-well (experimental)",
        "Goal-2-backed intent breadth with bounded single/pair/triplet admission",
        max_selected_wells=8,
        max_discrete_candidates=16,
        diversity_strategy="balanced_multiwell",
        multiwell_enabled=True,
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
