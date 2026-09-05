"""Frozen candidate-set serialization for same-schedule model comparisons."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from aios_track2.data import ModelZScheduleWriter
from aios_track2.domain import Candidate, ControlSchedule, Provenance, ScheduleStep, WellControl, WellMode


_SCHEMA_VERSION = "aios.track2.candidate-set.v1"


@dataclass(frozen=True, slots=True)
class CandidateSet:
    """A deterministic, model-independent collection of generated schedules."""

    candidate_set_id: str
    scenario_id: str
    scenario_identity: Mapping[str, Any]
    search_preset: str
    seed: int
    generator_config: Mapping[str, Any]
    candidates: tuple[Candidate, ...] = ()
    baseline_schedule_hash: str | None = None
    candidate_records: tuple[Mapping[str, Any], ...] = ()
    schema_version: str = _SCHEMA_VERSION

    def __post_init__(self) -> None:
        if self.schema_version != _SCHEMA_VERSION:
            raise ValueError("unsupported candidate set schema")
        if not self.candidate_set_id.strip() or not self.scenario_id.strip():
            raise ValueError("candidate set identity must not be blank")
        if self.seed < 0:
            raise ValueError("candidate set seed must be non-negative")
        ids = [candidate.candidate_id for candidate in self.candidates]
        if len(ids) != len(set(ids)):
            raise ValueError("candidate set contains duplicate candidate ids")
        record_ids = [str(record.get("candidate_id")) for record in self.candidate_records]
        if record_ids and set(record_ids) != set(ids):
            raise ValueError("candidate set records do not match candidate ids")

    @classmethod
    def from_candidates(
        cls,
        *,
        scenario_id: str,
        scenario_identity: Mapping[str, Any],
        search_preset: str,
        seed: int,
        generator_config: Mapping[str, Any],
        candidates: tuple[Candidate, ...],
        baseline_schedule: ControlSchedule | None = None,
    ) -> "CandidateSet":
        payload = {
            "scenario_id": scenario_id,
            "scenario_identity": dict(scenario_identity),
            "search_preset": search_preset,
            "seed": seed,
            "generator_config": dict(generator_config),
            "candidates": [_candidate_to_dict(candidate) for candidate in candidates],
        }
        digest = hashlib.sha256(_canonical_json(payload)).hexdigest()[:16]
        baseline_hash = _schedule_hash(baseline_schedule) if baseline_schedule is not None else None
        records = tuple(
            _candidate_record(candidate, baseline_schedule=baseline_schedule)
            for candidate in candidates
        )
        return cls(
            f"candidate-set-{digest}",
            scenario_id,
            scenario_identity,
            search_preset,
            seed,
            generator_config,
            candidates,
            baseline_hash,
            records,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "candidate_set_id": self.candidate_set_id,
            "scenario_id": self.scenario_id,
            "scenario_identity": dict(self.scenario_identity),
            "search_preset": self.search_preset,
            "seed": self.seed,
            "generator_config": dict(self.generator_config),
            "candidate_count": len(self.candidates),
            "baseline_schedule_hash": self.baseline_schedule_hash,
            "candidate_records": [dict(record) for record in self.candidate_records],
            "candidates": [_candidate_to_dict(candidate) for candidate in self.candidates],
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "CandidateSet":
        candidates = tuple(_candidate_from_dict(item) for item in payload.get("candidates", []))
        return cls(
            str(payload["candidate_set_id"]),
            str(payload["scenario_id"]),
            dict(payload.get("scenario_identity", {})),
            str(payload["search_preset"]),
            int(payload["seed"]),
            dict(payload.get("generator_config", {})),
            candidates,
            str(payload["baseline_schedule_hash"]) if payload.get("baseline_schedule_hash") else None,
            tuple(dict(record) for record in payload.get("candidate_records", [])),
            str(payload.get("schema_version", _SCHEMA_VERSION)),
        )

    def save(self, path: str | Path) -> Path:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(self.to_dict(), ensure_ascii=True, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        return destination

    @classmethod
    def load(cls, path: str | Path) -> "CandidateSet":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(payload, Mapping):
            raise ValueError("candidate set must contain a JSON object")
        return cls.from_dict(payload)

    def replay(self) -> tuple[Candidate, ...]:
        """Return the frozen candidates in stored order without regeneration."""
        return self.candidates


def _candidate_to_dict(candidate: Candidate) -> dict[str, Any]:
    return {
        "candidate_id": candidate.candidate_id,
        "parent_id": candidate.parent_id,
        "metadata": dict(candidate.metadata),
        "schedule": {
            "name": candidate.schedule.name,
            "provenance": candidate.schedule.provenance.value,
            "steps": [
                {
                    "date": step.date.isoformat(),
                    "controls": [
                        {
                            "well_id": control.well_id,
                            "mode": control.mode.value,
                            "target_rate": control.target_rate,
                            "control_mode": control.control_mode,
                            "metadata": dict(control.metadata),
                        }
                        for control in step.controls
                    ],
                }
                for step in candidate.schedule.steps
            ],
        },
    }


def _candidate_record(
    candidate: Candidate,
    *,
    baseline_schedule: ControlSchedule | None,
) -> dict[str, Any]:
    events = candidate.metadata.get("events", ())
    actions = [dict(event) for event in events if isinstance(event, Mapping)] if isinstance(events, (list, tuple)) else []
    changed_wells = set()
    if baseline_schedule is not None:
        before = {
            (step.date, control.well_id): (control.mode.value, float(control.target_rate))
            for step in baseline_schedule.steps
            for control in step.controls
        }
        after = {
            (step.date, control.well_id): (control.mode.value, float(control.target_rate))
            for step in candidate.schedule.steps
            for control in step.controls
        }
        changed_wells = {
            well_id
            for (step_date, well_id) in set(before) | set(after)
            if before.get((step_date, well_id)) != after.get((step_date, well_id))
        }
    if not changed_wells:
        changed_wells = {
            str(event.get("well_id"))
            for event in actions
            if event.get("well_id") is not None
        }
    return {
        "candidate_id": candidate.candidate_id,
        "parent_id": candidate.parent_id,
        "changed_wells": sorted(changed_wells),
        "actions": actions,
        "logical_schedule_sha256": _schedule_hash(candidate.schedule),
        "schedule_bytes_sha256": hashlib.sha256(
            ModelZScheduleWriter().render(candidate.schedule).encode("utf-8")
        ).hexdigest(),
    }


def _candidate_from_dict(payload: Mapping[str, Any]) -> Candidate:
    schedule_payload = payload["schedule"]
    steps = tuple(
        ScheduleStep(
            date.fromisoformat(str(step["date"])),
            tuple(
                WellControl(
                    str(control["well_id"]),
                    WellMode(str(control["mode"])),
                    float(control.get("target_rate", 0.0)),
                    str(control.get("control_mode", "RATE")),
                    dict(control.get("metadata", {})),
                )
                for control in step["controls"]
            ),
        )
        for step in schedule_payload["steps"]
    )
    return Candidate(
        str(payload["candidate_id"]),
        ControlSchedule(
            steps,
            name=str(schedule_payload.get("name", "candidate")),
            provenance=Provenance(str(schedule_payload.get("provenance", Provenance.PREDICTED.value))),
        ),
        parent_id=str(payload["parent_id"]) if payload.get("parent_id") is not None else None,
        metadata=dict(payload.get("metadata", {})),
    )


def _canonical_json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _schedule_hash(schedule: ControlSchedule | None) -> str | None:
    if schedule is None:
        return None
    payload = [
        [
            step.date.isoformat(),
            control.well_id,
            control.mode.value,
            float(control.target_rate),
            control.control_mode,
        ]
        for step in schedule.steps
        for control in step.controls
    ]
    return hashlib.sha256(_canonical_json(payload)).hexdigest()


__all__ = ["CandidateSet"]
