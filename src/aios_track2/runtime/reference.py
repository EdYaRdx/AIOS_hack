"""Immutable verified-reference candidate for the normal optimization report.

The reference is loaded from the existing current physical incumbent registry.
It is deliberately separate from challenger search state: a predicted run may
be ranked independently, but it cannot replace the verified incumbent.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping

from aios_track2.constraints import FINAL_TRACK2_CONSTRAINT_PROFILE, audit_final_schedule
from aios_track2.data import ModelZScheduleParser
from aios_track2.domain import Candidate
from aios_track2.paths import discover_repo_root

from .physical import load_current_physical_incumbent


REFERENCE_CANDIDATE_SCHEMA = "aios.track2.reference-candidate.v1"


def _freeze(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({str(key): _freeze(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(item) for item in value)
    return value


def _thaw(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {str(key): _thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw(item) for item in value]
    return value


@dataclass(frozen=True, slots=True)
class ReferenceCandidate:
    """A first-class immutable candidate backed by physical evidence."""

    candidate: Candidate
    controls: Mapping[str, Any]
    physical_chdd: float
    physical_delta: float
    physical_uplift: float
    schedule_sha256: str
    fidelity: str
    replay_status: str
    reproduction_count: int
    evidence_source: str
    schedule_relative_path: str
    constraint_compliance: Mapping[str, Any]
    candidate_state: str = "PRE_FINAL_CONSTRAINTS_PHYSICAL_REFERENCE"

    def __post_init__(self) -> None:
        if not self.candidate.candidate_id.strip():
            raise ValueError("reference candidate id must not be blank")
        if self.candidate_state != "PRE_FINAL_CONSTRAINTS_PHYSICAL_REFERENCE":
            raise ValueError("historical physical reference must retain its pre-final-constraints state")
        object.__setattr__(self, "controls", _freeze(self.controls))
        object.__setattr__(self, "constraint_compliance", _freeze(self.constraint_compliance))

    @property
    def candidate_id(self) -> str:
        return self.candidate.candidate_id

    def to_dict(self) -> dict[str, Any]:
        """Return the public score-separated reference contract."""

        return {
            "schema_version": REFERENCE_CANDIDATE_SCHEMA,
            "candidate_id": self.candidate_id,
            "candidate_state": self.candidate_state,
            "promotion_state": self.candidate_state,
            "immutable": True,
            "controls": _thaw(self.controls),
            "predicted_score": None,
            "predicted_chdd_m": None,
            "predicted_evaluation_status": "NOT_EVALUATED",
            "predicted_evaluation_error": None,
            "verified_physical_score": self.physical_chdd,
            "physical_chdd": self.physical_chdd,
            "physical_delta": self.physical_delta,
            "physical_uplift": self.physical_uplift,
            "schedule_sha256": self.schedule_sha256,
            "schedule_relative_path": self.schedule_relative_path,
            "fidelity": self.fidelity,
            "replay_status": self.replay_status,
            "reproduction_count": self.reproduction_count,
            "reproduction_target": 2,
            "evidence_source": self.evidence_source,
            "pool_role": "verified_reference",
            "challenger_budget_consumed": False,
            "selected_well_slot_consumed": False,
            "beam_ranked": False,
            "automatic_promotion": False,
            "constraint_profile_id": FINAL_TRACK2_CONSTRAINT_PROFILE.profile_id,
            "constraint_profile_sha256": FINAL_TRACK2_CONSTRAINT_PROFILE.sha256,
            "constraint_compliance": _thaw(self.constraint_compliance),
            "submission_eligible": False,
            "management_period": {
                "start": FINAL_TRACK2_CONSTRAINT_PROFILE.management_start.isoformat(),
                "end_exclusive": FINAL_TRACK2_CONSTRAINT_PROFILE.management_end_exclusive.isoformat(),
                "months": FINAL_TRACK2_CONSTRAINT_PROFILE.management_months,
            },
        }


def load_reference_candidate(repo_root: str | Path | None = None) -> ReferenceCandidate:
    """Load the current reference from the existing authoritative registry."""

    root = Path(repo_root).resolve() if repo_root is not None else discover_repo_root()
    registry = load_current_physical_incumbent(root)
    schedule_relative_path = str(registry["schedule"]["relative_path"])
    schedule_path = root / schedule_relative_path
    schedule = ModelZScheduleParser().parse(schedule_path).schedule
    compliance = audit_final_schedule(schedule)
    reproduction = registry.get("independent_reproduction", {})
    replay_status = (
        "LOCAL_STRICT_OPM_REPRODUCED_2_OF_2"
        if reproduction.get("reproduction_count", 0) >= 2
        else "LOCAL_STRICT_OPM_REPRODUCTION_INCOMPLETE"
    )
    candidate = Candidate(
        str(registry["candidate_id"]),
        schedule,
        metadata={
            "candidate_state": "PRE_FINAL_CONSTRAINTS_PHYSICAL_REFERENCE",
            "reference_candidate": True,
            "immutable": True,
            "schedule_sha256": registry["schedule"]["sha256"],
            "evidence_source": registry.get("verification_source", "current_physical_incumbent_registry"),
        },
    )
    controls = registry.get("control_semantics", {})
    expected = registry["expected_result"]
    return ReferenceCandidate(
        candidate=candidate,
        controls=controls,
        physical_chdd=float(expected["official_chdd_m"]),
        physical_delta=float(expected["delta_chdd_m"]),
        physical_uplift=float(expected["uplift_percent"]),
        schedule_sha256=str(registry["schedule"]["sha256"]),
        fidelity=str(registry.get("fidelity", "provisional_strict_opm")),
        replay_status=replay_status,
        reproduction_count=int(reproduction.get("reproduction_count", 0)),
        evidence_source=str(registry.get("verification_source", "current_physical_incumbent_registry")),
        schedule_relative_path=schedule_relative_path,
        constraint_compliance={
            **compliance,
            "final_constraint_compliant": False,
            "reason": "mandatory well-6 repair is absent from the immutable historical schedule",
        },
    )


VerifiedIncumbent = ReferenceCandidate


__all__ = [
    "REFERENCE_CANDIDATE_SCHEMA",
    "ReferenceCandidate",
    "VerifiedIncumbent",
    "load_reference_candidate",
]
