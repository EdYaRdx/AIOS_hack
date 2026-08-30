"""Hierarchical constrained candidate search and risk-aware evaluation."""

from .differential_evolution import DifferentialEvolution, DifferentialEvolutionResult
from .evaluator import CandidateEvaluator
from .hierarchical import BeamSearchConfig, BeamSearchOptimizer, HierarchicalCandidateGenerator
from .models import CandidateEvaluation, EvaluationStatus, RiskConfig, RiskDiagnostics
from .priors import (
    DEFAULT_HISTORICAL_SEARCH_PRIORS,
    SEARCH_PROFILES,
    HistoricalSearchPriors,
    SearchProfile,
    SearchProfileConfig,
    resolve_search_profile,
)
from .search import (
    ControlSearchPrior,
    EvidencePolicyKind,
    SearchBudget,
    SearchDiagnostics,
    SearchEventType,
    SearchPlan,
    SparseSearchEvent,
    TrustRegion,
    evaluator_context_fingerprint,
    schedule_fingerprint,
    DEFAULT_INJECTOR_PRIOR,
    DEFAULT_PRODUCER_PRIOR,
    DEFAULT_RATE_TRUST_REGION,
)

__all__ = [
    "DifferentialEvolution",
    "DifferentialEvolutionResult",
    "CandidateEvaluator",
    "BeamSearchConfig",
    "BeamSearchOptimizer",
    "HierarchicalCandidateGenerator",
    "CandidateEvaluation",
    "EvaluationStatus",
    "RiskConfig",
    "RiskDiagnostics",
    "HistoricalSearchPriors",
    "SearchProfile",
    "SearchProfileConfig",
    "SEARCH_PROFILES",
    "DEFAULT_HISTORICAL_SEARCH_PRIORS",
    "resolve_search_profile",
    "ControlSearchPrior",
    "EvidencePolicyKind",
    "SearchBudget",
    "SearchDiagnostics",
    "SearchEventType",
    "SearchPlan",
    "SparseSearchEvent",
    "TrustRegion",
    "evaluator_context_fingerprint",
    "schedule_fingerprint",
    "DEFAULT_INJECTOR_PRIOR",
    "DEFAULT_PRODUCER_PRIOR",
    "DEFAULT_RATE_TRUST_REGION",
]
