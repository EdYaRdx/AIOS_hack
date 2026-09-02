from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from math import inf
from typing import Mapping

from aios_track2.constraints import ConstraintReport
from aios_track2.domain import Candidate, Trajectory
from aios_track2.economics import ChddResult


class EvaluationStatus(StrEnum):
    SCORED = "scored"
    REJECTED = "rejected"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class RiskConfig:
    uncertainty_penalty: float = 0.0
    ood_penalty: float = 0.0
    trust_region_penalty: float = 0.0

    def __post_init__(self) -> None:
        if min(self.uncertainty_penalty, self.ood_penalty, self.trust_region_penalty) < 0:
            raise ValueError("risk penalties must be non-negative")


@dataclass(frozen=True, slots=True)
class RiskDiagnostics:
    ensemble_disagreement: float = 0.0
    ood_score: float = 0.0
    ood_threshold: float | None = None
    trust_region_distance: float = 0.0

    @property
    def is_ood(self) -> bool:
        return self.ood_threshold is not None and self.ood_score > self.ood_threshold


@dataclass(frozen=True, slots=True)
class CandidateEvaluation:
    candidate: Candidate
    status: EvaluationStatus
    constraint_report: ConstraintReport
    trajectory: Trajectory | None = None
    chdd: ChddResult | None = None
    risk: RiskDiagnostics = RiskDiagnostics()
    risk_adjusted_score: float = -inf
    economic_value_status: str = "unavailable"
    error: str | None = None
    failure_type: str | None = None
    trajectory_validated: bool = False
    timings: Mapping[str, float] = field(default_factory=dict)

    @property
    def predicted_chdd_m(self) -> float | None:
        return self.chdd.total_chdd_m if self.chdd is not None else None

    @property
    def search_feasible(self) -> bool:
        return self.constraint_report.feasible

    @property
    def validation_ready(self) -> bool:
        return (
            self.status is EvaluationStatus.SCORED
            and self.trajectory_validated
            and self.constraint_report.validation_ready
        )
