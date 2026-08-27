from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
import json
from typing import Any, Mapping

from aios_track2.domain import Candidate, ControlSchedule, WellMode


class EvidencePolicyKind(StrEnum):
    HARD_CONSTRAINT = "hard_constraint"
    VALIDATION_CONSTRAINT = "validation_constraint"
    SEARCH_PRIOR = "search_prior"
    TRUST_REGION = "trust_region"


class SearchEventType(StrEnum):
    START = "start"
    STOP = "stop"
    PRODUCER_TO_INJECTOR = "producer_to_injector"
    RATE_PLATEAU_CHANGE = "rate_plateau_change"
    REGIONAL_SCALE = "regional_scale"


@dataclass(frozen=True, slots=True)
class ControlSearchPrior:
    mode: WellMode
    typical_min: float
    typical_max: float
    supported_min: float
    supported_max: float
    aggressive_min: float
    aggressive_max: float
    source: str
    kind: EvidencePolicyKind = EvidencePolicyKind.SEARCH_PRIOR

    def __post_init__(self) -> None:
        values = (
            self.typical_min,
            self.typical_max,
            self.supported_min,
            self.supported_max,
            self.aggressive_min,
            self.aggressive_max,
        )
        if min(values) < 0:
            raise ValueError("search prior ranges must be non-negative")
        if not self.typical_min <= self.typical_max:
            raise ValueError("typical prior range is invalid")
        if not self.supported_min <= self.supported_max:
            raise ValueError("supported prior range is invalid")
        if not self.aggressive_min <= self.aggressive_max:
            raise ValueError("aggressive prior range is invalid")
        if self.kind is not EvidencePolicyKind.SEARCH_PRIOR:
            raise ValueError("ControlSearchPrior must remain a search prior, not a constraint")


@dataclass(frozen=True, slots=True)
class TrustRegion:
    max_delta: float
    source: str
    kind: EvidencePolicyKind = EvidencePolicyKind.TRUST_REGION

    def __post_init__(self) -> None:
        if self.max_delta <= 0:
            raise ValueError("trust-region max_delta must be positive")
        if self.kind is not EvidencePolicyKind.TRUST_REGION:
            raise ValueError("TrustRegion must not be modeled as a hard constraint")


@dataclass(frozen=True, slots=True)
class SparseSearchEvent:
    event_type: SearchEventType
    well_id: str | None
    effective_date: date
    window_months: int | None
    target_rate: float | None = None
    target_mode: WellMode | None = None
    provenance: str = "evidence_based_sparse_hierarchical_optimizer"

    def to_metadata(self) -> dict[str, Any]:
        return {
            "event_type": self.event_type.value,
            "well_id": self.well_id,
            "effective_date": self.effective_date.isoformat(),
            "window_months": self.window_months,
            "target_rate": self.target_rate,
            "target_mode": self.target_mode.value if self.target_mode else None,
            "provenance": self.provenance,
        }


@dataclass(frozen=True, slots=True)
class SearchBudget:
    max_discrete_candidates: int = 64
    max_regions: int = 8
    max_selected_wells: int = 8
    continuous_population: int = 0
    continuous_iterations: int = 0
    total_evaluation_budget: int = 256
    seed: int = 42

    def __post_init__(self) -> None:
        if min(
            self.max_discrete_candidates,
            self.max_regions,
            self.max_selected_wells,
            self.total_evaluation_budget,
        ) < 1:
            raise ValueError("search budget sizes must be positive")
        if self.continuous_population < 0 or self.continuous_iterations < 0:
            raise ValueError("continuous search budget must be non-negative")
        if self.continuous_population not in (0, 1, 2, 3) and self.continuous_iterations == 0:
            raise ValueError("continuous_iterations is required when continuous_population >= 4")
        if 0 < self.continuous_population < 4:
            raise ValueError("continuous_population must be 0 or at least 4")


DEFAULT_PRODUCER_PRIOR = ControlSearchPrior(
    WellMode.PRODUCER,
    typical_min=5.0,
    typical_max=70.0,
    supported_min=5.0,
    supported_max=110.0,
    aggressive_min=0.0,
    aggressive_max=500.0,
    source="outputs/analysis/research_model_z_analysis.json: producer nonzero p95=70 max=110",
)

DEFAULT_INJECTOR_PRIOR = ControlSearchPrior(
    WellMode.INJECTOR,
    typical_min=10.0,
    typical_max=175.0,
    supported_min=10.0,
    supported_max=365.0,
    aggressive_min=0.0,
    aggressive_max=500.0,
    source="outputs/analysis/research_model_z_analysis.json: injector nonzero p95=175 max=365",
)

DEFAULT_RATE_TRUST_REGION = TrustRegion(
    max_delta=10.0,
    source="outputs/analysis/research_model_z_analysis.json: 98.69% same-mode monthly controls unchanged",
)


@dataclass(frozen=True, slots=True)
class SearchPlan:
    target_regions: tuple[str, ...] = ()
    candidate_wells: tuple[str, ...] = ()
    start_date: date | None = None
    window_months: int | None = None
    allowed_events: tuple[SearchEventType, ...] = (
        SearchEventType.STOP,
        SearchEventType.RATE_PLATEAU_CHANGE,
    )
    producer_prior: ControlSearchPrior = DEFAULT_PRODUCER_PRIOR
    injector_prior: ControlSearchPrior = DEFAULT_INJECTOR_PRIOR
    trust_region: TrustRegion = DEFAULT_RATE_TRUST_REGION
    budget: SearchBudget = SearchBudget()
    priority: Mapping[str, float] = field(default_factory=dict)
    provenance: str = "research_current_system+research_model_z"

    def __post_init__(self) -> None:
        if self.window_months is not None and self.window_months < 1:
            raise ValueError("window_months must be positive when configured")


@dataclass(frozen=True, slots=True)
class SearchDiagnostics:
    generated_candidates: int = 0
    deduplicated_candidates: int = 0
    rejected_by_constraints: int = 0
    sent_to_provider: int = 0
    scored: int = 0
    cache_hits: int = 0
    evaluation_budget_used: int = 0
    best_score_by_iteration: tuple[float, ...] = ()
    event_counts: Mapping[str, int] = field(default_factory=dict)
    regional_changes: int = 0
    selected_well_refinements: int = 0
    continuous_refinements: int = 0
    budget_exhausted: bool = False


def schedule_fingerprint(schedule: ControlSchedule) -> str:
    payload = [
        [
            step.date.isoformat(),
            control.well_id,
            control.mode.value,
            round(float(control.target_rate), 10),
            control.control_mode,
        ]
        for step in schedule.steps
        for control in step.controls
    ]
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def evaluator_context_fingerprint(candidate: Candidate, evaluator: Any) -> str:
    provider = getattr(evaluator.trajectory_provider, "name", type(evaluator.trajectory_provider).__name__)
    provenance = getattr(evaluator.trajectory_provider, "provenance", None)
    chdd_version = getattr(evaluator.chdd, "official_version", "unknown")
    constraints = repr(getattr(evaluator.constraint_engine, "config", "unknown"))
    risk = repr(getattr(evaluator, "risk_config", "unknown"))
    return "|".join(
        (
            str(provider),
            str(provenance),
            str(chdd_version),
            constraints,
            risk,
            schedule_fingerprint(candidate.schedule),
        )
    )
