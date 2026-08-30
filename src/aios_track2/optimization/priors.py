"""Historical search evidence and bounded proposal profiles.

The values in this module describe observed Model Z control history.  They
shape local proposal ordering and coverage only; technical constraints remain
owned by ``ConstraintEngine``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Any, Mapping


class SearchProfile(StrEnum):
    CONSERVATIVE = "conservative"
    NORMAL = "normal"
    WIDE = "wide"


@dataclass(frozen=True, slots=True)
class SearchProfileConfig:
    name: SearchProfile
    producer_delta_candidates: tuple[float, ...]
    injector_delta_candidates: tuple[float, ...]

    def __post_init__(self) -> None:
        for field_name, values in (
            ("producer_delta_candidates", self.producer_delta_candidates),
            ("injector_delta_candidates", self.injector_delta_candidates),
        ):
            if not values or any(float(value) <= 0 for value in values):
                raise ValueError(f"{field_name} must contain positive deltas")
            if tuple(sorted(set(float(value) for value in values))) != tuple(float(value) for value in values):
                raise ValueError(f"{field_name} must be sorted and deduplicated")

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name.value,
            "producer_delta_candidates": list(self.producer_delta_candidates),
            "injector_delta_candidates": list(self.injector_delta_candidates),
        }


SEARCH_PROFILES: Mapping[SearchProfile, SearchProfileConfig] = {
    SearchProfile.CONSERVATIVE: SearchProfileConfig(
        SearchProfile.CONSERVATIVE,
        producer_delta_candidates=(5.0,),
        injector_delta_candidates=(5.0, 10.0),
    ),
    SearchProfile.NORMAL: SearchProfileConfig(
        SearchProfile.NORMAL,
        producer_delta_candidates=(5.0, 10.0),
        injector_delta_candidates=(5.0, 10.0, 15.0, 20.0),
    ),
    SearchProfile.WIDE: SearchProfileConfig(
        SearchProfile.WIDE,
        producer_delta_candidates=(5.0, 10.0),
        injector_delta_candidates=(5.0, 10.0, 15.0, 20.0, 25.0),
    ),
}


def resolve_search_profile(value: SearchProfile | str) -> SearchProfile:
    try:
        return value if isinstance(value, SearchProfile) else SearchProfile(str(value).lower())
    except ValueError as exc:
        raise ValueError(f"unsupported search_profile: {value!r}") from exc


@dataclass(frozen=True, slots=True)
class HistoricalSearchPriors:
    """Typed, reproducible Model Z control-history evidence.

    ``same_mode_pairs`` covers the complete parsed control audit, matching the
    existing research evidence.  ``period_*`` fields isolate the Track 2
    period beginning at ``source_period_start``.
    """

    version: str
    source_path: str
    source_description: str
    source_period_start: date
    source_period_end: date
    monthly_steps: int
    well_count: int
    same_mode_pairs: int
    unchanged_pairs: int
    changed_pairs: int
    period_same_mode_pairs: int
    period_unchanged_pairs: int
    period_changed_pairs: int
    producer_changed_samples: int
    injector_changed_samples: int
    producer_delta_counts: Mapping[float, int]
    injector_delta_counts: Mapping[float, int]
    producer_typical_delta: float
    injector_typical_delta: float
    producer_trust_region: float
    injector_trust_region: float
    changed_wells_by_month: int
    producer_delta_p50: float = 5.0
    producer_delta_p90: float = 10.0
    producer_delta_p95: float = 10.0
    injector_delta_p50: float = 5.0
    injector_delta_p90: float = 20.0
    injector_delta_p95: float = 25.0
    kind: str = "search_prior"

    def __post_init__(self) -> None:
        if self.source_period_end < self.source_period_start:
            raise ValueError("historical prior source period is invalid")
        if min(
            self.monthly_steps,
            self.well_count,
            self.same_mode_pairs,
            self.unchanged_pairs,
            self.changed_pairs,
            self.period_same_mode_pairs,
            self.period_unchanged_pairs,
            self.period_changed_pairs,
            self.producer_changed_samples,
            self.injector_changed_samples,
        ) < 0:
            raise ValueError("historical prior counts must be non-negative")
        if self.producer_typical_delta <= 0 or self.injector_typical_delta <= 0:
            raise ValueError("historical typical deltas must be positive")
        if self.producer_trust_region <= 0 or self.injector_trust_region <= 0:
            raise ValueError("historical trust regions must be positive")

    @property
    def sparsity(self) -> float | None:
        return self.unchanged_pairs / self.same_mode_pairs if self.same_mode_pairs else None

    def profile(self, profile: SearchProfile | str) -> SearchProfileConfig:
        return SEARCH_PROFILES[resolve_search_profile(profile)]

    def summary(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "source_period": {
                "start": self.source_period_start.isoformat(),
                "end": self.source_period_end.isoformat(),
            },
            "monthly_steps": self.monthly_steps,
            "well_count": self.well_count,
            "same_mode_pairs": self.same_mode_pairs,
            "unchanged_pairs": self.unchanged_pairs,
            "changed_pairs": self.changed_pairs,
            "same_mode_pair_scope": "complete parsed control history",
            "sparsity": self.sparsity,
            "period_changed_pairs": self.period_changed_pairs,
            "producer_changed_samples": self.producer_changed_samples,
            "injector_changed_samples": self.injector_changed_samples,
            "producer_typical_delta": self.producer_typical_delta,
            "injector_typical_delta": self.injector_typical_delta,
            "producer_trust_region": self.producer_trust_region,
            "injector_trust_region": self.injector_trust_region,
            "producer_delta_quantiles": {
                "p50": self.producer_delta_p50,
                "p90": self.producer_delta_p90,
                "p95": self.producer_delta_p95,
            },
            "injector_delta_quantiles": {
                "p50": self.injector_delta_p50,
                "p90": self.injector_delta_p90,
                "p95": self.injector_delta_p95,
            },
            "policy": "proposal prior only; not a hard or validation constraint",
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            **self.summary(),
            "source_path": self.source_path,
            "source_description": self.source_description,
            "period_same_mode_pairs": self.period_same_mode_pairs,
            "period_unchanged_pairs": self.period_unchanged_pairs,
            "producer_delta_counts": {str(key): value for key, value in sorted(self.producer_delta_counts.items())},
            "injector_delta_counts": {str(key): value for key, value in sorted(self.injector_delta_counts.items())},
            "changed_wells_by_month": self.changed_wells_by_month,
            "kind": self.kind,
        }


DEFAULT_HISTORICAL_SEARCH_PRIORS = HistoricalSearchPriors(
    version="model-z-control-history.v1",
    source_path="external/organizer/model_z/original/extracted/Model_Z/Model_Z_sch.inc",
    source_description=(
        "Observed supported Model Z WCONPROD/WCONINJE/WELOPEN controls parsed by "
        "ModelZScheduleParser; no reservoir-physics claim."
    ),
    source_period_start=date(2007, 1, 1),
    source_period_end=date(2025, 8, 1),
    monthly_steps=224,
    well_count=103,
    same_mode_pairs=31_197,
    unchanged_pairs=30_788,
    changed_pairs=409,
    period_same_mode_pairs=21_562,
    period_unchanged_pairs=21_324,
    period_changed_pairs=238,
    producer_changed_samples=116,
    injector_changed_samples=122,
    producer_delta_counts={5.0: 76, 10.0: 39, 15.0: 1},
    injector_delta_counts={5.0: 77, 10.0: 11, 15.0: 13, 20.0: 13, 25.0: 5, 35.0: 1, 95.0: 2},
    producer_typical_delta=5.0,
    injector_typical_delta=5.0,
    producer_trust_region=10.0,
    injector_trust_region=20.0,
    changed_wells_by_month=105,
)
