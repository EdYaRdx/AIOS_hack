from __future__ import annotations

from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from dataclasses import replace
import hashlib
import json
import logging
from pathlib import Path
import re
from datetime import datetime, timezone
from threading import Lock
from typing import Any, Literal, Mapping
from uuid import uuid4

from aios_track2.demo import run_synthetic_demo
from aios_track2.config import get_polza_settings
from aios_track2.economics import OfficialChddAdapter
from aios_track2.runtime import (
    ArtifactConfig,
    MasConfig,
    ProviderConfig,
    load_optimization_scenario,
    optimize_scenario,
    trajectory_provider_catalog,
    build_readiness_snapshot,
    check_strict_opm_capability,
    PhysicalVerificationError,
    PhysicalVerificationService,
    CURRENT_PHYSICAL_INCUMBENT_ID,
    GOLDEN_INCUMBENT_ID,
    check_artifacts,
    load_current_physical_incumbent,
    load_reference_candidate,
    FinalSubmissionUnavailable,
    final_submission_schedule,
    load_final_submission_manifest,
)
from aios_track2.runtime.explanation import build_scenario_inspector
from aios_track2.paths import discover_repo_root
from aios_track2.runtime.search_presets import (
    SEARCH_PRESETS,
    SearchPreset,
    infer_search_preset,
    resolve_search_preset,
)
from aios_track2.mas.llm import (
    LlmConfigurationError,
    LlmError,
    LlmOutputInvalid,
    LlmProviderUnavailable,
)
from aios_track2.simulator import ProviderUnavailableError, UnavailableModelZTruthEngine


logger = logging.getLogger(__name__)

_H14_GOLDEN_MANIFEST = Path("experiments/phase17/golden_physical_incumbent.json")
_H14_REPRODUCTION = Path("experiments/phase17/product_reproduction.json")


class ScenarioCatalogError(ValueError):
    """Raised when a browser/API scenario is outside the approved catalog."""


class RunIdConflictError(ValueError):
    """Raised when a caller tries to reuse an immutable run identifier."""


