"""Thin structured MAS that orchestrates deterministic numerical tools."""

from .coordinator import OfflineFieldCoordinator
from .schemas import AgentRole, CandidateSummary, CoordinationDecision, CoordinationRequest, ToolTrace
from .intents import (
    ConstraintReview,
    CoordinatorDecision,
    EconomicsReview,
    InjectionSearchIntent,
    ProductionSearchIntent,
    SearchIntentKind,
    SearchTimeWindow,
    stable_json,
    to_jsonable,
)
from .policy import build_evidence_fixed_intents
from .production import (
    AcquisitionVote,
    CommitteeCandidateSetMismatch,
    DEFAULT_PHYSICAL_ACQUISITION_POLICY,
    PhysicalAcquisitionPolicy,
    build_physical_acquisition_diagnostic,
    physical_positive_recall,
    rank_same_candidate_committee,
)
from .tools import NumericalPlanningTools
from .llm import (
    CoordinatorAction,
    CoordinatorDirective,
    LlmCallLimitExceeded,
    LlmConfigurationError,
    LlmError,
    LlmOutputInvalid,
    LlmProvider,
    LlmProviderUnavailable,
    LlmRequest,
    LlmResponse,
    LlmToolCall,
    LlmToolDenied,
    LlmToolLimitExceeded,
    LlmUsage,
    PolzaLlmProvider,
    ReasoningContext,
    StructuredReasoner,
    ToolDrivenLlmCoordinator,
)
from .live import (
    CoordinatorPayload,
    LiveMasResult,
    LiveMasRunner,
    OfflineTypedMasRunner,
    PlannerConflict,
    SearchIntentPayload,
    TOOL_DEFINITIONS,
)
from .structured import (
    STRUCTURED_FAILURE_CATEGORIES,
    StructuredOutputFailure,
    StructuredOutputResult,
    parse_structured_output,
    parse_with_repair,
    sanitize_raw_output,
)

__all__ = [
    "OfflineFieldCoordinator",
    "AgentRole",
    "CandidateSummary",
    "CoordinationDecision",
    "CoordinationRequest",
    "ToolTrace",
    "NumericalPlanningTools",
    "CoordinatorAction",
    "CoordinatorDirective",
    "ReasoningContext",
    "StructuredReasoner",
    "ToolDrivenLlmCoordinator",
    "LlmCallLimitExceeded",
    "LlmConfigurationError",
    "LlmError",
    "LlmOutputInvalid",
    "LlmProvider",
    "LlmProviderUnavailable",
    "LlmRequest",
    "LlmResponse",
    "LlmToolCall",
    "LlmToolDenied",
    "LlmToolLimitExceeded",
    "LlmUsage",
    "PolzaLlmProvider",
    "LiveMasResult",
    "LiveMasRunner",
    "OfflineTypedMasRunner",
    "PlannerConflict",
    "CoordinatorPayload",
    "SearchIntentPayload",
    "TOOL_DEFINITIONS",
    "STRUCTURED_FAILURE_CATEGORIES",
    "StructuredOutputFailure",
    "StructuredOutputResult",
    "parse_structured_output",
    "parse_with_repair",
    "sanitize_raw_output",
    "ConstraintReview",
    "CoordinatorDecision",
    "EconomicsReview",
    "InjectionSearchIntent",
    "ProductionSearchIntent",
    "SearchIntentKind",
    "build_evidence_fixed_intents",
    "AcquisitionVote",
    "CommitteeCandidateSetMismatch",
    "DEFAULT_PHYSICAL_ACQUISITION_POLICY",
    "PhysicalAcquisitionPolicy",
    "build_physical_acquisition_diagnostic",
    "physical_positive_recall",
    "rank_same_candidate_committee",
    "SearchTimeWindow",
    "stable_json",
    "to_jsonable",
    "AiosAgentTools",
    "ScenarioBrief",
    "FieldSummary",
    "RegionSummary",
    "WellSummary",
    "SearchPriorsSummary",
    "ConstraintSummary",
    "ProviderStatusSummary",
]


def __getattr__(name: str):
    if name == "AiosAgentTools":
        from .facade import AiosAgentTools

        return AiosAgentTools
    if name in {
        "ScenarioBrief",
        "FieldSummary",
        "RegionSummary",
        "WellSummary",
        "SearchPriorsSummary",
        "ConstraintSummary",
        "ProviderStatusSummary",
    }:
        from .analytics import (
            ConstraintSummary,
            FieldSummary,
            ProviderStatusSummary,
            RegionSummary,
            ScenarioBrief,
            SearchPriorsSummary,
            WellSummary,
        )

        return {
            "ScenarioBrief": ScenarioBrief,
            "FieldSummary": FieldSummary,
            "RegionSummary": RegionSummary,
            "WellSummary": WellSummary,
            "SearchPriorsSummary": SearchPriorsSummary,
            "ConstraintSummary": ConstraintSummary,
            "ProviderStatusSummary": ProviderStatusSummary,
        }[name]
    raise AttributeError(name)
