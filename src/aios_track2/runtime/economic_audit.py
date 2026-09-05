"""Report and submission-claim helpers for explicit CHDD evidence."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping


PARITY_REGISTER = Path("experiments/chdd_parity/golden_references.json")


def load_parity_references(repo_root: str | Path | None = None) -> dict[str, Any]:
    root = Path(repo_root or Path.cwd()).resolve()
    path = root / PARITY_REGISTER
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def build_economics_payload(
    baseline: Any,
    optimized: Any,
    *,
    scenario_id: str,
    repo_root: str | Path | None = None,
) -> dict[str, Any]:
    baseline_chdd = _chdd_payload(baseline)
    optimized_chdd = _chdd_payload(optimized)
    references = load_parity_references(repo_root)
    physical = references.get("physical_references", {})
    canonical_physical = physical.get("canonical_local_strict_opm_baseline") if isinstance(physical, dict) else None
    return {
        "schema_version": "aios.track2.economics.v1",
        "predicted": {
            "baseline": baseline_chdd,
            "optimized": optimized_chdd,
            "authority": "OfficialChddAdapter/Official CHDD applied to provider trajectory",
        },
        "physical": {
            "status": "reference_only",
            "baseline": canonical_physical if scenario_id == "baseline-real-initial-state-v1" else None,
            "candidate": None,
            "reason": "No candidate physical replay was run by the optimization runtime.",
        },
        "reference": references.get("organizer_references", {}),
        "decomposition": {
            "baseline": dict(getattr(baseline.chdd, "decomposition", {}) or {}) if baseline and baseline.chdd else None,
            "optimized": dict(getattr(optimized.chdd, "decomposition", {}) or {}) if optimized and optimized.chdd else None,
            "delta": _delta_decomposition(baseline, optimized),
        },
        "parity": {
            "status": "not_verified",
            "register": PARITY_REGISTER.as_posix(),
            "note": "Organizer and local strict-OPM references use different bases unless explicitly labeled.",
        },
    }


def build_submission_claim(report: Mapping[str, Any]) -> dict[str, Any]:
    """Build a conservative claim and fail closed for unsupported physical claims."""
    economics = report.get("economics") if isinstance(report.get("economics"), Mapping) else {}
    replay = report.get("replay") if isinstance(report.get("replay"), Mapping) else {}
    physical = economics.get("physical") if isinstance(economics.get("physical"), Mapping) else {}
    replay_status = replay.get("semantic_status")
    replay_verified = replay_status in {"STRICT_OPM_REPLAY_VERIFIED", "ORGANIZER_VALIDATION_READY"}
    return {
        "schema_version": "aios.track2.submission-claim.v1",
        "run_id": report.get("run_id"),
        "claimed_chdd_m": report.get("optimized_chdd_m"),
        "claim_basis": (economics.get("predicted") or {}).get("authority", "unknown"),
        "simulator": (economics.get("predicted") or {}).get("optimized", {}).get("basis", {}).get("trajectory"),
        "calculator": report.get("economic_authority"),
        "scenario_config_hash": report.get("scenario_config_hash"),
        "schedule_hash": report.get("schedule_hash"),
        "replay_semantic_status": replay_status,
        "physical_claim_allowed": bool(replay_verified and physical.get("candidate") is not None),
        "submission_claim_status": "BLOCKED" if not replay_verified else "REVIEW_REQUIRED",
        "reason": "Predicted CHDD is not a physical submission claim without verified replay and parity evidence.",
    }


def audit_report(path: str | Path) -> dict[str, Any]:
    report_path = Path(path).resolve()
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    required = ("economic_authority", "economics", "replay", "schedule_hash", "scenario_config_hash")
    missing = [key for key in required if key not in payload]
    claim = build_submission_claim(payload)
    return {
        "schema_version": "aios.track2.chdd-audit.v1",
        "report": report_path.name,
        "valid": not missing and bool(claim.get("claimed_chdd_m") is not None),
        "missing_fields": missing,
        "claim": claim,
        "basis": payload.get("economics", {}).get("predicted", {}) if isinstance(payload.get("economics"), Mapping) else {},
        "decomposition": payload.get("economics", {}).get("decomposition", {}) if isinstance(payload.get("economics"), Mapping) else {},
        "replay": payload.get("replay", {}),
    }


def _chdd_payload(evaluation: Any) -> dict[str, Any]:
    if evaluation is None or evaluation.chdd is None:
        return {"value_m": None, "basis": {}}
    return {
        "value_m": evaluation.chdd.total_chdd_m,
        "status": evaluation.economic_value_status,
        "basis": dict(evaluation.chdd.basis),
    }


def _delta_decomposition(baseline: Any, optimized: Any) -> dict[str, Any] | None:
    if baseline is None or optimized is None or baseline.chdd is None or optimized.chdd is None:
        return None
    left = baseline.chdd.decomposition.get("components", {})
    right = optimized.chdd.decomposition.get("components", {})
    return {
        "components": {
            key: float(right[key]) - float(left[key])
            for key in sorted(set(left) & set(right))
        },
        "chdd_m": optimized.chdd.total_chdd_m - baseline.chdd.total_chdd_m,
    }
