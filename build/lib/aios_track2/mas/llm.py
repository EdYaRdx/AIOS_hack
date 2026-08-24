from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Protocol

from .coordinator import OfflineFieldCoordinator
from .schemas import AgentRole, CoordinationDecision, CoordinationRequest, ToolTrace


class CoordinatorAction(StrEnum):
    REQUEST_DIAGNOSTICS = "request_diagnostics"
    REQUEST_OPTIMIZATION = "request_optimization"
    COMPARE_ALTERNATIVES = "compare_alternatives"
    REQUEST_VERIFICATION = "request_verification"


@dataclass(frozen=True, slots=True)
class ReasoningContext:
    request_id: str
    objective: str
    candidate_id: str
    available_actions: tuple[CoordinatorAction, ...] = tuple(CoordinatorAction)


@dataclass(frozen=True, slots=True)
class CoordinatorDirective:
    request_id: str
    actions: tuple[CoordinatorAction, ...]
    rationale_tags: tuple[str, ...] = ()


class StructuredReasoner(Protocol):
    """External LLM adapter contract; it cannot carry numerical controls."""

    def plan(self, context: ReasoningContext) -> CoordinatorDirective:
        ...


class ToolDrivenLlmCoordinator:
    """Optional reasoning wrapper; numerical work remains deterministic."""

    def __init__(self, offline: OfflineFieldCoordinator, reasoner: StructuredReasoner) -> None:
        self.offline = offline
        self.reasoner = reasoner

    def coordinate(self, request: CoordinationRequest) -> CoordinationDecision:
        directive = self.reasoner.plan(
            ReasoningContext(
                request.request_id,
                request.objective,
                request.initial_candidate.candidate_id,
            )
        )
        if directive.request_id != request.request_id:
            raise ValueError("reasoner directive request_id mismatch")
        required = {
            CoordinatorAction.REQUEST_OPTIMIZATION,
            CoordinatorAction.REQUEST_VERIFICATION,
        }
        if not required.issubset(directive.actions):
            raise ValueError("reasoner directive must retain numerical optimization and verification")
        decision = self.offline.coordinate(request)
        trace = ToolTrace(
            AgentRole.FIELD_COORDINATOR,
            "structured_reasoning_plan",
            "accepted",
            {
                "actions": [action.value for action in directive.actions],
                "rationale_tags": list(directive.rationale_tags),
                "contains_numerical_controls": False,
            },
        )
        return replace(decision, traces=(trace, *decision.traces), mode="structured_llm_tools")
