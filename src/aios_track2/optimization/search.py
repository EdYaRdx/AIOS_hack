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
    PRODUCER_REGIONAL_SCALE = "producer_regional_scale"
    INJECTOR_REGIONAL_SCALE = "injector_regional_scale"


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
    region_id: str | None = None
    rate_direction: str | None = None
    provenance: str = "evidence_based_sparse_hierarchical_optimizer"

    def to_metadata(self) -> dict[str, Any]:
        return {
            "event_type": self.event_type.value,
            "well_id": self.well_id,
            "effective_date": self.effective_date.isoformat(),
            "window_months": self.window_months,
            "target_rate": self.target_rate,
            "target_mode": self.target_mode.value if self.target_mode else None,
            "region_id": self.region_id,
            "rate_direction": self.rate_direction,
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
    producer_regional_factors: tuple[float, ...] = ()
    injector_regional_factors: tuple[float, ...] = ()
    producer_allowed_events: tuple[SearchEventType, ...] | None = None
    injector_allowed_events: tuple[SearchEventType, ...] | None = None
    provenance: str = "research_current_system+research_model_z"
    search_profile: str = "normal"
    producer_delta_candidates: tuple[float, ...] = ()
    injector_delta_candidates: tuple[float, ...] = ()
    producer_trust_region: float = 10.0
    injector_trust_region: float = 20.0
    historical_priors_version: str = "model-z-control-history.v1"
    historical_priors_source: str = "external/organizer/model_z/original/extracted/Model_Z/Model_Z_sch.inc"
    intent_types: tuple[str, ...] = ()
    exploration_intents: int = 0
    diversity_strategy: str = "legacy"
    multiwell_enabled: bool = False
    single_candidate_share: float = 0.4
    pair_candidate_share: float = 0.35
    triplet_candidate_share: float = 0.15
    exploration_candidate_share: float = 0.1
    coverage_floor: bool = True
    intent_validation_status: str = "not_applicable"
    intent_repairs: tuple[str, ...] = ()
    intent_validation_issues: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.window_months is not None and self.window_months < 1:
            raise ValueError("window_months must be positive when configured")
        for name, factors in (
            ("producer_regional_factors", self.producer_regional_factors),
            ("injector_regional_factors", self.injector_regional_factors),
        ):
            if any(factor <= 0 for factor in factors):
                raise ValueError(f"{name} must contain positive factors")
        for name, deltas in (
            ("producer_delta_candidates", self.producer_delta_candidates),
            ("injector_delta_candidates", self.injector_delta_candidates),
        ):
            if any(delta <= 0 for delta in deltas):
                raise ValueError(f"{name} must contain positive deltas")
        if self.producer_trust_region <= 0 or self.injector_trust_region <= 0:
            raise ValueError("role trust regions must be positive")
        if self.exploration_intents < 0:
            raise ValueError("exploration_intents must be non-negative")
        shares = (
            self.single_candidate_share,
            self.pair_candidate_share,
            self.triplet_candidate_share,
            self.exploration_candidate_share,
        )
        if any(value < 0 or value > 1 for value in shares):
            raise ValueError("candidate shares must be in [0, 1]")
        if self.diversity_strategy not in {"legacy", "balanced_multiwell"}:
            raise ValueError("unsupported diversity_strategy")
        if self.multiwell_enabled and abs(sum(shares) - 1.0) > 1e-6:
            raise ValueError("multiwell candidate shares must sum to 1")

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_regions": list(self.target_regions),
            "candidate_wells": list(self.candidate_wells),
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "window_months": self.window_months,
            "allowed_events": [event.value for event in self.allowed_events],
            "producer_prior": {
                "mode": self.producer_prior.mode.value,
                "typical_min": self.producer_prior.typical_min,
                "typical_max": self.producer_prior.typical_max,
                "supported_min": self.producer_prior.supported_min,
                "supported_max": self.producer_prior.supported_max,
                "aggressive_min": self.producer_prior.aggressive_min,
                "aggressive_max": self.producer_prior.aggressive_max,
                "source": self.producer_prior.source,
                "kind": self.producer_prior.kind.value,
            },
            "injector_prior": {
                "mode": self.injector_prior.mode.value,
                "typical_min": self.injector_prior.typical_min,
                "typical_max": self.injector_prior.typical_max,
                "supported_min": self.injector_prior.supported_min,
                "supported_max": self.injector_prior.supported_max,
                "aggressive_min": self.injector_prior.aggressive_min,
                "aggressive_max": self.injector_prior.aggressive_max,
                "source": self.injector_prior.source,
                "kind": self.injector_prior.kind.value,
            },
            "trust_region": {"max_delta": self.trust_region.max_delta, "source": self.trust_region.source},
            "budget": {
                "max_discrete_candidates": self.budget.max_discrete_candidates,
                "max_regions": self.budget.max_regions,
                "max_selected_wells": self.budget.max_selected_wells,
                "continuous_population": self.budget.continuous_population,
                "continuous_iterations": self.budget.continuous_iterations,
                "total_evaluation_budget": self.budget.total_evaluation_budget,
                "seed": self.budget.seed,
            },
            "priority": dict(sorted(self.priority.items())),
            "producer_regional_factors": list(self.producer_regional_factors),
            "injector_regional_factors": list(self.injector_regional_factors),
            "producer_allowed_events": [event.value for event in self.producer_allowed_events or ()],
            "injector_allowed_events": [event.value for event in self.injector_allowed_events or ()],
            "producer_event_scope_configured": self.producer_allowed_events is not None,
            "injector_event_scope_configured": self.injector_allowed_events is not None,
            "search_profile": self.search_profile,
            "producer_delta_candidates": list(self.producer_delta_candidates),
            "injector_delta_candidates": list(self.injector_delta_candidates),
            "producer_trust_region": self.producer_trust_region,
            "injector_trust_region": self.injector_trust_region,
            "historical_priors_version": self.historical_priors_version,
            "historical_priors_source": self.historical_priors_source,
            "intent_types": list(self.intent_types),
            "exploration_intents": self.exploration_intents,
            "diversity_strategy": self.diversity_strategy,
            "multiwell_enabled": self.multiwell_enabled,
            "candidate_stage_shares": {
                "single": self.single_candidate_share,
                "pair": self.pair_candidate_share,
                "triplet": self.triplet_candidate_share,
                "exploration": self.exploration_candidate_share,
            },
            "coverage_floor": self.coverage_floor,
            "intent_validation": {
                "status": self.intent_validation_status,
                "repairs": list(self.intent_repairs),
                "issues": list(self.intent_validation_issues),
            },
            "provenance": self.provenance,
        }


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
    generated_candidates_by_family: Mapping[str, int] = field(default_factory=dict)
    search_profile: str = "normal"
    historical_priors_version: str = "model-z-control-history.v1"
    historical_priors_source: str = "external/organizer/model_z/original/extracted/Model_Z/Model_Z_sch.inc"
    control_rejected: int = 0
    trajectory_rejected: int = 0
    chdd_evaluated: int = 0
    phase_timings: Mapping[str, float] = field(default_factory=dict)
    candidates_per_second: float = 0.0
    unique_candidates_after_dedup: int = 0
    candidates_admitted_to_evaluation: int = 0
    raw_generated_candidates_by_family: Mapping[str, int] = field(default_factory=dict)
    candidate_wells_considered: tuple[str, ...] = ()
    candidate_stage_counts: Mapping[str, int] = field(default_factory=dict)
    coverage_floor_requested: tuple[str, ...] = ()
    coverage_floor_admitted: tuple[str, ...] = ()
    floor_generated: int = 0
    floor_admitted: int = 0
    mas_generated: int = 0
    mas_unique_additions: int = 0
    admission_strategy: str = "legacy"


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
    evaluation_window = repr(
        (
            getattr(evaluator, "evaluation_start", None),
            getattr(evaluator, "evaluation_end", None),
        )
    )
    runtime_config = getattr(getattr(evaluator, "chdd", None), "runtime_config", None)
    economics = repr(runtime_config.to_dict() if runtime_config is not None else "unknown")
    return "|".join(
        (
            str(provider),
            str(provenance),
            str(chdd_version),
            constraints,
            risk,
            evaluation_window,
            economics,
            schedule_fingerprint(candidate.schedule),
        )
    )
