from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Iterable

from aios_track2.domain import Candidate, FieldState, Provenance, Trajectory
from aios_track2.optimization.models import CandidateEvaluation, EvaluationStatus

from .base import TrajectoryProvider


class LabelStatus(StrEnum):
    VERIFIED = "verified"
    MOCK = "mock"
    BLOCKED = "blocked"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class LabelOutcome:
    candidate_id: str
    status: LabelStatus
    trajectory: Trajectory | None = None
    detail: str = ""


def select_high_information_candidates(
    evaluations: Iterable[CandidateEvaluation], *, limit: int = 5
) -> tuple[Candidate, ...]:
    if limit < 1:
        raise ValueError("limit must be positive")
    scored = [item for item in evaluations if item.status is EvaluationStatus.SCORED]
    ranked = sorted(
        scored,
        key=lambda item: (
            -int(item.risk.is_ood),
            -item.risk.ensemble_disagreement,
            -item.risk.ood_score,
            item.candidate.candidate_id,
        ),
    )
    return tuple(item.candidate for item in ranked[:limit])


class ActiveLearningLabeler:
    def __init__(self, provider: TrajectoryProvider, *, mock_mode: bool = False) -> None:
        self.provider = provider
        self.mock_mode = mock_mode

    def label(self, state: FieldState, candidates: Iterable[Candidate]) -> tuple[LabelOutcome, ...]:
        status = self.provider.status()
        candidates = tuple(candidates)
        if not status.available or (not status.authoritative and not self.mock_mode):
            return tuple(
                LabelOutcome(candidate.candidate_id, LabelStatus.BLOCKED, detail=status.detail)
                for candidate in candidates
            )
        outcomes: list[LabelOutcome] = []
        for candidate in candidates:
            try:
                trajectory = self.provider.predict(state, candidate.schedule)
                label_status = (
                    LabelStatus.VERIFIED
                    if status.authoritative and trajectory.provenance is Provenance.VERIFIED_HIGH_FIDELITY
                    else LabelStatus.MOCK
                )
                outcomes.append(
                    LabelOutcome(candidate.candidate_id, label_status, trajectory, status.detail)
                )
            except Exception as exc:
                outcomes.append(
                    LabelOutcome(
                        candidate.candidate_id,
                        LabelStatus.FAILED,
                        detail=f"{type(exc).__name__}: {exc}",
                    )
                )
        return tuple(outcomes)
