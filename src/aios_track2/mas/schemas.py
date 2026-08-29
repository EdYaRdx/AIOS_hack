from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Mapping

from aios_track2.domain import Candidate, FieldState
from aios_track2.optimization import CandidateEvaluation, EvaluationStatus

from .intents import to_jsonable


class AgentRole(StrEnum):
    FIELD_COORDINATOR = "field_coordinator"
    PRODUCTION_PLANNING = "production_planning"
    INJECTION_PPD_PLANNING = "injection_ppd_planning"
    CONSTRAINT_SAFETY = "constraint_safety"
    ECONOMICS_VERIFICATION = "economics_verification"


@dataclass(frozen=True, slots=True)
class CoordinationRequest:
    request_id: str
    initial_candidate: Candidate
    field_state: FieldState
    objective: str = "maximize_official_chdd_subject_to_constraints"


@dataclass(frozen=True, slots=True)
class CandidateSummary:
    candidate_id: str
    status: str
    feasible: bool
    search_feasible: bool
    validation_ready: bool
    trajectory_validated: bool
    predicted_chdd_m: float | None
    risk_adjusted_score: float | None
    trajectory_provider: str | None
    economic_value_status: str
    repairs: int
    violations: int
    error: str | None
    failure_type: str | None

    @classmethod
    def from_evaluation(cls, evaluation: CandidateEvaluation) -> "CandidateSummary":
        return cls(
            candidate_id=evaluation.candidate.candidate_id,
            status=evaluation.status.value,
            feasible=evaluation.constraint_report.feasible,
            search_feasible=evaluation.search_feasible,
            validation_ready=evaluation.validation_ready,
            trajectory_validated=evaluation.trajectory_validated,
            predicted_chdd_m=evaluation.predicted_chdd_m,
            risk_adjusted_score=(
                evaluation.risk_adjusted_score
                if evaluation.status is EvaluationStatus.SCORED
                else None
            ),
            trajectory_provider=evaluation.trajectory.provider if evaluation.trajectory else None,
            economic_value_status=evaluation.economic_value_status,
            repairs=len(evaluation.constraint_report.repairs),
            violations=len(evaluation.constraint_report.violations),
            error=evaluation.error,
            failure_type=evaluation.failure_type,
        )

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True, slots=True)
class ToolTrace:
    role: AgentRole
    tool: str
    outcome: str
    details: Mapping[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True, slots=True)
class CoordinationDecision:
    request_id: str
    accepted: bool
    selected: CandidateSummary
    alternatives_considered: int
    explanation: str
    selected_candidate: Candidate
    traces: tuple[ToolTrace, ...]
    mode: str = "offline_deterministic"
    baseline_evaluation: CandidateEvaluation | None = None
    history: tuple[CandidateEvaluation, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)

    @property
    def selected_evaluation(self) -> CandidateEvaluation:
        for evaluation in self.history:
            if evaluation.candidate.candidate_id == self.selected_candidate.candidate_id:
                return evaluation
        raise ValueError("coordination decision has no evaluation for selected candidate")
