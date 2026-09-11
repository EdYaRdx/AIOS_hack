"""Fail-closed access to the authoritative final-submission manifest."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from aios_track2.constraints import FINAL_TRACK2_CONSTRAINT_PROFILE, audit_final_schedule
from aios_track2.data import ModelZScheduleParser
from aios_track2.paths import discover_repo_root


SUBMISSION_MANIFEST_RELATIVE = Path("experiments/final_submission/submission_manifest.json")


class FinalSubmissionUnavailable(RuntimeError):
    code = "FINAL_SUBMISSION_NOT_READY"


def load_final_submission_manifest(repo_root: str | Path | None = None) -> dict[str, Any]:
    root = Path(repo_root or discover_repo_root()).resolve()
    path = root / SUBMISSION_MANIFEST_RELATIVE
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FinalSubmissionUnavailable("final submission manifest is unavailable") from exc
    if payload.get("schema_version") != "aios.track2.final-submission-manifest.v1":
        raise FinalSubmissionUnavailable("final submission manifest schema is unsupported")
    profile = FINAL_TRACK2_CONSTRAINT_PROFILE
    if payload.get("constraint_profile_id") != profile.profile_id or payload.get("constraint_profile_sha256") != profile.sha256:
        raise FinalSubmissionUnavailable("final submission constraint profile identity does not match runtime")
    return payload


def final_submission_schedule(repo_root: str | Path | None = None) -> tuple[Path, dict[str, Any]]:
    root = Path(repo_root or discover_repo_root()).resolve()
    payload = load_final_submission_manifest(root)
    if payload.get("submission_status") != "SUBMISSION_APPROVED":
        raise FinalSubmissionUnavailable("no candidate is approved under the final organizer constraint profile")
    binding = payload.get("binding") or {}
    schedule = (root / str(payload.get("schedule_path", ""))).resolve()
    try:
        schedule.relative_to(root)
    except ValueError as exc:
        raise FinalSubmissionUnavailable("final schedule path escapes the repository") from exc
    expected_hash = str(payload.get("schedule_sha256", "")).lower()
    actual_hash = hashlib.sha256(schedule.read_bytes()).hexdigest() if schedule.is_file() else ""
    required = payload.get("constraint_status") or {}
    names = ("total_injection", "total_liquid", "reservoir_pressure", "producer_bhp", "injector_bhp", "repair_calendar", "AIOS_period_only")
    identity_ok = (
        actual_hash == expected_hash
        and binding.get("schedule_sha256") == expected_hash
        and binding.get("candidate_id") == payload.get("candidate_id")
        and binding.get("CHDD_m_rub") == payload.get("CHDD_m_rub")
        and bool(binding.get("CHDD_schedule_binding_pass"))
        and payload.get("management_start") == FINAL_TRACK2_CONSTRAINT_PROFILE.management_start.isoformat()
        and payload.get("management_end_exclusive") == FINAL_TRACK2_CONSTRAINT_PROFILE.management_end_exclusive.isoformat()
        and payload.get("CHDD_period_start") == FINAL_TRACK2_CONSTRAINT_PROFILE.management_start.isoformat()
        and payload.get("CHDD_period_end_exclusive") == FINAL_TRACK2_CONSTRAINT_PROFILE.management_end_exclusive.isoformat()
        and payload.get("CHDD_historical_rows_included") == 0
    )
    schedule_audit = audit_final_schedule(ModelZScheduleParser().parse(schedule).schedule)
    if not identity_ok or not schedule_audit["AIOS_period_only"] or not schedule_audit["repair_calendar_pass"] or any(required.get(name) != "satisfied" for name in names):
        raise FinalSubmissionUnavailable("final submission manifest failed identity or constraint validation")
    return schedule, payload


__all__ = ["FinalSubmissionUnavailable", "SUBMISSION_MANIFEST_RELATIVE", "final_submission_schedule", "load_final_submission_manifest"]
