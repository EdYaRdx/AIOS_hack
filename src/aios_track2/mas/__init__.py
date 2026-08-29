"""Thin structured MAS that orchestrates deterministic numerical tools."""

from .coordinator import OfflineFieldCoordinator
from .schemas import AgentRole, CandidateSummary, CoordinationDecision, CoordinationRequest, ToolTrace
from .intents import (
    ConstraintReview,
    CoordinatorDecision,
    EconomicsReview,
    InjectionSearchIntent,
    ProductionSearchIntent,
    SearchTimeWindow,
    stable_json,
    to_jsonable,
)
from .tools import NumericalPlanningTools
from .llm import (
    CoordinatorAction,
    CoordinatorDirective,
    ReasoningContext,
    StructuredReasoner,
    ToolDrivenLlmCoordinator,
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
    "ConstraintReview",
    "CoordinatorDecision",
    "EconomicsReview",
    "InjectionSearchIntent",
    "ProductionSearchIntent",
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