def _load_h14_evidence(repo_root: str | Path) -> dict[str, Any]:
    """Expose immutable H14 evidence without exposing local filesystem paths."""
    root = Path(repo_root).resolve()
    try:
        golden = json.loads((root / _H14_GOLDEN_MANIFEST).read_text(encoding="utf-8"))
        reproduction = json.loads((root / _H14_REPRODUCTION).read_text(encoding="utf-8"))
        expected = golden["expected_result"]
        controls = golden["control_semantics"]
        window = controls["window"]
        intended = controls["intended_controls"]
        parsed = controls["parsed_controls"]
        decomposition = reproduction["economic_decomposition"]
        return {
            "status": "AVAILABLE",
            "incumbent_id": golden["incumbent_id"],
            "candidate_id": golden["candidate_id"],
            "predicted_surrogate": {
                "label": "PREDICTED_SURROGATE",
                "status": "NOT_APPLICABLE_TO_H14_PHYSICAL_EVIDENCE",
            },
            "provisional_strict_opm": {
                "label": golden["claim_boundary"]["physical_verification_level"],
                "baseline_chdd_m": expected["baseline_chdd_m"],
                "candidate_chdd_m": expected["official_chdd_m"],
                "delta_chdd_m": expected["delta_chdd_m"],
                "uplift_percent": expected["uplift_percent"],
                "reproduction_count": int(reproduction.get("status") == "SUCCEEDED")
                + int(reproduction.get("second_status") == "SUCCEEDED"),
                "reproduction_absolute_diff": reproduction.get("second_absolute_diff"),
            },
            "organizer_reference": {
                "label": "ORGANIZER_REFERENCE",
                "status": "NOT_CONFIRMED",
                "organizer_native_confirmed": golden["claim_boundary"]["organizer_native_verified"],
            },
            "control_summary": {
                "well_id": intended["well_id"],
                "role": intended["role"],
                "control_mode": intended["control_mode"],
                "baseline_rates_observed": intended["baseline_rates_observed"],
                "candidate_rate": intended["candidate_rate"],
                "action": intended["action"],
                "changed_control_count": controls["changed_control_count"],
                "changed_wells": controls["changed_wells"],
                "window": window,
                "same_date_overwritten_events": parsed["same_date_overwritten_events"],
            },
            "economic_effect": {
                "authority": decomposition["authority"],
                "currency_unit": decomposition["currency_unit"],
                "status": decomposition["status"],
                "delta": decomposition["delta"],
            },
            "sources": [_H14_GOLDEN_MANIFEST.as_posix(), _H14_REPRODUCTION.as_posix()],
        }
    except (KeyError, TypeError, OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {
            "status": "UNAVAILABLE",
            "reason": "H14 evidence manifests are unavailable or invalid",
            "organizer_reference": {"label": "ORGANIZER_REFERENCE", "status": "NOT_CONFIRMED"},
        }


def _load_current_physical_evidence(repo_root: str | Path) -> dict[str, Any]:
    """Expose the current approved physical incumbent without host paths."""

    try:
        manifest = load_current_physical_incumbent(repo_root)
        expected = manifest["expected_result"]
        controls = manifest["control_semantics"]
        intended = controls["intended_controls"]
        reproduction = manifest.get("independent_reproduction", {})
        return {
            "status": "AVAILABLE",
            "incumbent_id": manifest["incumbent_id"],
            "candidate_id": manifest["candidate_id"],
            "label": "PRE_FINAL_CONSTRAINTS_PHYSICAL_REFERENCE",
            "display_name": "well 6 injector RATE195",
            "historical_incumbent_id": GOLDEN_INCUMBENT_ID,
            "predicted_surrogate": {
                "label": "PREDICTED_SURROGATE",
                "status": "NOT_APPLICABLE_TO_PHYSICAL_EVIDENCE",
            },
            "provisional_strict_opm": {
                "label": "PROVISIONAL_STRICT_OPM",
                "baseline_chdd_m": expected["baseline_chdd_m"],
                "candidate_chdd_m": expected["official_chdd_m"],
                "delta_chdd_m": expected["delta_chdd_m"],
                "uplift_percent": expected["uplift_percent"],
                "reproduction_count": reproduction.get("reproduction_count", 0),
                "reproduction_absolute_diff": reproduction.get("absolute_diff_m"),
            },
            "organizer_reference": {
                "label": "ORGANIZER_REFERENCE",
                "status": "NOT_CONFIRMED",
                "organizer_native_confirmed": False,
            },
            "control_summary": {
                "well_id": intended["well_id"],
                "role": intended["role"],
                "control_mode": intended["control_mode"],
                "candidate_rate": intended["candidate_rate"],
                "action": "rate",
                "changed_control_count": controls["changed_control_count"],
                "changed_wells": controls["changed_wells"],
                "window": controls["window"],
                "typed_events": controls["typed_events"],
            },
            "schedule": {
                "relative_path": manifest["schedule"]["relative_path"],
                "sha256": manifest["schedule"]["sha256"],
            },
            "fidelity": manifest.get("fidelity", "provisional_strict_opm"),
            "economic_effect": {
                "authority": "OfficialChddAdapter/Official CHDD",
                "currency_unit": "M RUB",
                "status": "descriptive_official_decomposition_not_causal",
                "delta": {"chdd_m": expected["delta_chdd_m"]},
            },
            "sources": list(manifest.get("sources", ())),
        }
    except (KeyError, TypeError, OSError, UnicodeDecodeError, ValueError, PhysicalVerificationError) as exc:
        return {
            "status": "UNAVAILABLE",
            "incumbent_id": CURRENT_PHYSICAL_INCUMBENT_ID,
            "reason": str(exc),
            "organizer_reference": {"label": "ORGANIZER_REFERENCE", "status": "NOT_CONFIRMED"},
        }


def _physical_reference_schedule(repo_root: str | Path) -> tuple[Path, dict[str, Any]]:
    """Return the immutable historical reference after registry validation."""

    root = Path(repo_root).resolve()
    registry = load_current_physical_incumbent(root)
    candidate_id = registry.get("candidate_id")
    expected_result = registry.get("expected_result")
    schedule_metadata = registry.get("schedule")
    if (
        registry.get("incumbent_id") != CURRENT_PHYSICAL_INCUMBENT_ID
        or candidate_id != CURRENT_PHYSICAL_INCUMBENT_ID
        or not isinstance(expected_result, dict)
        or not isinstance(schedule_metadata, dict)
        or expected_result.get("official_chdd_m") is None
        or not schedule_metadata.get("sha256")
    ):
        raise PhysicalVerificationError(
            "PHYSICAL_REFERENCE_METADATA_INVALID",
            "historical physical reference metadata is invalid",
            status_code=503,
        )

    schedule_path = root / str(schedule_metadata["relative_path"])
    if not schedule_path.is_file():
        raise PhysicalVerificationError(
            "PHYSICAL_REFERENCE_SCHEDULE_UNAVAILABLE",
            "historical physical reference schedule is unavailable",
            status_code=503,
        )
    actual_hash = hashlib.sha256(schedule_path.read_bytes()).hexdigest()
    expected_hash = str(schedule_metadata["sha256"]).lower()
    if actual_hash != expected_hash:
        raise PhysicalVerificationError(
            "PHYSICAL_REFERENCE_SCHEDULE_HASH_MISMATCH",
            "historical physical reference schedule does not match its registry",
            status_code=503,
        )
    return schedule_path, registry


def _reference_metadata_payload(repo_root: str | Path) -> dict[str, Any]:
    """Expose the same registry-backed reference contract used by run reports."""

    try:
        return load_reference_candidate(repo_root).to_dict()
    except Exception:
        return {
            "schema_version": "aios.track2.reference-candidate.v1",
            "candidate_id": None,
            "candidate_state": "UNAVAILABLE",
            "promotion_state": "UNAVAILABLE",
            "immutable": True,
            "predicted_score": None,
            "verified_physical_score": None,
            "pool_role": "verified_reference",
            "challenger_budget_consumed": False,
            "selected_well_slot_consumed": False,
            "beam_ranked": False,
            "automatic_promotion": False,
        }


def _public_provider_item(item: dict[str, Any], repo_root: str | Path) -> dict[str, Any]:
    """Keep local artifact locations out of the browser-facing provider catalog."""
    root = Path(repo_root).resolve()
    result = dict(item)
    artifact_path = result.get("artifact_path")
    if artifact_path:
        public_path = _public_repo_relative_path(artifact_path, root)
        if public_path is not None:
            result["artifact_path"] = public_path
        else:
            result["artifact_path"] = None
    artifact_paths = result.get("artifact_paths")
    if isinstance(artifact_paths, list):
        public_paths = []
        for value in artifact_paths:
            public_paths.append(_public_repo_relative_path(value, root) or "<external-artifact>")
        result["artifact_paths"] = public_paths
    return result


def _public_repo_relative_path(value: object, root: Path) -> str | None:
    try:
        path = Path(str(value)).expanduser()
        if not path.is_absolute():
            path = root / path
        return path.resolve().relative_to(root).as_posix()
    except (OSError, RuntimeError, TypeError, ValueError):
        return None


_PRIVATE_RUN_PATH_KEYS = {
    "path",
    "paths",
    "artifact_path",
    "artifact_paths",
    "install_path",
    "schedule_path",
    "report_path",
    "manifest_path",
}


def _redact_run_paths(value: object) -> object:
    """Remove local filesystem details from browser/API run reports."""
    if isinstance(value, dict):
        return {
            str(key): _redact_run_paths(item)
            for key, item in value.items()
            if str(key) not in _PRIVATE_RUN_PATH_KEYS
        }
    if isinstance(value, list):
        return [_redact_run_paths(item) for item in value]
    return value


def _public_run_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Project an internal report onto the stable, path-free API contract."""
    result = _redact_run_paths(json.loads(json.dumps(dict(payload), ensure_ascii=False)))
    if not isinstance(result, dict):
        return {}
    run_id = str(result.get("run_id", ""))
    if run_id:
        result["schedule_path"] = f"/api/runs/{run_id}/schedule"
        result["report_path"] = f"/api/runs/{run_id}"
        result["manifest_path"] = None
        result["artifact"] = {
            "schedule_url": f"/api/runs/{run_id}/schedule",
            "report_url": f"/api/runs/{run_id}",
            "manifest_name": "run_manifest.json",
        }
    return result


def build_status_payload() -> dict[str, Any]:
    snapshot = build_readiness_snapshot()
    simulator = UnavailableModelZTruthEngine().status()
    chdd = OfficialChddAdapter()
    polza = get_polza_settings()
    root = discover_repo_root()
    surrogate = next(
        _public_provider_item(item, root)
        for item in trajectory_provider_catalog(root)
        if item["type"] == "team_surrogate"
    )
    h14_evidence = _load_h14_evidence(root)
    current_physical_evidence = _load_current_physical_evidence(root)
    try:
        final_submission = load_final_submission_manifest(root)
    except FinalSubmissionUnavailable as exc:
        final_submission = {"submission_ready": False, "submission_status": "UNAVAILABLE", "error": str(exc)}
    strict_opm = check_strict_opm_capability(root).to_dict()
    try:
        artifact_delivery = check_artifacts(root)
    except ValueError as exc:
        artifact_delivery = {
            "schema_version": "aios.track2.artifact-status.v1",
            "manifest": "experiments/phase17/artifact_manifest.json",
            "checks": [],
            "required_ready": False,
            "all_ready": False,
            "status": "invalid",
            "detail": str(exc),
        }
    return {
        "project": "AIOS Hackathon Track 2",
        "implementation_status": "COMPLETE_WITH_EXTERNAL_BLOCKERS",
        "readiness": snapshot.to_dict(),
        "official_chdd": {"available": True, "version": chdd.official_version},
        "model_z_high_fidelity": {
            "available": simulator.available,
            "authoritative": simulator.authoritative,
            "blocker_id": simulator.blocker_id,
            "detail": simulator.detail,
        },
        "demo": "SYNTHETIC/MOCK only",
        "kt2_demo": "provisional surrogate available when the local artifact is installed; not Model Z verified",
        "live_llm": {
            "provider": "polza",
            "configured": polza.api_key_configured,
            "model": polza.model,
            "provider_route": polza.provider,
            "routing_mode": polza.routing_mode,
            "allow_fallbacks": polza.allow_fallbacks,
        },
        "team_surrogate": surrogate,
        "artifact_delivery": artifact_delivery,
        "h14_evidence": h14_evidence,
        "physical_incumbent": current_physical_evidence,
        "verified_physical_incumbent": _reference_metadata_payload(root),
        "final_submission": final_submission,
        "physical_verification": {
            "stored_h14_status": h14_evidence.get("status", "UNAVAILABLE"),
            "stored_h14_evidence_available": h14_evidence.get("status") == "AVAILABLE",
            "current_incumbent_id": CURRENT_PHYSICAL_INCUMBENT_ID,
            "stored_current_status": current_physical_evidence.get("status", "UNAVAILABLE"),
            "stored_current_evidence_available": current_physical_evidence.get("status") == "AVAILABLE",
            "current_replay_executable": bool(strict_opm.get("executable")),
            "current_replay_reasons": list(strict_opm.get("reasons", [])),
        },
        "flags": dict(snapshot.flags),
    }


def _html() -> bytes:
    polza = get_polza_settings()
    from aios_track2.api.ui import render_ui

    return render_ui(model=polza.model, provider=polza.provider)

    # Legacy markup is kept below as a reference while the product UI is
    # served by ``api.ui``. Runtime/API behavior remains shared by both paths.
    return """<!doctype html>
<html lang='en'>
<head>
<meta charset='utf-8'>
<meta name='viewport' content='width=device-width, initial-scale=1'>
<title>AIOS Track 2 Experiments</title>
<style>
:root{font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#17232b;background:#eef2f3;line-height:1.45;--ink:#17232b;--muted:#617078;--line:#d5dee1;--panel:#fff;--navy:#162a35;--teal:#0c756c;--teal-dark:#075b54;--teal-soft:#e3f2ef;--amber:#a96800;--amber-soft:#fff4dc;--red:#a73525;--red-soft:#ffebe7;--blue-soft:#e8f0f7}
*{box-sizing:border-box}body{margin:0}main{max-width:1440px;margin:0 auto;padding:28px 32px 64px}.app-header{display:flex;justify-content:space-between;gap:24px;align-items:flex-start;padding-bottom:22px;border-bottom:1px solid var(--line)}.eyebrow,.section-kicker{margin:0 0 5px;color:var(--teal-dark);font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase}.app-header h1{margin:0;font-size:30px;line-height:1.12;letter-spacing:0}.app-header .subtitle{max-width:760px;margin:10px 0 0;color:var(--muted);font-size:15px}.app-state{min-width:190px;text-align:right;color:var(--muted);font-size:13px}.app-state strong{display:block;color:var(--ink);font-size:14px}.notice,.reference{margin-top:16px;padding:13px 16px;border-left:4px solid var(--red);background:var(--red-soft);font-size:13px}.reference{border-color:var(--teal);background:var(--teal-soft)}.section-nav{display:flex;flex-wrap:wrap;gap:18px;margin:20px 0 3px}.section-nav a{color:var(--teal-dark);font-size:13px;font-weight:750;text-decoration:none}.section-nav a:hover{text-decoration:underline}.workspace-section{margin-top:28px}.section-heading{display:flex;justify-content:space-between;gap:20px;align-items:end;margin-bottom:14px}.section-heading h2{margin:0;font-size:21px;letter-spacing:0}.section-heading p{margin:0;color:var(--muted);font-size:13px}.gate-grid{display:grid;grid-template-columns:repeat(5,minmax(150px,1fr));gap:10px}.gate,.panel,.metric{background:var(--panel);border:1px solid var(--line);border-radius:5px}.gate{padding:14px;min-height:130px}.gate h3{margin:0 0 9px;font-size:14px}.gate-status{display:inline-block;margin-bottom:9px;font-size:11px;font-weight:800;letter-spacing:.05em;text-transform:uppercase}.gate-status.ready{color:#126c50}.gate-status.provisional{color:var(--amber)}.gate-status.blocked{color:var(--red)}.gate-status.unknown{color:var(--muted)}.gate p{margin:0;color:var(--muted);font-size:12px}.opm-panel{margin-top:12px;padding:14px 16px;background:var(--navy);color:#edf5f5;border-radius:5px}.opm-panel h3{margin:0 0 11px;font-size:15px}.opm-grid{display:grid;grid-template-columns:repeat(5,minmax(120px,1fr));gap:10px}.opm-item{border-left:1px solid #3f5964;padding-left:10px}.opm-item span{display:block;color:#a9bcc1;font-size:11px}.opm-item strong{display:block;margin-top:3px;font-size:12px}.fieldset{border:1px solid var(--line);border-radius:5px;padding:18px;background:var(--panel)}legend{padding:0 7px;color:var(--teal-dark);font-size:14px;font-weight:800}.controls{display:grid;grid-template-columns:repeat(4,minmax(160px,1fr));gap:15px;align-items:end}label{display:grid;gap:6px;color:var(--ink);font-size:12px;font-weight:750}input,select,button{width:100%;min-height:40px;padding:8px 10px;border:1px solid #b9c8cd;border-radius:5px;background:#fff;color:var(--ink);font:inherit;font-size:13px}input:focus,select:focus,button:focus{outline:3px solid #a9ddd6;outline-offset:1px}input[readonly]{background:#f1f4f5;color:#4c5b61}button{background:var(--teal);border-color:var(--teal);color:#fff;font-weight:800;cursor:pointer}button:hover{background:var(--teal-dark)}button:disabled{cursor:wait;opacity:.6}.run-action{display:flex;align-items:end}.run-action button{min-height:42px}.status{min-height:22px;margin-top:12px;font-size:13px;color:var(--muted)}.status.error{color:var(--red);font-weight:700}.intent{margin-top:13px;padding:14px 16px;background:var(--blue-soft);border-left:4px solid #416e91}.intent h3{margin:0 0 6px;font-size:14px}.intent p{margin:0;color:#405762;font-size:13px}.facts{display:grid;grid-template-columns:repeat(6,minmax(120px,1fr));gap:10px;margin-bottom:12px}.fact{padding:11px 12px;background:#f8fafb;border:1px solid var(--line);border-radius:4px}.fact span{display:block;color:var(--muted);font-size:11px}.fact strong{display:block;margin-top:3px;font-size:13px;overflow-wrap:anywhere}.panel{padding:18px}.panel h3{margin:0 0 12px;font-size:16px}details{border:1px solid var(--line);border-radius:4px;background:var(--panel)}details+details{margin-top:10px}summary{padding:12px 14px;color:var(--teal-dark);cursor:pointer;font-size:13px;font-weight:800}pre{margin:0;max-height:390px;overflow:auto;padding:14px;background:#14232a;color:#e8f3f2;font:12px/1.5 ui-monospace,SFMono-Regular,Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere}.metrics{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:10px}.metric{padding:15px}.metric .metric-label{display:block;color:var(--muted);font-size:12px}.metric strong{display:block;margin-top:6px;color:var(--ink);font-size:23px;line-height:1.1}.metric small{display:block;margin-top:8px;color:var(--muted);font-size:11px}.result-head{display:flex;justify-content:space-between;align-items:end;gap:18px;margin-bottom:14px}.result-head h2{margin:0}.download{display:inline-block;padding:9px 12px;border-radius:4px;background:var(--teal);color:#fff;font-size:13px;font-weight:800;text-decoration:none}.download:hover{background:var(--teal-dark)}.badges{display:flex;flex-wrap:wrap;gap:8px;margin-top:13px}.badge{padding:5px 8px;border-radius:12px;background:#e7edef;color:#485961;font-size:11px;font-weight:750}.badge.ok{background:#d9f1e6;color:#126247}.badge.no{background:#ffe0d9;color:#8d2e20}.provenance{margin:12px 0;padding:11px 13px;background:#f1f5f6;color:#485b63;font-size:13px}.muted{color:var(--muted);font-size:13px}.evidence-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:14px}.evidence-box{padding:14px;background:#f8fafb;border:1px solid var(--line);border-radius:4px}.evidence-box h3{margin:0 0 9px;font-size:14px}.evidence-box p{margin:5px 0;color:#485b63;font-size:13px}.evidence-box strong{color:var(--ink)}.table-scroll{width:100%;overflow-x:auto;border:1px solid var(--line);border-radius:4px}table{width:100%;min-width:760px;border-collapse:collapse;background:var(--panel);font-size:12px}caption{text-align:left;padding:0 0 10px;color:var(--muted);font-size:12px}th,td{padding:9px 8px;border-bottom:1px solid #e4eaec;text-align:left;vertical-align:top;white-space:nowrap}th{background:#edf3f4;color:#344950;font-weight:800}tbody tr:last-child td{border-bottom:0}td.wrap{white-space:normal;min-width:180px}.split{display:grid;grid-template-columns:1fr 1fr;gap:14px}.summary-list{display:grid;grid-template-columns:repeat(4,minmax(150px,1fr));gap:10px;margin-top:13px}.summary-list div{padding:11px 12px;background:#f8fafb;border:1px solid var(--line);border-radius:4px}.summary-list span{display:block;color:var(--muted);font-size:11px}.summary-list strong{display:block;margin-top:3px;font-size:13px}.technical-note{margin:10px 0 0;color:var(--muted);font-size:12px}.empty{padding:13px;color:var(--muted);font-size:13px;background:#f8fafb;border:1px dashed var(--line)}.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}@media(max-width:1050px){main{padding:24px 22px}.gate-grid{grid-template-columns:repeat(3,minmax(150px,1fr))}.controls{grid-template-columns:repeat(3,minmax(160px,1fr))}.facts{grid-template-columns:repeat(3,minmax(120px,1fr))}.metrics{grid-template-columns:repeat(3,minmax(140px,1fr))}}@media(max-width:720px){main{padding:20px 15px}.app-header,.section-heading,.result-head{display:block}.app-state{text-align:left;margin-top:14px}.gate-grid,.controls,.facts,.metrics,.evidence-grid,.split,.summary-list{grid-template-columns:1fr 1fr}.run-action{display:block}.run-action button{margin-top:2px}}@media(max-width:480px){.gate-grid,.controls,.facts,.metrics,.evidence-grid,.split,.summary-list{grid-template-columns:1fr}.app-header h1{font-size:25px}.section-nav{gap:12px}}
</style>
<style>
.hero-summary{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1.85fr);gap:14px;margin-top:22px}.hero-copy,.claim{padding:18px;background:var(--panel);border:1px solid var(--line);border-radius:5px}.hero-copy h2{margin:0;font-size:22px}.hero-copy p{margin:8px 0 0;color:var(--muted);font-size:13px}.hero-copy .hero-note{margin-top:14px;padding:10px 12px;border-left:3px solid var(--amber);background:var(--amber-soft);color:#6b4b13}.claim-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}.claim{min-height:150px}.claim-label{display:block;color:var(--muted);font-size:11px;font-weight:800;letter-spacing:.06em;text-transform:uppercase}.claim h3{margin:8px 0 6px;font-size:15px}.claim-value{display:block;color:var(--ink);font-size:17px;font-weight:850}.claim p{margin:8px 0 0;color:var(--muted);font-size:12px}.claim.predicted{border-top:3px solid var(--amber)}.claim.physical{border-top:3px solid var(--teal)}.claim.organizer{border-top:3px solid var(--red)}.workflow{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-top:12px}.workflow-step{display:flex;gap:10px;align-items:flex-start;padding:12px;background:#f8fafb;border:1px solid var(--line);border-radius:4px}.workflow-step b{display:grid;place-items:center;flex:0 0 25px;width:25px;height:25px;border-radius:50%;background:var(--navy);color:#fff;font-size:12px}.workflow-step strong{display:block;font-size:13px}.workflow-step span{display:block;margin-top:3px;color:var(--muted);font-size:11px}.provider-availability{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px;margin-top:12px;padding:15px 16px;background:#f8fafb;border:1px solid var(--line);border-radius:5px}.provider-availability h3{margin:0 0 6px;font-size:14px}.provider-availability p{margin:4px 0;color:var(--muted);font-size:12px}.provider-availability code{font:11px ui-monospace,SFMono-Regular,Consolas,monospace;overflow-wrap:anywhere}.handoff{display:grid;grid-template-columns:1.1fr 1fr;gap:14px}.handoff .panel{min-height:150px}.handoff ul{margin:8px 0 0;padding-left:18px;color:var(--muted);font-size:13px}.handoff li+li{margin-top:5px}.handoff strong{color:var(--ink)}.result-tier{display:inline-block;margin:0 0 10px;padding:5px 8px;border-radius:12px;background:var(--amber-soft);color:#78500c;font-size:11px;font-weight:850;letter-spacing:.05em}.claim-boundary{margin-top:14px;padding:14px 16px;background:var(--blue-soft);border-left:4px solid #416e91;color:#405762;font-size:13px}.claim-boundary strong{color:var(--ink)}@media(max-width:1050px){.hero-summary,.handoff{grid-template-columns:1fr}.workflow{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:720px){.claim-grid,.workflow,.provider-availability{grid-template-columns:1fr}.hero-copy,.claim{padding:15px}}
</style>
</head>
<body>
<main>
<header class='app-header'>
<div><p class='eyebrow'>AIOS / TRACK 2</p><h1>Reservoir optimization workspace</h1><p class='subtitle'>Сценарий, поиск управляющих воздействий и доказательная проверка результата в одном рабочем контуре.</p></div>
<div class='app-state' id='app-state' role='status' aria-live='polite'><strong>System status</strong>Loading...</div>
</header>
<section class='hero-summary' aria-label='Evaluator snapshot'>
<div class='hero-copy'><p class='eyebrow'>Evaluator snapshot</p><h2>Search, evidence and handoff in one workspace</h2><p>Run the approved smoke or canonical benchmark, inspect the predicted surrogate result, and keep physical Strict OPM evidence separate from the claim made to the organizer.</p><p class='hero-note'><strong>Reading rule:</strong> predicted CHDD is screening evidence; stored H14 is provisional physical evidence; organizer-native parity is a separate gate.</p></div>
<div class='claim-grid'>
<article class='claim predicted'><span class='claim-label'>Predicted result</span><h3>PREDICTED_SURROGATE</h3><span id='claim-surrogate-value' class='claim-value'>Loading runtime status</span><p id='claim-surrogate'>Official CHDD applied to a provider trajectory. It does not confirm strict OPM.</p></article>
<article class='claim physical'><span class='claim-label'>Stored evidence</span><h3>PROVISIONAL_STRICT_OPM</h3><span id='claim-physical-value' class='claim-value'>11773.95 -&gt; 11918.29 M RUB</span><p id='claim-physical'>H14-001 - 2 reproductions - absolute diff 0.0</p></article>
<article class='claim organizer'><span class='claim-label'>Submission boundary</span><h3>ORGANIZER_REFERENCE</h3><span id='claim-organizer-value' class='claim-value'>NOT_CONFIRMED</span><p id='claim-organizer'>Organizer-native Model Z parity and submission NPV remain unconfirmed.</p></article>
</div>
</section>
<section id='workflow' class='workspace-section'>
<div class='section-heading'><div><p class='section-kicker'>Start here</p><h2>Evaluator path</h2></div><p>Use the shortest path that matches the question you need to answer.</p></div>
<div class='workflow'><div class='workflow-step'><b>1</b><div><strong>Choose scenario</strong><span>Smoke for wiring; canonical for the 224-month benchmark.</span></div></div><div class='workflow-step'><b>2</b><div><strong>Choose provider</strong><span>Development, provisional team surrogate, or fail-closed unavailable.</span></div></div><div class='workflow-step'><b>3</b><div><strong>Choose search</strong><span>Budget counts evaluations; width controls discrete candidate scope.</span></div></div><div class='workflow-step'><b>4</b><div><strong>Run and inspect</strong><span>Read CHDD, provenance, diagnostics, trace and schedule together.</span></div></div></div>
</section>
<div class='notice'><strong>PREDICTED_SURROGATE.</strong> Team surrogate and development providers produce predicted CHDD. They do not confirm strict OPM, organizer parity or submission NPV.</div>
<div class='reference'><strong>ORGANIZER_REFERENCE.</strong> Canonical physical reference: strict OPM + Official CHDD = 11773.948156824054. <span id='physical-reference-banner'>This is a separately reported provisional physical baseline; a predicted candidate is not a physical replay.</span></div>
<div class='reference' id='physical-verification-panel'><strong>H14-001 physical verification.</strong> This is an explicit, expensive pinned-Docker Strict OPM replay. <button id='verify-physical' type='button' disabled style='max-width:260px;margin:10px 0 0'>Verify H14-001 with Strict OPM</button><div class='status' id='physical-verification-status'>Checking Strict OPM capability...</div></div>
<nav class='section-nav' aria-label='Workspace sections'><a href='#overview'>Overview</a><a href='#run'>Run</a><a href='#result'>Results</a><a href='#evidence'>Evidence</a><a href='#history'>History</a></nav>

<section id='overview' class='workspace-section'>
<div class='section-heading'><div><p class='section-kicker'>Overview</p><h2>Readiness gates</h2></div><p>Independent gates make the next action visible without merging evidence levels.</p></div>
<div id='status-grid' class='gate-grid'><div class='empty'>Loading readiness...</div></div>
<div class='opm-panel'><h3>Strict OPM evidence status</h3><div id='opm-status' class='opm-grid'><div class='opm-item'><span>Status</span><strong>Loading...</strong></div></div></div>
<div class='provider-availability' id='provider-availability'><div><h3>Trajectory runtime</h3><p id='provider-detail'>Loading provider catalog...</p><p id='provider-artifact-status'>Artifact status: loading...</p></div><div><h3>Delivery contract</h3><p id='artifact-contract'>A team artifact must be installed and readable before a provisional surrogate run is allowed.</p><p>Missing or unverified artifacts stay visible as unavailable; the UI never substitutes hidden physics.</p></div></div>
<div class='evidence-grid' id='h14-evidence-panel'><div class='evidence-box'><h3>H14-001 / PROVISIONAL_STRICT_OPM</h3><p id='h14-level'>Loading...</p><p id='h14-reproduction'>Loading...</p><p id='h14-organizer'>ORGANIZER_REFERENCE: NOT_CONFIRMED</p></div><div class='evidence-box'><h3>Physical result</h3><p id='h14-values'>Loading...</p><p id='h14-controls'>Loading...</p></div><div class='evidence-box'><h3>Economic effect</h3><p id='h14-economics'>Loading...</p><p>Official CHDD decomposition is descriptive evidence, not causal attribution.</p></div></div>
<div class='claim-boundary'><strong>Why two result lanes?</strong> The surrogate is fast enough for search and ranking. Strict OPM replay is an explicit physical-verification lane. Neither lane is silently promoted to organizer-native evidence.</div>
</section>

<section id='run' class='workspace-section'>
<div class='section-heading'><div><p class='section-kicker'>Run</p><h2>Experiment controls</h2></div><p>Overrides apply to this run only. Search width is separate from evaluation budget.</p></div>
<fieldset class='fieldset'><legend>Run configuration</legend><div class='controls'>
<label>Scenario<select id='scenario' aria-describedby='scenario-help'></select></label>
<label>Trajectory provider<select id='provider'></select></label>
<label>MAS<select id='mas'><option value='false'>OFF</option><option value='true'>ON</option></select></label>
<label>LLM model<input id='model' value='__MODEL__' readonly></label>
<label>LLM provider<input id='llm-provider' value='__PROVIDER__' readonly></label>
<label>Seed<input id='seed' type='number' value='42' inputmode='numeric'></label>
<label>Optimization budget<input id='budget' type='number' min='1' value='256' inputmode='numeric'></label>
<label>Search preset<select id='search-preset'><option value='benchmark_narrow'>Benchmark / Narrow (frozen Phase-10)</option><option value='recommended_wide_16'>Recommended Wide-16 (evidence)</option><option value='custom'>Custom / manual</option></select></label>
<label>Search width / max discrete candidates<input id='search-width' type='number' min='1' max='256' value='2' inputmode='numeric'></label>
<label>Search profile<select id='search-profile'><option value='normal' selected>Normal</option><option value='conservative'>Conservative</option><option value='wide'>Wide</option></select></label>
<div class='run-action'><button id='run' type='button'>Run experiment</button></div>
</div><p id='scenario-help' class='sr-only'>Approved scenario catalog only. Search width controls the discrete candidate cap and is independent from optimization budget.</p><div class='status' id='status' role='status' aria-live='polite'>Ready</div></fieldset>
<div id='run-intent' class='intent'><h3>Pre-run context</h3><p>Select a scenario to inspect its horizon, provider and evidence level.</p></div>
</section>

<section id='scenario-section' class='workspace-section'>
<div class='section-heading'><div><p class='section-kicker'>Scenario</p><h2>Scenario inspector</h2></div><p>Technical JSON is available on demand.</p></div>
<div id='scenario-facts' class='facts'><div class='empty'>Loading scenario...</div></div>
<details><summary>Technical scenario JSON</summary><pre id='scenario-inspector'>Loading...</pre></details>
</section>

<section id='result' class='workspace-section' hidden>
<div class='result-head'><div><p class='section-kicker'>Results</p><h2 id='result-title'>Run result</h2></div><a id='download' class='download' href='#'>Download predicted-run schedule</a></div>
<span id='result-tier' class='result-tier'>PREDICTED_SURROGATE / PROVISIONAL</span>
<div class='metrics'><div class='metric'><span class='metric-label'>Predicted baseline CHDD</span><strong id='baseline'>-</strong><small>Official CHDD on provider trajectory</small></div><div class='metric'><span class='metric-label'>Predicted optimized CHDD</span><strong id='optimized'>-</strong><small>Selected candidate</small></div><div class='metric'><span class='metric-label'>Predicted delta CHDD</span><strong id='delta'>-</strong><small>Candidate minus baseline</small></div><div class='metric'><span class='metric-label'>Predicted uplift %</span><strong id='uplift'>-</strong><small>Relative predicted change</small></div><div class='metric'><span class='metric-label'>Runtime</span><strong id='runtime'>-</strong><small>Server execution time</small></div></div>
<p class='provenance' id='run-provenance'></p><div class='badges' id='badges'></div><p class='muted' id='provider-status'></p><p class='muted' id='search-accounting'></p><p class='status error' id='run-warning'></p>
<div class='evidence-grid' id='evidence'><div class='evidence-box'><h3>Verification level</h3><p id='verification-status'>-</p><p id='verification-source'>-</p><p id='surrogate-policy'>-</p></div><div class='evidence-box'><h3>Physical reference</h3><p id='physical-reference'>-</p><p id='physical-replay'>Physical candidate replay: -</p><p id='economic-authority'>economic_authority: OfficialChddAdapter/Official CHDD</p></div><div class='evidence-box'><h3>Planning committee</h3><p id='committee-summary'>Production planner · Injection planner · Coordinator</p><p>Disagreement is shown as a trace signal, not a probability.</p></div></div>
<details class='technical-note'><summary>Technical provenance</summary><pre id='technical-provenance'></pre></details>
<div class='summary-list'><div><span>Selected candidate</span><strong id='selected-candidate'>-</strong></div><div><span>Changed wells</span><strong id='changed-well-count'>-</strong></div><div><span>Action summary</span><strong id='action-summary'>-</strong></div><div><span>Run ID</span><strong id='run-id'>-</strong></div></div>
<details><summary>Decision explanation and constraints</summary><pre id='explanation'></pre></details>
</section>

<section id='changed-wells-section' class='workspace-section' hidden><div class='section-heading'><div><p class='section-kicker'>Candidate</p><h2>Changed wells</h2></div><p>Only the selected candidate is shown; dates and rates come from the run report.</p></div><div class='table-scroll'><table><caption>Well-level control changes</caption><thead><tr><th>Well</th><th>Role / state</th><th>Previous state / rate</th><th>New state / rate</th><th>Start</th><th>Duration</th><th>Return / last observed</th><th>Reason</th></tr></thead><tbody id='changed-wells-body'></tbody></table></div></section>

<section id='economics' class='workspace-section' hidden><div class='section-heading'><div><p class='section-kicker'>Economics</p><h2>Economic basis and replay</h2></div><p>Official methodology and research context are reported separately.</p></div><div id='economic-summary' class='panel muted'></div><div class='table-scroll' style='margin-top:12px'><table><caption>Official CHDD decomposition returned by the run</caption><thead><tr><th>Component</th><th>Baseline</th><th>Candidate</th><th>Delta</th></tr></thead><tbody id='economics-body'></tbody></table></div><p class='technical-note'>Counterfactual sensitivity is research context only and is not used as official CHDD.</p><details><summary>Economic details</summary><pre id='economic-details'></pre></details></section>

<section id='candidates' class='workspace-section' hidden><div class='section-heading'><div><p class='section-kicker'>Search</p><h2>Top candidates</h2></div><p>Ranking remains owned by the runtime evaluator and Official CHDD.</p></div><div class='table-scroll'><table><caption>Predicted candidate ranking</caption><thead><tr><th>Rank</th><th>Candidate</th><th>Predicted CHDD</th><th>Predicted delta</th><th>Search</th><th>Validation</th><th>Trajectory</th><th>Changes</th></tr></thead><tbody id='candidate-body'></tbody></table></div></section>

<section id='trace' class='workspace-section' hidden><div class='section-heading'><div><p class='section-kicker'>Evidence</p><h2>Runtime diagnostics</h2></div><p>Expandable technical evidence keeps the primary result scannable.</p></div><div class='split'><details open><summary>MAS trace / Agent trace</summary><pre id='trace-data'></pre></details><details><summary>Optimizer diagnostics</summary><pre id='diagnostics'></pre></details></div></section>

<section id='history' class='workspace-section'><div class='section-heading'><div><p class='section-kicker'>History</p><h2>Run history</h2></div><p>Open a run ID for its stable JSON report.</p></div><div class='table-scroll'><table><caption>Recent experiment runs</caption><thead><tr><th>Run</th><th>Time</th><th>Scenario</th><th>Provider</th><th>MAS</th><th>LLM</th><th>Profile</th><th>Seed</th><th>Budget</th><th>Preset</th><th>Width</th><th>Pred. baseline CHDD</th><th>Pred. best CHDD</th><th>Pred. delta CHDD</th><th>Runtime</th><th>Validation</th></tr></thead><tbody id='history-body'></tbody></table></div></section>

<section id='handoff' class='workspace-section'><div class='section-heading'><div><p class='section-kicker'>Handoff</p><h2>What is ready to share</h2></div><p id='handoff-status'>Loading release gates...</p></div><div class='handoff'><div class='panel'><h3>Repository package</h3><ul><li><strong>Source and Docker build:</strong> reproducible project runtime.</li><li><strong>Evidence:</strong> predicted runs, stored H14-001 replay and separate readiness gates.</li><li><strong>Technical trace:</strong> available from each run report and download endpoint.</li></ul></div><div class='panel'><h3>Tracker handoff</h3><ul><li><strong>Schedule:</strong> download <code>wells_schedule.inc</code> from the selected run.</li><li><strong>Economics:</strong> report CHDD/NPV for the AIOS-controlled period only.</li><li><strong>Claim boundary:</strong> do not label predicted surrogate output as strict OPM or organizer-native.</li></ul></div></div></section>

<script>
const $=id=>document.getElementById(id);
const fmt=v=>v===null||v===undefined||v===''?'-':typeof v==='number'?(Number.isFinite(v)?v.toFixed(2):'-'):String(v);
const jsonText=v=>JSON.stringify(v??{},null,2);
const escapeHtml=v=>String(v??'-').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
class ApiError extends Error{constructor(code,message,status){super(message);this.code=code;this.status=status}}
async function get(url,options){const r=await fetch(url,options);let p={};try{p=await r.json()}catch(_){p={}}if(!r.ok){const detail=p.detail||{};throw new ApiError(detail.code||'REQUEST_FAILED',detail.message||'Request failed',r.status)}return p}
function scenarioLabel(x){return x.label||x.id}
const SEARCH_PRESET_DEFAULTS={benchmark_narrow:{label:'Benchmark / Narrow',width:2},recommended_wide_16:{label:'Recommended Wide-16',width:16}}
const state={status:null,scenario:null,providers:[],pending:false,physicalPending:false}
function providerLabel(value){return ({known_stub:'Known stub / development',synthetic_mock:'Synthetic mock / development',team_surrogate:'Team surrogate / provisional',model_z:'Model Z / unavailable'}[value]||value||'-')}
function valueOr(value,fallback='-'){return value===null||value===undefined||value===''?fallback:value}
function setStatus(message,error=false){$('status').textContent=message;$('status').className=error?'status error':'status'}
function errorMessage(error){const copy={SCENARIO_NOT_FOUND:'Scenario is not available in the approved catalog.',PROVIDER_UNAVAILABLE:'Trajectory provider is unavailable. Select a development provider or install the artifact.',TRAJECTORY_PROVIDER_UNAVAILABLE:'Trajectory provider is unavailable. Select a development provider or install the artifact.',LLM_CONFIGURATION_ERROR:'LLM configuration is unavailable. Check the local provider settings or run MAS OFF.',LLM_PROVIDER_UNAVAILABLE:'LLM provider is unavailable. Check the configured route or run MAS OFF.',LLM_OUTPUT_INVALID:'Planner returned invalid structured output. Review the MAS trace and retry.',RUN_FAILED:'Run failed. Technical details were logged on the server.'};return copy[error?.code]||'The run could not be completed. Check the selected provider and configuration.'}
function gateCard(name,status,reason){const cls=status==='READY'?'ready':status==='PROVISIONAL'?'provisional':status==='BLOCKED'?'blocked':'unknown';return `<article class='gate'><h3>${escapeHtml(name)}</h3><span class='gate-status ${cls}'>${escapeHtml(status)}</span><p>${escapeHtml(reason)}</p></article>`}
function renderH14Evidence(e){const strict=e.provisional_strict_opm||{};const controls=e.control_summary||{};const window=controls.window||{};const effect=e.economic_effect||{};const delta=effect.delta||{};if(e.status!=='AVAILABLE'){$('h14-level').textContent='H14 evidence unavailable; no physical claim is shown.';$('h14-reproduction').textContent='Reproduction status: unavailable';$('h14-values').textContent='No result';$('h14-controls').textContent='No control audit';$('h14-economics').textContent='No economic decomposition';return}$('h14-level').textContent=`Verification: ${strict.label||'PROVISIONAL_STRICT_OPM'} · candidate ${e.candidate_id||'-'}`;$('h14-reproduction').textContent=`Reproductions: ${strict.reproduction_count??'-'} · absolute diff: ${strict.reproduction_absolute_diff??'-'} M RUB`;$('h14-organizer').textContent=`ORGANIZER_REFERENCE: ${e.organizer_reference?.status||'NOT_CONFIRMED'}`;$('h14-values').textContent=`Baseline ${strict.baseline_chdd_m} M RUB · H14 ${strict.candidate_chdd_m} M RUB · delta +${strict.delta_chdd_m} M RUB · uplift +${strict.uplift_percent}%`;$('h14-controls').textContent=`Injector well ${controls.well_id||'-'} · ${controls.control_mode||'-'} ${controls.candidate_rate??'-'} (baseline ${controls.baseline_rates_observed?.join('/')||'-'}) · ${controls.changed_control_count??'-'} changed controls · ${window.start||'-'} to ${window.end||'-'}`;$('h14-economics').textContent=`${effect.authority||'Official CHDD'} · ${effect.currency_unit||'M RUB'} · delta inflow ${delta.discounted_inflow_m??'-'} · delta outflow ${delta.discounted_outflow_m??'-'} · delta FCF ${delta.fcf_m??'-'} · descriptive, non-causal`}
function renderStatus(s){state.status=s;const flags=s.flags||{};const high=s.model_z_high_fidelity||{};const engineering=flags.experiment_api_ready?'READY':'BLOCKED';const model=flags.real_surrogate_inference_ready?'PROVISIONAL':'BLOCKED';const search=flags.experiment_api_ready?'READY':'BLOCKED';const physical=flags.high_fidelity_model_z_verified?'READY':'BLOCKED';const submission=flags.organizer_baseline_parity_verified&&flags.high_fidelity_model_z_verified?'READY':'BLOCKED';$('status-grid').innerHTML=[gateCard('Engineering',engineering,engineering==='READY'?'API and runtime controls available.':'Experiment API is unavailable.'),gateCard('Model runtime',model,model==='PROVISIONAL'?'Team surrogate is available; high-fidelity Model Z is not verified.':(high.detail||'No verified trajectory runtime.')),gateCard('Search',search,search==='READY'?'Scenario catalog, SearchPlan and optimizer boundary available.':'Search runtime is unavailable.'),gateCard('Physical evidence',physical,physical==='READY'?'Physical candidate evidence is verified.':'Strict OPM candidate evidence is not verified.'),gateCard('Submission',submission,submission==='READY'?'Submission evidence gates are satisfied.':'Organizer parity and high-fidelity verification are still blocked.')].join('');const strict=s.readiness?.strict_opm||s.readiness?.opm||{};const strictValue=(keys,fallback)=>{for(const key of keys){if(strict[key]!==undefined)return strict[key]}return fallback};$('opm-status').innerHTML=[['Docker runner',strictValue(['docker_runner_available','docker_available'],'Not exposed by status API')],['Inputs',strictValue(['inputs_available'],'Not exposed by status API')],['OPM executable',strictValue(['executable_available','opm_executable'],high.available?'Available':'Not verified')],['Physical candidate executed',flags.real_surrogate_e2e_ready?'YES':'NO'],['Physical evidence ready',flags.high_fidelity_model_z_verified?'YES':'NO']].map(x=>`<div class='opm-item'><span>${escapeHtml(x[0])}</span><strong>${escapeHtml(x[1])}</strong></div>`).join('');$('app-state').innerHTML=`<strong>${escapeHtml(s.implementation_status||'System status')}</strong>${flags.experiment_ui_ready?'UI/API available':'UI/API blocked'}`;const reference=s.team_surrogate?.artifact_available?'Provisional team artifact is available locally.':'Team surrogate artifact is unavailable.';$('physical-reference-banner').textContent=`This is a separately reported provisional physical baseline. ${reference}`}
const renderStatusWithEvidence=renderStatus;function renderOpmStatus(capability){const status=state.status||{};const evidence=status.h14_evidence||{};const physical=status.physical_verification||{};const stored=physical.stored_h14_evidence_available??(evidence.status==='AVAILABLE');const boolValue=value=>value===true?'YES':value===false?'NO':'-';const rows=[['Docker runner',capability?(capability.docker_available?'AVAILABLE':'UNAVAILABLE'):'Checking...'],['Required inputs',capability?boolValue(capability.inputs_available):'Checking...'],['Current Strict OPM executable',capability?(capability.executable?'AVAILABLE':'UNAVAILABLE'):'Checking...'],['Stored H14 candidate',stored?'AVAILABLE':'UNAVAILABLE'],['Current replay capability',capability?(capability.executable?'READY':'BLOCKED'):(physical.current_replay_executable?'READY':'BLOCKED')]];$('opm-status').innerHTML=rows.map(x=>`<div class='opm-item'><span>${escapeHtml(x[0])}</span><strong>${escapeHtml(x[1])}</strong></div>`).join('')}renderStatus=(s)=>{renderStatusWithEvidence(s);renderH14Evidence(s.h14_evidence||{});const flags=s.flags||{};const trajectory=s.team_surrogate||{};const stored=(s.physical_verification?.stored_h14_evidence_available??(s.h14_evidence?.status==='AVAILABLE'));const cards=[...$('status-grid').children];if(cards[1])cards[1].outerHTML=gateCard('Trajectory runtime',flags.real_surrogate_inference_ready?'PROVISIONAL':'BLOCKED',flags.real_surrogate_inference_ready?'Team surrogate artifact is available; high-fidelity Model Z is not verified.':(trajectory.detail||'Team surrogate artifact is unavailable in this container; development providers remain available.'));if(cards[3])cards[3].outerHTML=gateCard('Stored physical evidence',stored?'PROVISIONAL':'BLOCKED',stored?'H14-001 provisional Strict OPM evidence is stored; current replay capability is reported separately.':'No stored physical evidence is available.');$('app-state').innerHTML=`<strong>${escapeHtml(s.implementation_status||'System status')}</strong>${flags.experiment_ui_ready?'UI/API available':'UI/API blocked'}<span>Current artifact and Strict OPM replay capability are environment-dependent.</span>`;renderOpmStatus(null)}
function renderExecutive(s){const flags=s.flags||{};const artifact=s.team_surrogate||{};const stored=s.physical_verification?.stored_h14_evidence_available??(s.h14_evidence?.status==='AVAILABLE');$('claim-surrogate-value').textContent=flags.real_surrogate_inference_ready?'AVAILABLE / PROVISIONAL':'BLOCKED / DEVELOPMENT ONLY';$('claim-surrogate').textContent=flags.real_surrogate_inference_ready?'Team surrogate artifact is available for predicted CHDD screening; high-fidelity Model Z remains unverified.':'Use known_stub or synthetic_mock for an offline development run.';const strict=s.h14_evidence?.provisional_strict_opm||{};$('claim-physical-value').textContent=stored&&strict.baseline_chdd_m!==undefined?`${fmt(strict.baseline_chdd_m)} -> ${fmt(strict.candidate_chdd_m)} M RUB`:'UNAVAILABLE';$('claim-physical').textContent=stored?`H14-001 - ${strict.reproduction_count??'-'} reproductions - absolute diff ${strict.reproduction_absolute_diff??'-'}`:'No stored physical evidence is available.';const organizer=flags.organizer_baseline_parity_verified?'CONFIRMED':'NOT_CONFIRMED';$('claim-organizer-value').textContent=organizer;$('claim-organizer').textContent=organizer==='CONFIRMED'?'Organizer-native parity is confirmed for the reported evidence.':'Organizer-native Model Z parity and submission NPV remain unconfirmed.';$('handoff-status').textContent=`${flags.experiment_ui_ready?'RUN WORKSPACE READY':'RUN WORKSPACE BLOCKED'} - ${organizer==='CONFIRMED'?'organizer parity confirmed':'external verification blockers remain'}`;renderProviderAvailability()}
function renderProviderAvailability(){const selected=$('provider')?.value;const item=(state.providers||[]).find(x=>x.type===selected);if(!item){$('provider-detail').textContent='Select a provider to inspect its runtime boundary.';$('provider-artifact-status').textContent='Artifact status: not selected';return}const availability=item.available?'AVAILABLE':'UNAVAILABLE';$('provider-detail').textContent=`${providerLabel(item.type)} - ${availability} - ${item.detail||'No additional detail.'}`;const paths=item.artifact_path||(Array.isArray(item.artifact_paths)?item.artifact_paths.join(', '):'');const delivery=(state.status?.artifact_delivery?.checks||[]).find(x=>x.artifact_id==='wellst-v1-ec95df7f7c95');const deliveryText=delivery?`Delivery contract: ${delivery.status} - ${delivery.detail}`:'';$('provider-artifact-status').textContent=item.type==='team_surrogate'?(deliveryText||'Artifact delivery status is unavailable.'):(item.artifact_available?`Artifact available${paths?`: ${paths}`:''}`:'No artifact required for this provider.')}
const renderStatusWithExecutive=renderStatus;renderStatus=(s)=>{renderStatusWithExecutive(s);renderExecutive(s)}
async function loadPhysicalCapability(){try{const p=await get('/api/physical-verifications/capability');renderOpmStatus(p);const ready=Boolean(p.executable);$('verify-physical').disabled=!ready;$('physical-verification-status').textContent=ready?'Ready: pinned Strict OPM replay is available.':'Blocked: '+((p.reasons||[]).join('; ')||'Strict OPM is unavailable.')}catch(e){$('physical-verification-status').textContent='Blocked: physical verification capability is unavailable.'}}
function renderPhysicalVerification(p){const passed=p.status==='SUCCEEDED';const controls=p.control_semantics||{};$('physical-verification-status').textContent=`${p.status||'UNKNOWN'} · ${p.verification_level||'unverified'} · CHDD ${fmt(p.official_chdd_m)} M RUB · delta ${fmt(p.delta_chdd_m)} M RUB · changed controls ${valueOr(controls.changed_control_count)}`+ (passed?'':' · '+valueOr(p.failure_reason,'no accepted physical result'));}
async function verifyPhysical(){if(state.physicalPending)return;state.physicalPending=true;$('verify-physical').disabled=true;$('physical-verification-status').textContent='Running pinned Strict OPM replay. This may take a long time.';try{const p=await get('/api/physical-verifications',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({incumbent_id:'H14-001'})});renderPhysicalVerification(p)}catch(e){$('physical-verification-status').textContent='Physical verification failed: '+errorMessage(e)}finally{state.physicalPending=false;await loadPhysicalCapability()}}
function applySearchPreset(id){const preset=SEARCH_PRESET_DEFAULTS[id];if(preset)$('search-width').value=preset.width;updateIntent()}
function fact(label,value){return `<div class='fact'><span>${escapeHtml(label)}</span><strong>${escapeHtml(valueOr(value))}</strong></div>`}
function renderScenario(p){state.scenario=p;const opt=p.optimization_horizon||{};const evalH=p.evaluation_horizon||{};const initial=p.initial_state||{};$('scenario-facts').innerHTML=[fact('Wells',p.well_count),fact('Optimization horizon',`${valueOr(opt.months)} months`),fact('Evaluation horizon',`${valueOr(evalH.months)} months`),fact('Initial state',initial.date||'demo initial state'),fact('Provider',providerLabel(p.provider)),fact('Artifact policy',providerLabel(p.provider)),fact('Economic status',p.economic_value_status||p.predicted_chdd?.status||'predicted / provisional'),fact('Physical reference',p.physical_strict_opm_reference?.chdd_m?`${p.physical_strict_opm_reference.chdd_m} M RUB`:'separate / unavailable')].join('');$('scenario-inspector').textContent=jsonText(p);updateIntent()}
function updateIntent(){const scenario=$('scenario')?.selectedOptions?.[0];const p=state.scenario||{};const horizon=p.optimization_horizon||{};const initial=p.initial_state||{};const provider=$('provider')?.value||p.provider||'-';$('run-intent').innerHTML=`<h3>Pre-run context</h3><p><strong>${escapeHtml(scenario?.textContent||p.scenario_id||'-')}</strong> · ${escapeHtml(valueOr(horizon.months))} months · ${escapeHtml(valueOr(p.well_count))} wells · ${escapeHtml(providerLabel(provider))} · MAS ${escapeHtml($('mas')?.value==='true'?'ON':'OFF')} · budget ${escapeHtml($('budget')?.value||'-')} · width ${escapeHtml($('search-width')?.value||'-')} · initial state ${escapeHtml(initial.date||'demo')}</p>`}
async function load(){const [status,scenarios,providers]=await Promise.all([get('/api/status'),get('/api/scenarios'),get('/api/providers')]);renderStatus(status);$('scenario').innerHTML=scenarios.map(x=>`<option value='${escapeHtml(x.id)}'>${escapeHtml(scenarioLabel(x))}</option>`).join('');$('provider').innerHTML=providers.map(x=>`<option value='${escapeHtml(x.type)}' ${x.available?'':'disabled'}>${escapeHtml(providerLabel(x.type))}${x.available?'':' (unavailable)'}</option>`).join('');$('scenario').onchange=inspector;$('provider').onchange=updateIntent;$('mas').onchange=updateIntent;$('seed').oninput=updateIntent;$('budget').oninput=updateIntent;$('search-profile').onchange=updateIntent;$('search-width').oninput=()=>{if(Object.values(SEARCH_PRESET_DEFAULTS).every(x=>String(x.width)!==String($('search-width').value)))$('search-preset').value='custom';updateIntent()};$('search-preset').onchange=()=>{applySearchPreset($('search-preset').value);updateIntent()};$('verify-physical').onclick=verifyPhysical;await inspector();await history();await loadPhysicalCapability()}
async function inspector(){if(!$('scenario').value)return;const p=await get('/api/scenarios/'+encodeURIComponent($('scenario').value));const providerOption=[...$('provider').options].find(x=>x.value===p.provider&&!x.disabled);if(providerOption)$('provider').value=p.provider;const preset=p.recommended_search_preset||'benchmark_narrow';$('search-preset').value=preset;applySearchPreset(preset);renderScenario(p)}
const loadWithProviderState=load;load=async()=>{await loadWithProviderState();state.providers=await get('/api/providers');renderProviderAvailability();$('provider').onchange=()=>{updateIntent();renderProviderAvailability()}}
const inspectorWithProviderState=inspector;inspector=async()=>{await inspectorWithProviderState();renderProviderAvailability()}
function badge(name,value){return `<span class='badge ${value?'ok':'no'}'>${escapeHtml(name)}: ${value?'YES':'NO'}</span>`}
function renderVerification(p){const replay=p.replay||{};const predicted=p.optimized_economic_value_status||p.optimized?.economic_value_status||'predicted / provisional';$('verification-status').innerHTML=`<strong>Run level:</strong> ${escapeHtml(predicted)}`;$('verification-source').innerHTML=`<strong>Source:</strong> Official CHDD applied to ${escapeHtml(p.trajectory_provider||'provider trajectory')}`;$('surrogate-policy').innerHTML=`<strong>Surrogate policy:</strong> ${escapeHtml(p.provider_status?.fidelity||'provisional; no high-fidelity claim')}`;const physical=replay.physical_replay_verified?'YES':'NO';$('physical-replay').textContent=`Physical candidate replay: ${physical} (${replay.semantic_status||'not physically replayed'})`;const reference=p.scenario_inspector?.physical_strict_opm_reference?.chdd_m||p.economics?.physical?.baseline?.chdd_m;$('physical-reference').textContent=`Reference baseline: ${fmt(reference)} M RUB; candidate physical evidence: ${physical}`;$('economic-authority').textContent=`economic_authority: ${p.economic_authority||p.official_chdd_authority||'OfficialChddAdapter/Official CHDD'}`}
function renderChangedWells(p){const raw=(p.candidate_change_summary?.length?p.candidate_change_summary:p.selected?.schedule_changes)||[];const groups=new Map();for(const item of raw){const before=Array.isArray(item.before)?item.before:[item.before_mode,item.before_rate];const after=Array.isArray(item.after)?item.after:[item.after_mode,item.after_rate];const id=String(item.well_id??item.well??'-');const row=groups.get(id)||{id,items:[]};row.items.push({date:item.date||'-',before,after,reason:item.reason||item.description||'Selected candidate change'});groups.set(id,row)}const rows=[...groups.values()].map(group=>{const first=group.items[0],last=group.items[group.items.length-1];const mode=x=>x?.[0]||'-';const rate=x=>x?.[1]===undefined?'-':fmt(x[1]);return `<tr><td>${escapeHtml(group.id)}</td><td>${escapeHtml(mode(last.after)||mode(first.before))}</td><td>${escapeHtml(mode(first.before))} / ${escapeHtml(rate(first.before))}</td><td>${escapeHtml(mode(last.after))} / ${escapeHtml(rate(last.after))}</td><td>${escapeHtml(first.date)}</td><td>${escapeHtml(group.items.length+' control date(s)')}</td><td>${escapeHtml(mode(last.after))}</td><td class='wrap'>${escapeHtml(first.reason)}</td></tr>`});$('changed-wells-body').innerHTML=rows.join('')||`<tr><td colspan='8'>No selected-candidate well changes reported.</td></tr>`;$('changed-well-count').textContent=String(rows.length)}
function renderEconomics(p){const e=p.economics||{};const d=e.decomposition||{};const b=d.baseline||{};const o=d.optimized||{};const delta=d.delta||{};const keys=[...new Set([...Object.keys(b),...Object.keys(o),...Object.keys(delta)])].filter(k=>[b[k],o[k],delta[k]].some(v=>typeof v==='number'));if(!keys.length)keys.push('chdd_m');$('economics-body').innerHTML=keys.map(k=>`<tr><td>${escapeHtml(k)}</td><td>${escapeHtml(fmt(typeof b[k]==='number'?b[k]:k==='chdd_m'?p.baseline_npv_m:null))}</td><td>${escapeHtml(fmt(typeof o[k]==='number'?o[k]:k==='chdd_m'?p.optimized_npv_m:null))}</td><td>${escapeHtml(fmt(typeof delta[k]==='number'?delta[k]:k==='chdd_m'?p.delta_npv_m:null))}</td></tr>`).join('');const physical=e.physical||{};const replay=p.replay||{};$('economic-summary').textContent=[`Predicted CHDD: ${fmt(p.optimized_npv_m)} (Official CHDD on provider trajectory)`,`Physical reference: ${fmt(physical.baseline?.chdd_m||p.scenario_inspector?.physical_strict_opm_reference?.chdd_m)} M RUB`,`Replay: ${replay.semantic_status||'unknown'}`,`Physical candidate replay: ${replay.physical_replay_verified?'YES':'NO'}`].join(' | ');$('economic-details').textContent=jsonText({predicted:e.predicted,reference:e.reference,decomposition:e.decomposition,replay})}
function render(p){$('result').hidden=false;$('changed-wells-section').hidden=false;$('economics').hidden=false;$('candidates').hidden=false;$('trace').hidden=false;$('result-title').textContent=`Run result · ${p.scenario_id||'-'}`;$('baseline').textContent=fmt(p.baseline_npv_m);$('optimized').textContent=fmt(p.optimized_npv_m);$('delta').textContent=fmt(p.delta_npv_m);$('uplift').textContent=fmt(p.uplift_percent);$('runtime').textContent=p.runtime_ms===null||p.runtime_ms===undefined?'-':`${fmt(p.runtime_ms)} ms`;$('run-id').textContent=p.run_id||'-';$('selected-candidate').textContent=p.selected?.candidate_id||p.decision?.selected_candidate_id||'-';$('action-summary').textContent=p.candidate_change_summary?.length?`${p.candidate_change_summary.length} dated change(s)`:'No changes reported';const inspector=p.scenario_inspector||{};const horizon=inspector.optimization_horizon||{};const initial=inspector.initial_state||{};const artifact=p.provider_status?.artifact||{};const canonical=p.scenario_id==='baseline-real-initial-state-v1';$('run-provenance').textContent=[`Scenario: ${canonical?'Canonical 224-month benchmark':(p.scenario_id||'-')}`,`Horizon: ${horizon.months||'-'} months`,`Initial state: ${initial.date||'demo initial state'}`,`Wells: ${inspector.well_count||'-'}`,`Trajectory: ${providerLabel(p.trajectory_provider)}`,`Surrogate policy: ${providerLabel(p.trajectory_provider)}`,`Economic authority: ${p.economic_authority||p.official_chdd_authority||'Official CHDD'}`,`Value status: ${p.optimized_economic_value_status||'predicted, unverified'}`].join(' | ');$('badges').innerHTML=[badge('Trajectory Validated',p.trajectory_validated),badge('Search Feasible',p.search_feasible),badge('Validation Ready',p.validation_ready),badge('Surrogate Loaded',p.team_surrogate_provider_ready),badge('High Fidelity Verified',p.high_fidelity_verified)].join('');$('provider-status').textContent=[providerLabel(p.trajectory_provider),artifact.dataset_version,artifact.fidelity,artifact.device].filter(Boolean).join(' | ');const accounting=p.optimizer_diagnostics?.budget_accounting||{};const candidateWells=accounting.candidate_wells_considered||[];const preset=accounting.search_preset||'custom';$('search-accounting').textContent=Object.keys(accounting).length?[`Search preset: ${SEARCH_PRESET_DEFAULTS[preset]?.label||preset}`,`Candidate wells considered: ${candidateWells.length?candidateWells.join(', '):'field-wide / none explicit'}`,`Budget requested/effective: ${accounting.requested_evaluation_budget}/${accounting.effective_evaluation_budget}`,`raw/unique/admitted: ${accounting.generated_candidates}/${accounting.unique_candidates_after_dedup}/${accounting.candidates_admitted_to_evaluation}`,`baseline/challenger evaluations: ${accounting.baseline_evaluations}/${accounting.evaluated_challengers}`,`surrogate/Official CHDD calls: ${accounting.surrogate_calls}/${accounting.official_chdd_calls}`,`beam/iterations: ${accounting.beam_width}/${accounting.iterations}`,`discrete cap/selected wells: ${accounting.max_discrete_candidates}/${accounting.max_selected_wells}`,`budget exhausted: ${accounting.budget_exhausted?'YES':'NO'}`].join(' | '):'';$('run-warning').textContent=(p.warnings||[]).join(' ');$('explanation').textContent=jsonText({decision:p.decision_explanation,changes:p.candidate_change_summary,constraints:p.constraint_summary});renderVerification(p);renderChangedWells(p);renderEconomics(p);const trace=p.agent_trace||p.traces||[];const agents=[...new Set(trace.map(x=>x.agent||x.details?.agent).filter(Boolean))];$('committee-summary').textContent=agents.length?`${agents.join(' · ')} · disagreement is available in the trace`:'Production planner · Injection planner · Coordinator';$('technical-provenance').textContent=jsonText({provider_status:p.provider_status,model:p.llm_model,llm_provider:p.llm_provider,artifact});$('download').href='/api/runs/'+encodeURIComponent(p.run_id)+'/schedule';$('candidate-body').innerHTML=(p.top_candidates||[]).map((x,i)=>`<tr><td>${i+1}</td><td>${escapeHtml(x.candidate_id)}</td><td>${escapeHtml(fmt(x.predicted_chdd_m))}</td><td>${escapeHtml(fmt(x.delta_chdd_m))}</td><td>${x.search_feasible?'YES':'NO'}</td><td>${x.validation_ready?'YES':'NO'}</td><td>${escapeHtml(providerLabel(x.trajectory_provider))}</td><td>${escapeHtml((x.schedule_changes||[]).length)}</td></tr>`).join('')||`<tr><td colspan='8'>No candidates reported.</td></tr>`;$('trace-data').textContent=jsonText(trace);$('diagnostics').textContent=jsonText(p.optimizer_diagnostics||p.llm_diagnostics||{})}
const renderWithTier=render;render=(p)=>{renderWithTier(p);const replay=p.replay||{};const tier=p.high_fidelity_verified?'HIGH_FIDELITY_VERIFIED':replay.physical_replay_verified?'PHYSICAL_REPLAY':'PREDICTED_SURROGATE / PROVISIONAL';$('result-tier').textContent=tier}
async function history(){const rows=await get('/api/runs');$('history-body').innerHTML=rows.map(x=>`<tr><td><a href='/api/runs/${encodeURIComponent(x.run_id)}'>${escapeHtml(x.run_id)}</a></td><td>${escapeHtml(x.timestamp||'-')}</td><td>${escapeHtml(x.scenario_id)}</td><td>${escapeHtml(providerLabel(x.trajectory_provider))}</td><td>${x.mas_enabled?'ON':'OFF'}</td><td>${escapeHtml(x.llm_model||'-')}</td><td>${escapeHtml(x.search_profile||'normal')}</td><td>${escapeHtml(x.seed??'-')}</td><td>${escapeHtml(x.budget??'-')}</td><td>${escapeHtml(SEARCH_PRESET_DEFAULTS[x.search_preset]?.label||x.search_preset||'custom')}</td><td>${escapeHtml(x.search_width??'-')}</td><td>${escapeHtml(fmt(x.baseline_npv_m))}</td><td>${escapeHtml(fmt(x.optimized_npv_m))}</td><td>${escapeHtml(fmt(x.delta_npv_m))}</td><td>${escapeHtml(x.runtime_ms===null||x.runtime_ms===undefined?'-':fmt(x.runtime_ms)+' ms')}</td><td>${escapeHtml(x.validation_status)}</td></tr>`).join('')||`<tr><td colspan='16'>No runs yet.</td></tr>`}
async function runExperiment(){if(state.pending)return;state.pending=true;$('run').disabled=true;$('run').setAttribute('aria-busy','true');setStatus('Submitting run...');try{const p=await get('/api/runs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({scenario:$('scenario').value,trajectory_provider:$('provider').value,mas_enabled:$('mas').value==='true',seed:Number($('seed').value),optimization_budget:Number($('budget').value),search_preset:$('search-preset').value==='custom'?null:$('search-preset').value,search_width:Number($('search-width').value),search_profile:$('search-profile').value,llm_model:$('model').value,llm_provider:$('llm-provider').value})});render(p);setStatus(`Run completed · ${p.run_id||'report available'}`);await history()}catch(e){setStatus(errorMessage(e),true)}finally{state.pending=false;$('run').disabled=false;$('run').removeAttribute('aria-busy')}}
$('run').onclick=runExperiment;load().catch(e=>setStatus(errorMessage(e),true));
</script>
</main>
</body>
</html>""".replace('__MODEL__', polza.model).replace('__PROVIDER__', polza.provider).encode('utf-8')




_SAFE_RUN_ID = re.compile(r"^[A-Za-z0-9_.-]+$")
_CANONICAL_SCENARIO_ID = "baseline-real-initial-state-v1"
_RECOMMENDED_CANONICAL_SEARCH_WIDTH = resolve_search_preset("recommended_wide_16").max_discrete_candidates

_SCENARIO_CATALOG = (
    ("configs/phase1.known_stub.json", "phase1-known-stub (Smoke, 1 month, demo initial state)"),
    ("configs/kt2_surrogate_demo.json", "kt2-surrogate-demo (Quick Demo, 4 months, demo initial state)"),
    (
        "experiments/campaign/configs/baseline_real_initial_state_v1.json",
        "baseline-real-initial-state-v1 (Canonical, 224 months, 103 wells, real initial state 2007-01-01)",
    ),
)


class ExperimentService:
    def __init__(self, repo_root: str | Path, output_root: str | Path) -> None:
        self.repo_root = Path(repo_root).resolve()
        self.output_root = Path(output_root).resolve()
        self.output_root.mkdir(parents=True, exist_ok=True)
        self.history_path = self.output_root / "run_history.jsonl"
        self._results: dict[str, Any] = {}
        self._history_lock = Lock()

    def _write_run_status(
        self,
        run_id: str,
        *,
        state: str,
        scenario_id: str,
        trajectory_provider: str | None,
        mas_enabled: bool,
        seed: int | None,
        optimization_budget: int | None,
        search_width: int | None,
        search_profile: str | None,
        started_at: str,
        finished_at: str | None = None,
        error_code: str | None = None,
        result: Mapping[str, Any] | None = None,
    ) -> None:
        """Persist a path-free lifecycle record for the UI progress view."""
        payload: dict[str, Any] = {
            "schema_version": "aios.track2.run-status.v1",
            "run_id": run_id,
            "scenario_id": scenario_id,
            "state": state,
            "trajectory_provider": trajectory_provider,
            "mas_enabled": mas_enabled,
            "seed": seed,
            "optimization_budget": optimization_budget,
            "search_width": search_width,
            "search_profile": search_profile,
            "started_at": started_at,
            "finished_at": finished_at,
            "error_code": error_code,
        }
        if result is not None:
            payload["metrics"] = {
                key: result.get(key)
                for key in ("baseline_npv_m", "optimized_npv_m", "delta_npv_m", "runtime_ms")
                if key in result
            }
        path = self.output_root / run_id / "run_status.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")

    def run_status(self, run_id: str) -> dict[str, Any]:
        self._validate_run_id(run_id)
        path = self.output_root / run_id / "run_status.json"
        if not path.is_file():
            raise KeyError(run_id)
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise KeyError(run_id) from exc
        if not isinstance(payload, dict):
            raise KeyError(run_id)
        return payload

    def scenarios(self) -> list[dict[str, Any]]:
        result = []
        for path, label in self._scenario_catalog_entries():
            try:
                scenario = load_optimization_scenario(path)
            except (ValueError, KeyError, TypeError):
                continue
            result.append(
                {
                    "id": scenario.scenario_id,
                    "filename": path.name,
                    "label": label,
                    "catalog_path": path.relative_to(self.repo_root).as_posix(),
                    "provider": scenario.provider.type,
                    "recommended_search_width": (
                        _RECOMMENDED_CANONICAL_SEARCH_WIDTH
                        if scenario.scenario_id == _CANONICAL_SCENARIO_ID
                        else scenario.optimizer.max_discrete_candidates
                    ),
                    "recommended_search_preset": (
                        "recommended_wide_16"
                        if scenario.scenario_id == _CANONICAL_SCENARIO_ID
                        else "benchmark_narrow"
                    ),
                }
            )
        return result

    def _scenario_catalog_paths(self) -> tuple[Path, ...]:
        return tuple(path for path, _ in self._scenario_catalog_entries())

    def _scenario_catalog_entries(self) -> tuple[tuple[Path, str], ...]:
        return tuple(
            ((self.repo_root / relative_path).resolve(), label)
            for relative_path, label in _SCENARIO_CATALOG
        )

    def scenario_inspector(self, spec: str) -> dict[str, Any]:
        path = self._resolve_catalog_path(spec)
        scenario = load_optimization_scenario(path)
        catalog_item = next(
            (item for item in self.providers() if item.get("type") == scenario.provider.type),
            {"name": scenario.provider.type},
        )
        inspector = build_scenario_inspector(
            scenario,
            provider_status=self._provider_inspector_status(catalog_item),
        )
        inspector["catalog_path"] = path.relative_to(self.repo_root).as_posix()
        inspector["recommended_search_width"] = (
            _RECOMMENDED_CANONICAL_SEARCH_WIDTH
            if scenario.scenario_id == _CANONICAL_SCENARIO_ID
            else scenario.optimizer.max_discrete_candidates
        )
        inspector["recommended_search_preset"] = (
            "recommended_wide_16"
            if scenario.scenario_id == _CANONICAL_SCENARIO_ID
            else "benchmark_narrow"
        )
        inspector["search_preset"] = self._preset_for_optimizer(scenario.optimizer)
        inspector["search_presets"] = self.search_presets()
        inspector["search_controls"] = {
            "requested_evaluation_budget": scenario.optimizer.total_evaluation_budget,
            "effective_evaluation_budget": scenario.optimizer.total_evaluation_budget,
            "search_width": scenario.optimizer.max_discrete_candidates,
            "max_discrete_candidates": scenario.optimizer.max_discrete_candidates,
            "max_selected_wells": scenario.optimizer.max_selected_wells,
            "beam_width": scenario.optimizer.beam_width,
            "iterations": scenario.optimizer.iterations,
            "search_preset": self._preset_for_optimizer(scenario.optimizer),
        }
        return inspector

    @staticmethod
    def _provider_inspector_status(catalog_item: dict[str, Any]) -> dict[str, Any]:
        result = dict(catalog_item)
        artifact_path = result.get("artifact_path")
        single_artifact_types = {
            "team_surrogate",
            "team_surrogate_challenger",
        }
        if result.get("type") in single_artifact_types and artifact_path:
            try:
                manifest = json.loads((Path(str(artifact_path)) / "manifest.json").read_text(encoding="utf-8"))
            except (OSError, TypeError, UnicodeDecodeError, json.JSONDecodeError):
                return result
            metadata = manifest.get("metadata", {})
            if not isinstance(metadata, dict):
                metadata = {}
            try:
                model_config = json.loads(
                    (Path(str(artifact_path)) / "model_config.json").read_text(encoding="utf-8")
                )
            except (OSError, TypeError, UnicodeDecodeError, json.JSONDecodeError):
                model_config = {}
            if not isinstance(model_config, dict):
                model_config = {}
            artifact = {
                "artifact_id": manifest.get("artifact_id"),
                "checkpoint_sha256": manifest.get("checkpoint_sha256"),
                "dataset_manifest_hash": manifest.get("dataset_manifest_hash"),
                "dataset_version": metadata.get("dataset_version"),
                "fidelity": metadata.get("fidelity", "provisional_pretrain"),
                "prediction_mode": model_config.get("prediction_mode", "unknown"),
            }
            result["artifact"] = {key: value for key, value in artifact.items() if value is not None}
            return result
        if result.get("type") == "team_surrogate_ensemble":
            members = []
            for value in result.get("artifact_paths", []):
                try:
                    member_path = Path(str(value))
                    manifest = json.loads((member_path / "manifest.json").read_text(encoding="utf-8"))
                    metadata = manifest.get("metadata", {})
                    members.append(
                        {
                            "artifact_id": manifest.get("artifact_id"),
                            "checkpoint_sha256": manifest.get("checkpoint_sha256"),
                            "dataset_version": metadata.get("dataset_version") if isinstance(metadata, dict) else None,
                            "fidelity": metadata.get("fidelity", "provisional_pretrain") if isinstance(metadata, dict) else None,
                        }
                    )
                except (OSError, TypeError, UnicodeDecodeError, json.JSONDecodeError):
                    return result
            result["artifact"] = {
                "artifact_id": [item["artifact_id"] for item in members],
                "member_artifacts": members,
                "ensemble_members": len(members),
                "fidelity": "provisional_pretrain",
            }
        return result

    def providers(self) -> list[dict[str, Any]]:
        return [dict(item) for item in trajectory_provider_catalog(self.repo_root)]

    def public_providers(self) -> list[dict[str, Any]]:
        return [_public_provider_item(item, self.repo_root) for item in self.providers()]

    @staticmethod
    def search_presets() -> list[dict[str, Any]]:
        return [item.to_dict() for item in SEARCH_PRESETS]

    @staticmethod
    def _preset_for_optimizer(optimizer: Any) -> str:
        return infer_search_preset(optimizer)

    @staticmethod
    def _resolve_search_preset(search_preset: str) -> SearchPreset:
        return resolve_search_preset(search_preset)

    def resolve_scenario(self, spec: str):
        return load_optimization_scenario(self._resolve_catalog_path(spec))

    def _resolve_catalog_path(self, spec: str) -> Path:
        paths = self._scenario_catalog_paths()
        path = next((item for item in paths if item.name == spec), None)
        if path is None:
            for candidate in paths:
                try:
                    if load_optimization_scenario(candidate).scenario_id == spec:
                        path = candidate
                        break
                except (ValueError, KeyError, TypeError):
                    continue
        if path is None or not path.is_file():
            raise ScenarioCatalogError("scenario is outside the config catalog")
        return path.resolve()

    def run(
        self,
        *,
        scenario_spec: str,
        trajectory_provider: str | None,
        mas_enabled: bool,
        seed: int | None,
        optimization_budget: int | None,
        search_width: int | None,
        search_preset: str | None,
        search_profile: str | None,
        llm_model: str | None,
        llm_provider: str | None,
        routing_mode: str | None,
        requested_run_id: str | None = None,
    ) -> dict[str, Any]:
        scenario = self.resolve_scenario(scenario_spec)
        run_id = requested_run_id or f"{scenario.scenario_id}-{uuid4().hex[:10]}"
        self._validate_run_id(run_id)
        if requested_run_id and (self.output_root / run_id).exists():
            raise RunIdConflictError("run id already exists")
        artifacts = replace(scenario.artifacts, output_root=self.output_root)
        optimizer = scenario.optimizer
        if seed is not None:
            optimizer = replace(optimizer, seed=seed)
        if optimization_budget is not None:
            optimizer = replace(optimizer, total_evaluation_budget=optimization_budget)
        effective_search_preset = self._preset_for_optimizer(optimizer)
        if search_preset is not None:
            preset = self._resolve_search_preset(search_preset)
            optimizer = preset.apply(optimizer)
            effective_search_preset = preset.preset_id
        elif search_width is not None:
            optimizer = replace(optimizer, max_discrete_candidates=search_width)
            effective_search_preset = self._preset_for_optimizer(optimizer)
        if search_profile is not None:
            optimizer = replace(optimizer, search_profile=search_profile)
        provider_type = trajectory_provider or scenario.provider.type
        started_at = datetime.now(timezone.utc).isoformat()
        self._write_run_status(
            run_id,
            state="running",
            scenario_id=scenario.scenario_id,
            trajectory_provider=provider_type,
            mas_enabled=mas_enabled,
            seed=optimizer.seed,
            optimization_budget=optimizer.total_evaluation_budget,
            search_width=optimizer.max_discrete_candidates,
            search_profile=optimizer.search_profile,
            started_at=started_at,
        )
        provider_catalog = self.providers()
        if provider_type not in {item["type"] for item in provider_catalog}:
            self._write_run_status(
                run_id,
                state="failed",
                scenario_id=scenario.scenario_id,
                trajectory_provider=provider_type,
                mas_enabled=mas_enabled,
                seed=optimizer.seed,
                optimization_budget=optimizer.total_evaluation_budget,
                search_width=optimizer.max_discrete_candidates,
                search_profile=optimizer.search_profile,
                started_at=started_at,
                finished_at=datetime.now(timezone.utc).isoformat(),
                error_code="PROVIDER_UNSUPPORTED",
            )
            raise ValueError(f"unsupported trajectory_provider: {provider_type}")
        catalog_item = next(item for item in provider_catalog if item["type"] == provider_type)
        if not bool(catalog_item.get("available", False)):
            self._write_run_status(
                run_id,
                state="failed",
                scenario_id=scenario.scenario_id,
                trajectory_provider=provider_type,
                mas_enabled=mas_enabled,
                seed=optimizer.seed,
                optimization_budget=optimizer.total_evaluation_budget,
                search_width=optimizer.max_discrete_candidates,
                search_profile=optimizer.search_profile,
                started_at=started_at,
                finished_at=datetime.now(timezone.utc).isoformat(),
                error_code="PROVIDER_UNAVAILABLE",
            )
            raise ProviderUnavailableError(str(catalog_item.get("detail") or "trajectory provider is unavailable"))
        effective_routing_mode = routing_mode or ("auto" if mas_enabled else scenario.mas.routing_mode)
        mas = MasConfig(
            mode="live" if mas_enabled else "offline_deterministic",
            llm_model=llm_model or scenario.mas.llm_model,
            llm_provider=llm_provider or scenario.mas.llm_provider,
            llm_base_url=scenario.mas.llm_base_url,
            routing_mode=effective_routing_mode,
            allow_fallbacks=effective_routing_mode == "auto",
            reasoning=scenario.mas.reasoning,
            max_llm_calls=scenario.mas.max_llm_calls,
            max_tool_calls_per_agent=scenario.mas.max_tool_calls_per_agent,
            max_output_tokens=scenario.mas.max_output_tokens,
            timeout_seconds=scenario.mas.timeout_seconds,
            max_retries=scenario.mas.max_retries,
            max_iterations=scenario.mas.max_iterations,
            max_context_wells=scenario.mas.max_context_wells,
            search_intent_policy=(
                "evidence_fixed"
                if effective_search_preset == "evidence_fixed_mas" and mas_enabled
                else scenario.mas.search_intent_policy
            ),
        )
        provider_settings = scenario.provider.settings if provider_type == scenario.provider.type else {}
        if not provider_settings:
            if catalog_item.get("artifact_path"):
                provider_settings = {"artifact_path": catalog_item["artifact_path"]}
            elif catalog_item.get("artifact_paths"):
                provider_settings = {"artifact_paths": catalog_item["artifact_paths"]}
        scenario = replace(
            scenario,
            run_id=run_id,
            provider=ProviderConfig(provider_type, provider_settings),
            optimizer=optimizer,
            mas=mas,
            artifacts=artifacts,
        )
        try:
            result = optimize_scenario(scenario, search_preset=effective_search_preset)
        except Exception as exc:
            self._write_run_status(
                run_id,
                state="failed",
                scenario_id=scenario.scenario_id,
                trajectory_provider=provider_type,
                mas_enabled=mas_enabled,
                seed=optimizer.seed,
                optimization_budget=optimizer.total_evaluation_budget,
                search_width=optimizer.max_discrete_candidates,
                search_profile=optimizer.search_profile,
                started_at=started_at,
                finished_at=datetime.now(timezone.utc).isoformat(),
                error_code=getattr(exc, "code", type(exc).__name__),
            )
            raise
        payload = result.to_dict()
        self._results[run_id] = result
        self._append_history(payload)
        self._write_run_status(
            run_id,
            state="completed",
            scenario_id=scenario.scenario_id,
            trajectory_provider=provider_type,
            mas_enabled=mas_enabled,
            seed=optimizer.seed,
            optimization_budget=optimizer.total_evaluation_budget,
            search_width=optimizer.max_discrete_candidates,
            search_profile=optimizer.search_profile,
            started_at=started_at,
            finished_at=datetime.now(timezone.utc).isoformat(),
            result=payload,
        )
        return payload

    def get(self, run_id: str) -> dict[str, Any]:
        self._validate_run_id(run_id)
        if run_id in self._results:
            return self._results[run_id].to_dict()
        report_path = self.output_root / run_id / "run_report.json"
        if report_path.parent.parent != self.output_root or not report_path.is_file():
            raise KeyError(run_id)
        return json.loads(report_path.read_text(encoding="utf-8"))

    def schedule_path(self, run_id: str) -> Path:
        self._validate_run_id(run_id)
        result = self._results.get(run_id)
        path = result.schedule_path if result is not None else self.output_root / run_id / "wells_schedule.inc"
        path = Path(path).resolve()
        run_dir = (self.output_root / run_id).resolve()
        if path.parent != run_dir or not path.is_file():
            raise KeyError(run_id)
        return path

    def history(self, limit: int = 100) -> list[dict[str, Any]]:
        records: dict[str, dict[str, Any]] = {}
        if self.history_path.is_file():
            with self.history_path.open("r", encoding="utf-8") as stream:
                tail = deque(stream, maxlen=max(limit * 2, limit))
            for line in reversed(tail):
                try:
                    item = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(item, dict) and item.get("run_id"):
                    records[str(item["run_id"])] = item
                    if len(records) >= limit:
                        break
        return sorted(records.values(), key=lambda item: str(item.get("timestamp", "")), reverse=True)

    def _append_history(self, payload: Mapping[str, Any]) -> None:
        record = {
            "run_id": payload.get("run_id"),
            "timestamp": payload.get("timestamp") or datetime.now(timezone.utc).isoformat(),
            "scenario_id": payload.get("scenario_id"),
            "trajectory_provider": payload.get("trajectory_provider"),
            "mas_enabled": payload.get("mas_enabled", False),
            "llm_model": payload.get("llm_provenance", {}).get("model") if isinstance(payload.get("llm_provenance"), dict) else None,
            "seed": payload.get("seed"),
            "budget": (
                payload.get("search_plan", {}).get("budget", {}).get("total_evaluation_budget")
                if isinstance(payload.get("search_plan"), dict)
                else None
            ),
            "search_width": (
                payload.get("optimizer_diagnostics", {})
                .get("budget_accounting", {})
                .get("max_discrete_candidates")
                if isinstance(payload.get("optimizer_diagnostics"), dict)
                else None
            ),
            "search_preset": (
                payload.get("optimizer_diagnostics", {}).get("search_preset")
                if isinstance(payload.get("optimizer_diagnostics"), dict)
                else None
            ),
            "search_profile": payload.get("optimizer_diagnostics", {}).get("search_profile", "normal"),
            "baseline_npv_m": payload.get("baseline_npv_m"),
            "optimized_npv_m": payload.get("optimized_npv_m"),
            "delta_npv_m": payload.get("delta_npv_m"),
            "runtime_ms": payload.get("runtime_ms"),
            "validation_status": payload.get("validation_status", "NOT_VALIDATION_READY"),
        }
        with self._history_lock:
            with self.history_path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")

    @staticmethod
    def _validate_run_id(run_id: str) -> None:
        if not _SAFE_RUN_ID.fullmatch(run_id):
            raise KeyError(run_id)


class _Handler(BaseHTTPRequestHandler):
    output_root = Path("outputs")

    def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
        if self.path == "/":
            body = _html()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/status":
            self._send_json(build_status_payload())
        else:
            self._send_json({"error": "not found"}, 404)

    def do_POST(self) -> None:  # noqa: N802 - stdlib handler API
        if self.path == "/api/demo":
            self._send_json(run_synthetic_demo(self.output_root))
        else:
            self._send_json({"error": "not found"}, 404)

    def log_message(self, format: str, *args: object) -> None:
        return


def serve(*, host: str = "127.0.0.1", port: int = 8000, output_root: str | Path = "outputs") -> None:
    try:
        import uvicorn
    except ImportError as exc:
        raise RuntimeError("FastAPI UI dependencies are missing; install the project dependencies") from exc
    print(f"AIOS Track 2 experiment UI: http://{host}:{port}")
    uvicorn.run(create_app(output_root=output_root), host=host, port=port, log_level="warning")


def create_app(*, repo_root: str | Path | None = None, output_root: str | Path = "outputs") -> Any:
    """Build the single FastAPI application used by CLI and local experiments."""
    try:
        from fastapi import Body, FastAPI, HTTPException, Query
        from fastapi.responses import FileResponse
        from pydantic import BaseModel, ConfigDict, Field, ValidationError
    except ImportError as exc:
        raise RuntimeError("FastAPI UI dependencies are missing; install the project dependencies") from exc

    root = Path(repo_root).resolve() if repo_root is not None else Path.cwd().resolve()
    if not (root / "configs").is_dir():
        from aios_track2.paths import discover_repo_root

        root = discover_repo_root()
    output = Path(output_root)
    if output.name != "runs":
        output = output / "runs"
    service = ExperimentService(root, output)
    physical_service = PhysicalVerificationService(root, output.parent / "physical_verifications")
    app = FastAPI(title="AIOS Track 2 Experiment API", version="1")
    app.state.experiment_service = service
    app.state.physical_verification_service = physical_service

    class RunRequest(BaseModel):
        model_config = ConfigDict(extra="forbid")

        scenario: str = "phase1.known_stub.json"
        trajectory_provider: str | None = None
        mas_enabled: bool = False
        seed: int | None = None
        optimization_budget: int | None = Field(default=None, ge=1)
        search_width: int | None = Field(default=None, ge=1, le=256)
        search_preset: Literal["benchmark_narrow", "recommended_wide_16", "evidence_fixed_mas"] | None = None
        search_profile: str = "normal"
        llm_model: str | None = None
        llm_provider: str | None = None
        routing_mode: str | None = None
        requested_run_id: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_.-]+$")

    class PhysicalVerificationRequestBody(BaseModel):
        model_config = ConfigDict(extra="forbid")

        incumbent_id: str = CURRENT_PHYSICAL_INCUMBENT_ID
        timeout_seconds: int | None = Field(default=None, ge=1, le=3 * 60 * 60)

    @app.get("/")
    def index() -> Any:
        from fastapi.responses import HTMLResponse

        return HTMLResponse(_html())

    @app.get("/api/status")
    def status() -> dict[str, Any]:
        return build_status_payload()

    @app.get("/api/scenarios")
    def scenarios() -> list[dict[str, Any]]:
        return service.scenarios()

    @app.get("/api/scenarios/{scenario_id}")
    def scenario_inspector(scenario_id: str) -> dict[str, Any]:
        try:
            return service.scenario_inspector(scenario_id)
        except (KeyError, ValueError) as exc:
            raise HTTPException(status_code=404, detail={"code": "SCENARIO_NOT_FOUND", "message": "scenario not found"}) from exc

    @app.get("/api/providers")
    def providers() -> list[dict[str, Any]]:
        return service.public_providers()

    @app.get("/api/search-presets")
    def search_presets() -> list[dict[str, Any]]:
        return service.search_presets()

    @app.get("/api/llm/models")
    def llm_models() -> dict[str, Any]:
        polza = get_polza_settings()
        return {
            "models": [{"id": polza.model, "default": True}],
            "provider": "polza",
            "provider_route": polza.provider,
            "routing_mode": polza.routing_mode,
            "allow_fallbacks": polza.allow_fallbacks,
            "configured": polza.api_key_configured,
        }

    @app.get("/api/physical-verifications/capability")
    def physical_verification_capability() -> dict[str, Any]:
        return physical_service.capability()

    @app.get("/api/physical-incumbent")
    def current_physical_incumbent() -> dict[str, Any]:
        try:
            return load_reference_candidate(root).to_dict()
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail={"code": "PHYSICAL_INCUMBENT_UNAVAILABLE", "message": "current physical incumbent is unavailable"},
            ) from exc

    @app.get("/api/physical-incumbent/schedule")
    def download_physical_incumbent_schedule() -> Any:
        try:
            schedule_path, registry = _physical_reference_schedule(root)
            expected = registry["expected_result"]
            schedule_hash = registry["schedule"]["sha256"]
            return FileResponse(
                schedule_path,
                filename="wells_schedule.inc",
                media_type="text/plain",
                headers={
                    "X-AIOS-Physical-Candidate": str(registry["candidate_id"]),
                    "X-AIOS-Physical-CHDD-M": str(expected["official_chdd_m"]),
                    "X-AIOS-Physical-SHA256": str(schedule_hash),
                    "X-AIOS-Candidate-State": "PRE_FINAL_CONSTRAINTS_PHYSICAL_REFERENCE",
                },
            )
        except PhysicalVerificationError as exc:
            raise HTTPException(
                status_code=exc.status_code,
                detail={"code": exc.code, "message": str(exc)},
            ) from exc

    @app.get("/api/final-submission")
    def final_submission_status() -> dict[str, Any]:
        try:
            return load_final_submission_manifest(root)
        except FinalSubmissionUnavailable as exc:
            raise HTTPException(status_code=503, detail={"code": exc.code, "message": str(exc)}) from exc

    @app.get("/api/final-submission/schedule")
    def download_final_submission_schedule() -> Any:
        try:
            schedule_path, manifest = final_submission_schedule(root)
            return FileResponse(
                schedule_path,
                filename="wells_schedule.inc",
                media_type="text/plain",
                headers={
                    "X-AIOS-Final-Candidate": str(manifest["candidate_id"]),
                    "X-AIOS-Final-SHA256": str(manifest["schedule_sha256"]),
                    "X-AIOS-Submission-Status": "SUBMISSION_APPROVED",
                },
            )
        except FinalSubmissionUnavailable as exc:
            raise HTTPException(status_code=409, detail={"code": exc.code, "message": str(exc)}) from exc

    @app.post("/api/physical-verifications")
    def create_physical_verification(request: Any = Body(...)) -> dict[str, Any]:
        try:
            request = PhysicalVerificationRequestBody.model_validate(request)
            timeout_seconds = request.timeout_seconds or 3 * 60 * 60
            if request.incumbent_id == GOLDEN_INCUMBENT_ID:
                result = physical_service.verify_golden(timeout_seconds=timeout_seconds)
            else:
                result = physical_service.verify_incumbent(
                    request.incumbent_id,
                    timeout_seconds=timeout_seconds,
                )
            return result.public_dict(root)
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail={"code": "REQUEST_INVALID", "message": "invalid physical verification request"}) from exc
        except PhysicalVerificationError as exc:
            raise HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": str(exc)}) from exc

    @app.get("/api/physical-verifications/{verification_id}")
    def get_physical_verification(verification_id: str) -> dict[str, Any]:
        try:
            return physical_service.get(verification_id)
        except PhysicalVerificationError as exc:
            raise HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": str(exc)}) from exc

    @app.post("/api/runs")
    def create_run(request: Any = Body(...)) -> dict[str, Any]:
        try:
            request = RunRequest.model_validate(request)
            return _public_run_payload(service.run(
                scenario_spec=request.scenario,
                trajectory_provider=request.trajectory_provider,
                mas_enabled=request.mas_enabled,
                seed=request.seed,
                optimization_budget=request.optimization_budget,
                search_width=request.search_width,
                search_preset=request.search_preset,
                search_profile=request.search_profile,
                llm_model=request.llm_model,
                llm_provider=request.llm_provider,
                routing_mode=request.routing_mode,
                requested_run_id=request.requested_run_id,
            ))
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail={"code": "REQUEST_INVALID", "message": "invalid run request"}) from exc
        except ScenarioCatalogError as exc:
            raise HTTPException(status_code=404, detail={"code": "SCENARIO_NOT_FOUND", "message": "scenario not found"}) from exc
        except RunIdConflictError as exc:
            raise HTTPException(status_code=409, detail={"code": "RUN_ID_CONFLICT", "message": "run id already exists"}) from exc
        except LlmConfigurationError as exc:
            raise HTTPException(status_code=400, detail={"code": exc.code, "message": str(exc)}) from exc
        except LlmOutputInvalid as exc:
            raise HTTPException(status_code=422, detail={"code": exc.code, "message": str(exc)}) from exc
        except LlmProviderUnavailable as exc:
            raise HTTPException(status_code=503, detail={"code": exc.code, "message": str(exc)}) from exc
        except LlmError as exc:
            raise HTTPException(status_code=422, detail={"code": exc.code, "message": str(exc)}) from exc
        except ProviderUnavailableError as exc:
            raise HTTPException(status_code=503, detail={"code": getattr(exc, "code", "PROVIDER_UNAVAILABLE"), "message": str(exc)}) from exc
        except Exception as exc:
            logger.exception("experiment run failed", extra={"error_type": type(exc).__name__})
            raise HTTPException(
                status_code=400,
                detail={"code": "RUN_FAILED", "message": "run failed", "detail_type": type(exc).__name__},
            ) from exc

    @app.get("/api/runs")
    def list_or_create_runs(limit: int = Query(default=100, ge=1, le=500)) -> list[dict[str, Any]]:
        return service.history(limit=limit)

    @app.get("/api/runs/{run_id}/status")
    def run_status(run_id: str) -> dict[str, Any]:
        try:
            return service.run_status(run_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail={"code": "RUN_NOT_FOUND", "message": "run not found"}) from exc

    @app.get("/api/runs/{run_id}/schedule")
    def download_schedule(run_id: str) -> Any:
        try:
            schedule = service.schedule_path(run_id)
            try:
                payload = service.get(run_id)
            except KeyError:
                payload = {}
            candidate_state = str(payload.get("candidate_state", "PHYSICAL_VALIDATION_REQUIRED"))
            return FileResponse(
                schedule,
                filename="wells_schedule.inc",
                media_type="text/plain",
                headers={
                    "X-AIOS-Artifact-Class": "physical-validation-candidate",
                    "X-AIOS-Candidate-State": candidate_state,
                    "X-AIOS-Final-Submission": "false",
                },
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail={"code": "RUN_NOT_FOUND", "message": "run not found"}) from exc

    @app.get("/api/runs/{run_id}/trace")
    def get_trace(run_id: str) -> Any:
        try:
            payload = service.get(run_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail={"code": "RUN_NOT_FOUND", "message": "run not found"}) from exc
        public = _public_run_payload(payload)
        return {"run_id": run_id, "agent_trace": public.get("agent_trace", public.get("traces", []))}

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: str) -> dict[str, Any]:
        try:
            return _public_run_payload(service.get(run_id))
        except KeyError as exc:
            raise HTTPException(status_code=404, detail={"code": "RUN_NOT_FOUND", "message": "run not found"}) from exc

    return app
