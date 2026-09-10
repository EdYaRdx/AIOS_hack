"""Evidence-gated production policy for surrogate acquisition.

The physical campaign does not justify promoting a surrogate or a challenger
to the trajectory path. This module therefore contains only a bounded,
same-candidate ranking helper for acquisition diagnostics. It deliberately
does not average absolute CHDD values across model families and it cannot
select a trajectory provider or a final schedule.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence


class CommitteeCandidateSetMismatch(ValueError):
    """Raised when committee voters do not score the same candidate set."""


@dataclass(frozen=True, slots=True)
class AcquisitionVote:
    candidate_id: str
    voter_count: int
    positive_votes: int
    mean_normalized_rank: float
    sign_agreement: float
    acquisition_score: float

    def to_dict(self) -> dict[str, object]:
        return {
            "candidate_id": self.candidate_id,
            "voter_count": self.voter_count,
            "positive_votes": self.positive_votes,
            "mean_normalized_rank": self.mean_normalized_rank,
            "sign_agreement": self.sign_agreement,
            "acquisition_score": self.acquisition_score,
        }


@dataclass(frozen=True, slots=True)
class PhysicalAcquisitionPolicy:
    """Runtime guardrails derived from the current physical evidence packet."""

    policy_id: str = "physical-corpus-v1"
    corpus_size: int = 15
    voter_basis: str = "within_model_rank_and_delta_sign"
    excluded_sole_selectors: tuple[str, ...] = ("ec95",)
    trajectory_champion_promotion: bool = False
    multiwell_production_ready: bool = False
    mas_physical_value_supported: bool = False
    physically_calibrated_acquisition_ready: bool = False
    production_search_ready: bool = True
    status: str = "ADVISORY_ONLY_HOLD_FOR_MORE_INDEPENDENT_PHYSICAL_EVIDENCE"

    @property
    def trajectory_only_models(self) -> tuple[str, ...]:
        """Models that may score trajectories but are not acquisition voters."""

        return self.excluded_sole_selectors

    def to_dict(self) -> dict[str, object]:
        return {
            "policy_id": self.policy_id,
            "corpus_size": self.corpus_size,
            "voter_basis": self.voter_basis,
            "trajectory_only_models": list(self.trajectory_only_models),
            "acquisition_ranking_excluded_models": list(self.trajectory_only_models),
            "ec95_role": "trajectory_provider_only;not_standalone_physical_evidence",
            "trajectory_champion_promotion": self.trajectory_champion_promotion,
            "multiwell_production_ready": self.multiwell_production_ready,
            "mas_physical_value_supported": self.mas_physical_value_supported,
            "physically_calibrated_acquisition_ready": self.physically_calibrated_acquisition_ready,
            "production_search_ready": self.production_search_ready,
            "status": self.status,
        }


DEFAULT_PHYSICAL_ACQUISITION_POLICY = PhysicalAcquisitionPolicy()


def rank_same_candidate_committee(
    model_deltas: Mapping[str, Mapping[str, float]],
    *,
    excluded_models: tuple[str, ...] = DEFAULT_PHYSICAL_ACQUISITION_POLICY.excluded_sole_selectors,
    allow_partial: bool = False,
) -> tuple[AcquisitionVote, ...]:
    """Rank same candidates using only within-model rank and sign.

    Every model is normalized independently. Absolute CHDD/delta scales are
    discarded before aggregation, so a model family cannot win merely because
    it reports larger numbers. Excluded models may still be logged by callers,
    but they cannot be an acquisition selector. By default every active voter
    must score the identical candidate set; partial committee aggregation is an
    explicit diagnostic mode only.
    """

    excluded = {str(item).casefold() for item in excluded_models}
    active = {
        str(model): {str(candidate): float(value) for candidate, value in values.items()}
        for model, values in model_deltas.items()
        if str(model).casefold() not in excluded
    }
    candidate_ids = sorted({candidate for values in active.values() for candidate in values})
    if not candidate_ids or not active:
        return ()

    candidate_sets = {model: frozenset(values) for model, values in active.items()}
    if len(candidate_sets) > 1 and len(set(candidate_sets.values())) > 1 and not allow_partial:
        summary = ", ".join(
            f"{model}={len(values)}"
            for model, values in sorted(candidate_sets.items())
        )
        raise CommitteeCandidateSetMismatch(
            "committee voters must score the same candidate set; "
            f"received {summary}. Pass allow_partial=True only for an explicit partial diagnostic."
        )

    ranks: dict[str, list[float]] = {candidate: [] for candidate in candidate_ids}
    signs: dict[str, list[float]] = {candidate: [] for candidate in candidate_ids}
    for values in active.values():
        ordered = sorted(values, key=lambda item: (-values[item], item))
        denominator = max(len(ordered) - 1, 1)
        for index, candidate in enumerate(ordered):
            ranks[candidate].append(1.0 - (index / denominator))
            signs[candidate].append(1.0 if values[candidate] > 0 else 0.0)

    votes = []
    for candidate in candidate_ids:
        rank = sum(ranks[candidate]) / len(ranks[candidate])
        positive = sum(signs[candidate])
        sign_agreement = positive / len(signs[candidate])
        # Rank carries the within-model ordering; sign agreement is a bounded
        # tie-breaker and never reintroduces an absolute-value scale.
        score = 0.75 * rank + 0.25 * sign_agreement
        votes.append(
            AcquisitionVote(
                candidate,
                len(ranks[candidate]),
                int(positive),
                rank,
                sign_agreement,
                score,
            )
        )
    return tuple(sorted(votes, key=lambda item: (-item.acquisition_score, -item.positive_votes, item.candidate_id)))


def build_physical_acquisition_diagnostic(
    candidate_ids: Sequence[str],
    model_deltas: Mapping[str, Mapping[str, float]] | None = None,
    *,
    top_k: int = 3,
    allow_partial: bool = False,
) -> dict[str, object]:
    """Return bounded acquisition evidence without changing numerical search."""

    ids = tuple(dict.fromkeys(str(item) for item in candidate_ids))
    base: dict[str, object] = {
        "authority": "advisory_only",
        "trajectory_scoring_authority": "unchanged",
        "final_winner_authority": False,
        "candidate_count": len(ids),
        "policy": DEFAULT_PHYSICAL_ACQUISITION_POLICY.to_dict(),
    }
    if not model_deltas:
        return {
            **base,
            "status": "ADVISORY_UNAVAILABLE",
            "reason": "no_configured_research_voters",
            "ranked_top_k": [],
        }
    try:
        ranking = rank_same_candidate_committee(model_deltas, allow_partial=allow_partial)
    except CommitteeCandidateSetMismatch as exc:
        return {
            **base,
            "status": "ADVISORY_UNAVAILABLE",
            "reason": "committee_candidate_set_mismatch",
            "detail": str(exc),
            "ranked_top_k": [],
        }
    if not ranking:
        return {
            **base,
            "status": "ADVISORY_UNAVAILABLE",
            "reason": "no_active_committee_voters",
            "ranked_top_k": [],
        }
    return {
        **base,
        "status": "ADVISORY_AVAILABLE",
        "ranked_top_k": [item.to_dict() for item in ranking[: max(1, int(top_k))]],
    }


def physical_positive_recall(
    ranked_candidate_ids: tuple[str, ...] | list[str],
    physical_positive_ids: set[str] | frozenset[str],
    *,
    top_k: int,
) -> float:
    """Return recall over labelled physical positives at a bounded K."""

    if not physical_positive_ids:
        return 0.0
    selected = set(ranked_candidate_ids[:top_k])
    return len(selected & set(physical_positive_ids)) / len(physical_positive_ids)
