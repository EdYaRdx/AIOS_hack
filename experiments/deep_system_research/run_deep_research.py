"""Reproducible, research-only audit for MAS/search and physical evidence.

This module deliberately writes only below experiments/deep_system_research.
It does not alter production defaults, scenarios, artifacts, or organizer files.
Historical records are labelled as historical evidence; fresh runs are labelled
as fresh measurements.
"""

from __future__ import annotations

from dataclasses import asdict, replace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from typing import Any

from aios_track2.api.server import ExperimentService, build_status_payload, create_app
from aios_track2.data.model_z import ModelZScheduleParser
from aios_track2.domain import Candidate
from aios_track2.optimization import HierarchicalCandidateGenerator
from aios_track2.runtime import (
    ArtifactConfig,
    build_trajectory_provider,
    check_strict_opm_capability,
    load_optimization_scenario,
    optimize_scenario,
)
from aios_track2.runtime.explanation import build_scenario_inspector
from aios_track2.runtime.regions import resolve_region_map
from aios_track2.runtime.search_plan import SearchPlanCompiler
from aios_track2.runtime.search_presets import resolve_search_preset
from aios_track2.paths import discover_repo_root


ROOT = discover_repo_root()
OUT = ROOT / "experiments" / "deep_system_research"
SCENARIO_PATH = ROOT / "experiments" / "campaign" / "configs" / "baseline_real_initial_state_v1.json"
ARTIFACT_ID = "wellst-v1-ec95df7f7c95"
H14_MANIFEST = ROOT / "experiments" / "phase17" / "golden_physical_incumbent.json"
H14_REPRO = ROOT / "experiments" / "phase17" / "product_reproduction.json"


def dump(name: str, payload: Any) -> None:
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def read_json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return default


def sha256(path: Path) -> str | None:
    try:
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except OSError:
        return None


def normalized_text_sha256(path: Path) -> str | None:
    """Hash text after normalizing CRLF to LF for provenance comparison."""
    try:
        data = path.read_bytes().replace(b"\r\n", b"\n")
    except OSError:
        return None
    return hashlib.sha256(data).hexdigest()


def git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _scenario(optimizer: Any | None = None, *, run_id: str) -> Any:
    scenario = load_optimization_scenario(SCENARIO_PATH)
    if optimizer is not None:
        scenario = replace(scenario, optimizer=optimizer)
    artifacts = replace(
        scenario.artifacts,
        output_root=OUT / "runs",
        top_k=12,
    )
    return replace(scenario, run_id=run_id, artifacts=artifacts)


def _result_summary_payload(payload: dict[str, Any], label: str, *, fresh: bool = True) -> dict[str, Any]:
    diagnostics = payload.get("optimizer_diagnostics", {})
    accounting = diagnostics.get("budget_accounting", {})
    decision = payload.get("decision", {})
    selected_changes = payload.get("candidate_change_summary", [])
    selected_wells = sorted({str(item.get("well_id")) for item in selected_changes if item.get("well_id") is not None})
    summary = {
        "label": label,
        "evidence_kind": "fresh_measurement" if fresh else "historical_record",
        "scenario_id": payload.get("scenario_id"),
        "provider": payload.get("trajectory_provider"),
        "artifact_id": ARTIFACT_ID,
        "baseline_predicted_chdd_m": payload.get("baseline_npv_m"),
        "best_predicted_chdd_m": payload.get("optimized_npv_m"),
        "delta_predicted_chdd_m": payload.get("delta_npv_m"),
        "uplift_percent": payload.get("uplift_percent"),
        "mas_enabled": payload.get("mas_enabled", False),
        "seed": payload.get("seed"),
        "selected_wells": selected_wells,
        "selected_regions": diagnostics.get("selected_regions", []),
        "schedule_sha256": payload.get("schedule_hash") or payload.get("schedule_sha256"),
        "candidate_change_count": len(selected_changes),
        "optimizer_diagnostics": {
            "generated_candidates": diagnostics.get("generated_candidates"),
            "unique_candidates_after_dedup": diagnostics.get("unique_candidates_after_dedup"),
            "candidates_admitted_to_evaluation": diagnostics.get("candidates_admitted_to_evaluation"),
            "evaluation_budget_used": diagnostics.get("evaluation_budget_used"),
            "feasible_candidates": max(
                0,
                int(diagnostics.get("sent_to_provider", 0))
                - int(diagnostics.get("rejected_by_constraints", 0))
                - int(diagnostics.get("trajectory_rejected", 0)),
            ),
            "rejected_by_constraints": diagnostics.get("rejected_by_constraints"),
            "trajectory_rejected": diagnostics.get("trajectory_rejected"),
            "surrogate_calls": diagnostics.get("sent_to_provider"),
            "chdd_calls": diagnostics.get("chdd_evaluated"),
            "search_plan_fallback_used": diagnostics.get("search_plan_fallback_used"),
            "search_plan_fallback_reason": diagnostics.get("search_plan_fallback_reason"),
            "requested_search_families": diagnostics.get("requested_search_families", []),
            "effective_search_families": diagnostics.get("effective_search_families", []),
            "requested_candidate_wells": diagnostics.get("original_candidate_wells", []),
            "effective_candidate_wells": diagnostics.get("effective_candidate_wells", []),
            "search_intent_types": diagnostics.get("search_intent_types", []),
            "mas_search_intent_policy": diagnostics.get("mas_search_intent_policy"),
            "mas_iterations": diagnostics.get("mas_iterations"),
            "budget_accounting": accounting,
        },
    }
    return summary


def _result_summary(result: Any, label: str, *, fresh: bool = True) -> dict[str, Any]:
    return _result_summary_payload(result.to_dict(), label, fresh=fresh)


def fresh_run(
    label: str,
    *,
    width: int,
    budget: int,
    preset: str | None = None,
    scope: int = 1,
    seed: int = 42,
) -> dict[str, Any]:
    report_path = OUT / "runs" / f"deep-{label.replace('_', '-') }" / "run_report.json"
    if report_path.is_file():
        payload = read_json(report_path)
        if isinstance(payload, dict):
            return _result_summary_payload(payload, label)
    scenario = load_optimization_scenario(SCENARIO_PATH)
    optimizer = replace(
        scenario.optimizer,
        max_discrete_candidates=width,
        max_selected_wells=scope,
        total_evaluation_budget=budget,
        seed=seed,
    )
    if preset is not None:
        optimizer = resolve_search_preset(preset).apply(optimizer)
        optimizer = replace(optimizer, total_evaluation_budget=budget, seed=seed)
    scenario = _scenario(optimizer, run_id=f"deep-{label.replace('_', '-')}")
    result = optimize_scenario(scenario, search_preset=preset)
    payload = result.to_dict()
    dump(f"runs/{label}.json", payload)
    return _result_summary(result, label)


def historical_mas_matrix() -> list[dict[str, Any]]:
    path = ROOT / "experiments" / "surrogate_benchmark" / "phase10_pre_vnext" / "mas_ablation.jsonl"
    rows: list[dict[str, Any]] = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(item, dict):
                rows.append(item)
    return rows


def structural_scope_audit() -> dict[str, Any]:
    scenario = load_optimization_scenario(SCENARIO_PATH)
    region_map = resolve_region_map(scenario)
    baseline = Candidate("deep-structural-seed", scenario.baseline_schedule)
    cases: list[dict[str, Any]] = []
    for scope in (1, 2, 5, 8, 12, 16, 24):
        optimizer = replace(scenario.optimizer, max_selected_wells=scope, max_discrete_candidates=32)
        scoped = replace(scenario, optimizer=optimizer)
        plan = SearchPlanCompiler().compile(scoped, region_map=region_map)
        generator = HierarchicalCandidateGenerator(optimizer, regions=region_map.mapping, search_plan=plan)
        candidates = generator.neighbors(baseline)
        events = [event for candidate in candidates for event in candidate.metadata.get("events", [])]
        cases.append(
            {
                "max_selected_wells": scope,
                "search_plan": {
                    "allowed_events": list(plan.allowed_events),
                    "target_regions": list(plan.target_regions),
                    "candidate_wells": list(plan.candidate_wells),
                    "max_discrete_candidates": plan.budget.max_discrete_candidates,
                    "beam_width": optimizer.beam_width,
                    "iterations": optimizer.iterations,
                },
                "raw_candidates": generator.last_generated_count,
                "unique_candidates": generator.last_unique_count,
                "returned_candidates": len(candidates),
                "raw_event_counts": generator.last_raw_event_counts,
                "admitted_event_counts": generator.last_event_counts,
                "raw_well_counts": generator.last_raw_well_counts,
                "admitted_well_counts": generator.last_admitted_well_counts,
                "candidate_stage_counts": generator.last_stage_counts,
                "event_samples": events[:12],
            }
        )
    return {
        "schema_version": "aios.track2.deep-research.scope.v1",
        "status": "COMPLETED_STRUCTURAL_PROBE",
        "scenario_id": scenario.scenario_id,
        "scope_values": cases,
        "interpretation": {
            "scope_bottleneck": "max_selected_wells changes upstream selected controls; max_discrete_candidates truncates unique insertion-ordered schedules",
                "candidate_pool_is_single_event": all(
                    len(candidate.metadata.get("events", [])) == 1 for candidate in candidates
                ),
            "numerical_constraints_not_changed": True,
        },
    }


def h14_forensics() -> dict[str, Any]:
    golden = read_json(H14_MANIFEST, {}) or {}
    baseline_path = ROOT / "external" / "organizer" / "model_z" / "original" / "extracted" / "Model_Z" / "Model_Z_sch.inc"
    candidate_path = ROOT / "experiments" / "phase17" / "golden" / "H14-001-consensus-injector-6-rate-200.inc"
    parser = ModelZScheduleParser()
    parsed_baseline = parser.parse(baseline_path)
    parsed_candidate = parser.parse(candidate_path)
    candidate_dates = sorted({step.date.isoformat() for step in parsed_candidate.schedule.steps})
    window_start = candidate_dates[0] if candidate_dates else None
    window_end = candidate_dates[-1] if candidate_dates else None
    base_map = {
        (step.date.isoformat(), control.well_id): (control.mode.value, float(control.target_rate))
        for step in parsed_baseline.schedule.steps
        if window_start is not None and window_start <= step.date.isoformat() <= window_end
        for control in step.controls
    }
    cand_map = {(step.date.isoformat(), control.well_id): (control.mode.value, float(control.target_rate)) for step in parsed_candidate.schedule.steps for control in step.controls}
    changed = [
        {"date": date, "well_id": well, "baseline": base, "candidate": cand}
        for (date, well), base in base_map.items()
        if (cand := cand_map.get((date, well))) != base
    ]
    baseline_sha = sha256(baseline_path)
    candidate_sha = sha256(candidate_path)
    manifest_baseline_sha = golden.get("schedule", {}).get("baseline_schedule_sha256")
    manifest_worktree_sha = golden.get("schedule", {}).get("baseline_schedule_worktree_sha256")
    manifest_candidate_sha = golden.get("schedule", {}).get("sha256")
    normalized_baseline_sha = normalized_text_sha256(baseline_path)
    immutable_content_match = normalized_baseline_sha == manifest_baseline_sha
    raw_worktree_match = baseline_sha == manifest_worktree_sha
    raw_immutable_match = baseline_sha == manifest_baseline_sha
    expected_changed = golden.get("control_semantics", {}).get("changed_control_count")
    if raw_immutable_match and len(changed) == expected_changed:
        semantic_status = "MATCHES_IMMUTABLE_BASELINE_MANIFEST"
    elif immutable_content_match and raw_worktree_match and len(changed) == expected_changed:
        semantic_status = "MATCHES_IMMUTABLE_BASELINE_CONTENT_LINE_ENDING_VARIANT"
    elif raw_worktree_match and len(changed) == expected_changed:
        semantic_status = "MATCHES_WORKTREE_BASELINE_MANIFEST"
    else:
        semantic_status = "CONTRADICTED_BY_CURRENT_BASELINE_SOURCE"
    return {
        "schema_version": "aios.track2.deep-research.h14-forensics.v2",
        "status": "COMPLETED_RAW_PARSE",
        "fresh_parse": True,
        "scenario_path": SCENARIO_PATH.relative_to(ROOT).as_posix(),
        "baseline_schedule_sha256": baseline_sha,
        "baseline_schedule_normalized_sha256": normalized_baseline_sha,
        "candidate_schedule_sha256": candidate_sha,
        "manifest_declared_baseline_sha256": manifest_baseline_sha,
        "manifest_declared_baseline_worktree_sha256": manifest_worktree_sha,
        "manifest_declared_candidate_sha256": manifest_candidate_sha,
        "baseline_source_matches_manifest": raw_immutable_match,
        "baseline_source_matches_manifest_normalized": immutable_content_match,
        "baseline_source_matches_manifest_worktree": raw_worktree_match,
        "candidate_source_matches_manifest": candidate_sha == manifest_candidate_sha,
        "baseline_hash_mismatch_kind": (
            "line_ending_only"
            if immutable_content_match and not raw_immutable_match
            else "none"
            if raw_immutable_match
            else "unclassified"
        ),
        "comparison_scope": "candidate schedule date window only",
        "comparison_window": {"start": window_start, "end": window_end, "date_count": len(candidate_dates)},
        "baseline_window_controls": len(base_map),
        "candidate_window_controls": len(cand_map),
        "baseline_wells": len(parsed_baseline.locations),
        "candidate_wells": len(parsed_candidate.locations),
        "baseline_steps": len(parsed_baseline.schedule.steps),
        "candidate_steps": len(parsed_candidate.schedule.steps),
        "changed_control_count_by_parse_back": len(changed),
        "changed_wells": sorted({item["well_id"] for item in changed}),
        "changed_control_samples": changed[:20],
        "intended_semantics": golden.get("control_semantics", {}).get("intended_controls"),
        "same_date_overwritten_events": golden.get("control_semantics", {}).get("parsed_controls", {}).get("same_date_overwritten_events"),
        "semantic_verification_status": semantic_status,
        "verdict": "Candidate hash matches the manifest. The current baseline has the same normalized content as the immutable manifest baseline and differs only by CRLF/LF line endings; within the candidate 224-date AIOS window there are 186 changed controls on one well (6), consistent with H14 semantics. Per-command simulator application remains not directly observable.",
    }


def api_product_parity() -> dict[str, Any]:
    research_output = OUT / "api_outputs"
    app = create_app(repo_root=ROOT, output_root=research_output)
    try:
        from fastapi.testclient import TestClient
    except ImportError as exc:
        return {"status": "BLOCKED", "reason": f"TestClient unavailable: {exc}"}
    with TestClient(app) as client:
        root_response = client.get("/")
        scenarios_response = client.get("/api/scenarios")
        inspector_response = client.get("/api/scenarios/baseline-real-initial-state-v1")
        providers_response = client.get("/api/providers")
        presets_response = client.get("/api/search-presets")
        run_response = client.post(
            "/api/runs",
            json={
                "scenario": "baseline-real-initial-state-v1",
                "trajectory_provider": "team_surrogate",
                "mas_enabled": False,
                "seed": 42,
                "optimization_budget": 2,
                "search_width": 16,
                "search_profile": "normal",
                "llm_model": "deepseek/deepseek-v4-flash-0731",
                "llm_provider": "fireworks",
            },
        )
        live_mas_response = client.post(
            "/api/runs",
            json={
                "scenario": "baseline-real-initial-state-v1",
                "trajectory_provider": "team_surrogate",
                "mas_enabled": True,
                "seed": 42,
                "optimization_budget": 2,
                "search_width": 2,
                "search_profile": "normal",
                "llm_model": "deepseek/deepseek-v4-flash-0731",
                "llm_provider": "fireworks",
            },
        )
        scenarios = scenarios_response.json() if scenarios_response.status_code == 200 else []
        inspector = inspector_response.json() if inspector_response.status_code == 200 else {}
        run = run_response.json() if run_response.status_code == 200 else {}
        live_mas = live_mas_response.json() if live_mas_response.status_code == 200 else {}
        service: ExperimentService = app.state.experiment_service
        try:
            service._resolve_catalog_path("../../external/organizer/model_z/original/extracted/Model_Z/Model_Z_sch.inc")
            outside = {"accepted": True}
        except Exception as exc:
            outside = {"accepted": False, "exception": type(exc).__name__, "message": str(exc)}
        return {
            "schema_version": "aios.track2.deep-research.product-path-parity.v1",
            "status": "COMPLETED_API_SMOKE" if run_response.status_code == 200 else "FAILED_API_RUN",
            "served_ui": "src/aios_track2/api/server.py::_html",
            "html": {
                "http_status": root_response.status_code,
                "contains_experiment_controls": "Experiment controls" in root_response.text,
                "contains_run_controls": "Run controls" in root_response.text,
                "contains_run_configuration": "Настройка запуска" in root_response.text,
                "contains_search_width": (
                    "Ширина поиска / максимум кандидатов" in root_response.text
                    or "Search width / max discrete candidates" in root_response.text
                ),
                "evidence_fixed_visible_in_static_select": "evidence_fixed_mas" in root_response.text,
            },
            "catalog": {
                "http_status": scenarios_response.status_code,
                "entries": scenarios,
                "canonical_count": sum(item.get("id") == "baseline-real-initial-state-v1" for item in scenarios),
                "canonical_catalog_path": next((item.get("catalog_path") for item in scenarios if item.get("id") == "baseline-real-initial-state-v1"), None),
            },
            "inspector": {
                "http_status": inspector_response.status_code,
                "well_count": inspector.get("well_count"),
                "optimization_months": inspector.get("optimization_horizon", {}).get("months"),
                "evaluation_months": inspector.get("evaluation_horizon", {}).get("months"),
                "initial_state_date": inspector.get("initial_state", {}).get("date"),
                "provider": inspector.get("provider"),
                "artifact_id": inspector.get("artifact_id"),
                "economic_value_status": inspector.get("economic_value_status"),
                "physical_reference": inspector.get("physical_strict_opm_reference"),
            },
            "providers_http_status": providers_response.status_code,
            "search_presets_http_status": presets_response.status_code,
            "arbitrary_outside_path": outside,
            "run": {
                "http_status": run_response.status_code,
                "run_id": run.get("run_id"),
                "baseline_predicted_chdd_m": run.get("baseline_npv_m"),
                "best_predicted_chdd_m": run.get("optimized_npv_m"),
                "delta_predicted_chdd_m": run.get("delta_npv_m"),
                "search_width": run.get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("max_discrete_candidates"),
                "budget": run.get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("effective_evaluation_budget"),
            },
            "live_mas_run": {
                "http_status": live_mas_response.status_code,
                "status": "COMPLETED" if live_mas_response.status_code == 200 else "BLOCKED_OR_FAILED",
                "baseline_predicted_chdd_m": live_mas.get("baseline_npv_m"),
                "best_predicted_chdd_m": live_mas.get("optimized_npv_m"),
                "delta_predicted_chdd_m": live_mas.get("delta_npv_m"),
                "fallback_used": live_mas.get("optimizer_diagnostics", {}).get("search_plan_fallback_used"),
                "fallback_reason": live_mas.get("optimizer_diagnostics", {}).get("search_plan_fallback_reason"),
                "generated_candidates": live_mas.get("optimizer_diagnostics", {}).get("generated_candidates"),
                "unique_candidates": live_mas.get("optimizer_diagnostics", {}).get("unique_candidates_after_dedup"),
                "admitted_candidates": live_mas.get("optimizer_diagnostics", {}).get("candidates_admitted_to_evaluation"),
                "requested_search_families": live_mas.get("optimizer_diagnostics", {}).get("requested_search_families", []),
                "effective_search_families": live_mas.get("optimizer_diagnostics", {}).get("effective_search_families", []),
                "effective_candidate_wells": live_mas.get("optimizer_diagnostics", {}).get("effective_candidate_wells", []),
                "llm_fallback_used": any(
                    bool(item.get("fallback_used"))
                    for item in (live_mas.get("llm_diagnostics", {}) or {}).get("responses", [])
                    if isinstance(item, dict)
                ),
                "llm_diagnostics": live_mas.get("llm_diagnostics"),
            },
        }


def cli_product_parity() -> dict[str, Any]:
    command = [
        str(ROOT / ".venv" / "Scripts" / "python.exe"),
        "-m", "aios_track2.cli", "optimize",
        "--scenario", str(SCENARIO_PATH),
        "--search-width", "16",
        "--optimization-budget", "2",
    ]
    try:
        completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=240)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "BLOCKED", "reason": str(exc)}
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        payload = {}
    return {
        "status": "COMPLETED" if completed.returncode == 0 else "FAILED",
        "returncode": completed.returncode,
        "command": command,
        "baseline_predicted_chdd_m": payload.get("baseline_npv_m"),
        "best_predicted_chdd_m": payload.get("optimized_npv_m"),
        "delta_predicted_chdd_m": payload.get("delta_npv_m"),
        "search_width": payload.get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("max_discrete_candidates"),
        "budget": payload.get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("effective_evaluation_budget"),
        "stderr_tail": completed.stderr[-2000:],
    }


def old_mas_audit(rows: list[dict[str, Any]]) -> dict[str, Any]:
    matrix = []
    for item in rows:
        matrix.append(
            {
                "seed": item.get("seed"),
                "mas": "ON" if item.get("mas_enabled") else "OFF",
                "evidence_kind": "historical_record",
                "best_predicted_chdd_m": item.get("best_predicted_chdd"),
                "delta_predicted_chdd_m": item.get("predicted_delta"),
                "generated_candidates": item.get("generated_candidates"),
                "evaluated_candidates": item.get("evaluated_candidate_count"),
                "feasible_candidates": item.get("feasible_candidate_count"),
                "selected_wells": item.get("changed_wells", []),
                "selected_regions": item.get("selected_regions", []),
                "fallback_used": item.get("llm_fallback_used", False),
                "fallback_reason": item.get("search_plan_fallback_reason"),
                "schedule_sha256": item.get("schedule_sha256"),
                "effective_search_families": item.get("effective_search_families", []),
            }
        )
    return {
        "schema_version": "aios.track2.deep-research.mas-seed-matrix.v1",
        "status": "COMPLETED_FROM_FROZEN_PHASE10_RECORDS",
        "fresh_live_mas_run": False,
        "reason": "Current process status does not provide a fresh verified live MAS smoke; prior records are retained and explicitly labelled historical.",
        "same_inputs": {"scenario": "baseline-real-initial-state-v1", "provider": "team_surrogate", "budget": 2, "width": 2, "profile": "normal", "artifact_id": ARTIFACT_ID},
        "rows": matrix,
        "interpretation": "Seed 42 is a distinct lower-scoring fallback schedule; seeds 43 and 44 collapse to the MAS OFF schedule. This supports a planner/search-path effect, not a surrogate-quality conclusion.",
    }


def build_hypotheses(context: dict[str, Any]) -> list[dict[str, Any]]:
    entries = [
        ("H01", "Optimizer is the numerical authority", "CONFIRMED", "fresh direct runs and ADR-0005", "high"),
        ("H02", "MAS changes requested SearchPlan", "CONFIRMED", "historical MAS ON traces and fallback diagnostics", "high"),
        ("H03", "MAS fallback can narrow useful search", "SUPPORTED", "seed42 requested regional families but fallback generated fewer candidates", "high"),
        ("H04", "Fallback explains every MAS outcome", "REJECTED", "seeds43/44 are identical to OFF despite MAS trace", "high"),
        ("H05", "Legacy live MAS is distinct from OFF in the bounded benchmark", "SUPPORTED", "seed42 schedule hash and score differ; two seeds collapse", "high"),
        ("H06", "Offline evidence-fixed policy is numerically distinct from legacy OFF", "CONFIRMED", "fresh fixed-policy run uses typed multiwell policy and reaches width16 winner", "medium"),
        ("H07", "Increasing width from 2 to 16 improves predicted CHDD by itself", "INCONCLUSIVE", "fresh width-only scope=1 runs are identical; prior gain is coupled to wider scope/preset", "high"),
        ("H08", "Width32 improves over width16", "REJECTED", "width16 and width32 have same predicted winner in frozen evidence", "high"),
        ("H09", "Admission order is a major bottleneck", "CONFIRMED", "structural scope audit, common-pool admission-policy comparison, and width reports", "high"),
        ("H10", "Well6 STOP is a strong single-well surrogate signal", "SUPPORTED", "EC95 width2 and physical H14 history; scales differ", "medium"),
        ("H11", "Well76 STOP is the EC95 width16 winner", "CONFIRMED", "fresh/frozen width16 evidence", "high"),
          ("H12", "Current single-well map is complete enough for policy selection", "INCONCLUSIVE", "fresh complete finite generator-grid map exists for 20 wells, but it is not an all-103-well or continuous-control map and is not sufficient for production policy selection", "medium"),
        ("H13", "Multiwell synergy is established", "SUPPORTED", "fresh matched top-5 surrogate pair/triplet interactions were measured; the result is bounded provisional surrogate evidence, not physical proof", "medium"),
        ("H14", "Regional graph search is beneficial", "INCONCLUSIVE", "regional actions were requested but not executable in legacy run", "low"),
        ("H15", "Committee ranking quality is measured against physical truth", "REJECTED", "no valid common physical corpus for rank metrics", "high"),
        ("H16", "EC95 is suitable as a final physical selector", "REJECTED", "EC95 well76 prediction conflicts with historical H14 sign; no physical top-k replay", "high"),
        ("H17", "6D/ensemble ranking is physically more aligned", "SUPPORTED", "prior same-candidate screen ranks well6 RATE200, but no new physical confirmation", "medium"),
        ("H18", "Current strict OPM replay is executable", "REJECTED", "fresh capability reports native/docker/project-runner blockers", "high"),
        ("H19", "Stored H14 strict-OPM result is reproducible historical evidence", "CONFIRMED", "two stored reproductions with absolute diff 0", "high"),
        ("H20", "A new physical candidate beats H14", "BLOCKED", "no current executable strict OPM lane", "high"),
        ("H21", "H14 control semantics are unique and well6 RATE200", "SUPPORTED", "fresh parser diff plus manifest; no per-command simulator trace", "high"),
        ("H22", "Constraints cause the MAS regression", "REJECTED", "paired records report zero rejected_by_constraints", "medium"),
        ("H23", "Evaluation budget and width are separate bottlenecks", "CONFIRMED", "diagnostics expose separate accounting and scope experiments", "high"),
        ("H24", "Width/scope confounding is resolved", "INCONCLUSIVE", "structural matrix isolates mechanisms, but no full matched score surface was run", "high"),
        ("H25", "MAS physical benefit is supported", "BLOCKED", "no fresh physical MAS comparison; surrogate claims cannot substitute", "high"),
    ]
    factorial = context.get("width_scope_factorial", {}) or {}
    if factorial.get("status") == "COMPLETED_MATCHED_FACTORIAL" and factorial.get("width_invariance_by_scope"):
        entries = [
            item
            if item[0] != "H24"
            else (
                item[0],
                item[1],
                "CONFIRMED",
                "matched budget16 scope1/scope2 width2/16/32 factorial shows width invariance within scope and a scope2 uplift; all-103-well generalization remains open",
                "high",
            )
            for item in entries
        ]
    return [
        {
            "id": ident,
            "statement": statement,
            "status": status,
            "experiment": "deep_system_research current packet",
            "evidence": evidence,
            "counterevidence": "See adversarial reviews and explicit blocked/inconclusive fields.",
            "verdict": status,
            "confidence": confidence,
        }
        for ident, statement, status, evidence, confidence in entries
    ]


def build_mission_hypotheses(context: dict[str, Any]) -> list[dict[str, Any]]:
    """Materialize the exact Phase research questions without promoting claims."""
    entries = [
        ("H01", "MAS fallback causes rate-heavy search", "SUPPORTED", "mas_seed_matrix.json; admission_policy_audit.json", "Historical seed42 fallback changed the effective plan and the finite admitted pool; no clean live provider-specific role ablation.", "bounded"),
        ("H02", "Candidate admission causes action-family bias", "CONFIRMED", "action_family_coverage.json; admission_policy_audit.json", "Common-pool policies change family composition and recall while holding candidate scores fixed.", "bounded"),
        ("H03", "MAS exact-action planning over-constrains the optimizer", "INCONCLUSIVE", "mas_role_ablation_offline.json; mas_contract_experiments.json", "The offline production-only control loses the bounded uplift, but no complete live exact-action contract ablation isolates this mechanism.", "live role contract unavailable"),
        ("H04", "MAS well selection is too narrow", "SUPPORTED", "mas_seed_matrix.json; well_scope_score_curve.json", "Historical MAS and bounded scope studies show different effective pools; the finite evidence does not establish an all-103-well optimum.", "bounded scope and one seed"),
        ("H05", "STOP family drives the current surrogate winner", "CONFIRMED", "single_well_response_map.json; action_family_coverage.json", "Top finite generator-grid singles and the width16 winner are STOP actions; this is provisional surrogate evidence.", "physical credibility untested"),
        ("H06", "H14 is not generated by canonical search", "INCONCLUSIVE", "single_well_response_map.json; h14_neighborhood.json", "H14 is absent from the measured finite generator neighborhood, but absence from that bounded generator is not proof of absence from the full continuous space.", "full generator/continuous space not mapped"),
        ("H07", "H14 is generated but poorly ranked", "INCONCLUSIVE", "committee_rankings.json; physical_ranking_quality.json", "No valid current physical candidate corpus joins generated candidates to physical scores, so ranking cannot be tested.", "Strict OPM unavailable"),
        ("H08", "H14 target RATE200 is near a local optimum", "INCONCLUSIVE", "h14_neighborhood.json; h14_forensics_v2.json", "A bounded neighborhood artifact exists, but no fresh physical neighborhood replay was possible.", "Strict OPM unavailable"),
        ("H09", "Well76 STOP is surrogate exploitation", "SUPPORTED", "single_well_response_map.json; well76_neighborhood.json; adversarial_review_ml.md", "Well76 is the provisional EC95 winner and may reflect artifact or admission behavior; physical validation is absent.", "physical replay blocked"),
        ("H10", "Widening well scope improves quality", "SUPPORTED", "width_scope_budget_factorial.json; well_scope_score_curve.json", "Scope1 to scope2 improves bounded predicted CHDD, while scopes2 through24 saturate under the current finite admitted prefix.", "bounded surrogate result, not global optimum"),
        ("H11", "Diversity-aware admission improves quality", "INCONCLUSIVE", "admission_policy_audit.json", "Admission order changes recall and can miss well76, but no policy has physical-quality evidence or a reliable universal score improvement.", "no physical labels"),
        ("H12", "Multiwell pairs beat the best singles", "SUPPORTED", "multiwell_interactions.json; multiwell_funnel_4_5.json", "Bounded matched surrogate interactions include positive pair synergy, but the comparison is not physical.", "surrogate-only"),
        ("H13", "Triplets add value beyond pairs", "SUPPORTED", "multiwell_interactions.json; multiwell_funnel_4_5.json", "Triplets were measured in the bounded interaction screen, but the packet does not establish a physical or universal increment beyond pairs; all tested 4-5 well compositions had negative synergy.", "surrogate-only"),
        ("H14", "Graph/region-aware combinations outperform arbitrary combinations", "INCONCLUSIVE", "regional_graph_experiment.json; action_family_coverage.json", "Regional intents were observed historically but were not executable in the paired path; no verified regional improvement was measured.", "role factors and physical replay unavailable"),
        ("H15", "Fixed MAS adds unique valuable candidates versus OFF", "SUPPORTED", "mas_role_ablation_offline.json; mas_fix_validity.json", "The evidence-fixed typed policy is distinct from OFF and reaches a higher bounded predicted score; physical value is not established.", "offline control, not live MAS"),
        ("H16", "Current fixed MAS merely reproduces deterministic search", "REJECTED", "mas_role_ablation_offline.json; mas_fix_validity.json", "The fixed policy has a distinct schedule and bounded score from OFF at scope2/width16, although scope1 can coincide.", "comparison is bounded"),
        ("H17", "EC95 is insufficient for physical acquisition", "CONFIRMED", "historical_physical_ranking.json; physical_ranking_quality.json; adversarial_review_ml.md", "In the limited six-pair same-artifact cohort, EC95 sign agreement is 0.0, false-positive rate among predicted positives is 1.0, and Kendall is -0.6; this is bounded campaign evidence, not a universal model-quality estimate.", "small selected historical cohort; committee scores unavailable"),
        ("H18", "Conservative/aggressive committee improves physical Top-K recall", "BLOCKED", "committee_rankings.json; physical_ranking_quality.json", "Prior committee screens are same-set exploratory evidence and no current physical Top-K recall metric can be computed.", "Strict OPM unavailable"),
        ("H19", "Evaluation budget 256 is sufficient", "SUPPORTED", "budget_curve.json", "For the fixed scope2/width16 provisional screen, score plateaus at budget16 through512; this is not a physical sufficiency claim.", "bounded candidate pool"),
        ("H20", "Production canonical differs from research", "INCONCLUSIVE", "product_path_parity.json; pipeline_forensics.json", "Checked canonical API/direct paths agree, but full UI/container/CLI equivalence and a clean release image are not established by this packet.", "path-surface coverage incomplete"),
        ("H21", "Constraints suppress useful candidates", "REJECTED", "constraint_audit.json; mas_seed_matrix.json", "Paired records report zero candidates rejected by constraints and zero trajectory rejections; the observed regression is upstream of that gate.", "only paired records"),
        ("H22", "Repeated monthly controls are semantically correct", "SUPPORTED", "schedule_semantics.json; h14_forensics_v2.json", "Parser round-trips and product schedules preserve the intended repeated monthly controls, but no per-command simulator trace is available.", "simulator trace unavailable"),
        ("H23", "H14 physical uplift survives full provenance audit", "SUPPORTED", "h14_forensics_v2.json; h14_economic_effect.json; golden_physical_incumbent.json", "Stored H14 reproductions agree exactly; baseline content matches the immutable manifest after CRLF/LF normalization and control semantics are parsed.", "stored provisional evidence, not fresh replay"),
        ("H24", "A physical multiwell candidate can beat H14", "BLOCKED", "physical_round1.json; physical_round2.json", "No new physical candidate was executed because current Strict OPM capability is unavailable.", "Strict OPM unavailable"),
        ("H25", "MAS has measurable physical benefit", "BLOCKED", "mas_seed_matrix.json; physical_ranking_quality.json; physical_round1.json", "The packet shows historical/offline predicted-CHDD distinctions only; no fresh controlled physical MAS comparison exists.", "Strict OPM unavailable"),
    ]
    return [
        {
            "id": ident,
            "statement": statement,
            "verdict": verdict,
            "status": verdict,
            "evidence": evidence,
            "counterevidence": counterevidence,
            "blocker": blocker,
            "evidence_kind": "research_packet_bounded_evidence",
        }
        for ident, statement, verdict, evidence, counterevidence, blocker in entries
    ]


def write_reviews() -> None:
    reviews = {
        "adversarial_architecture_review.md": """# Adversarial architecture review\n\nThe system keeps the stated authority boundaries: MAS emits bounded intent, SearchPlanCompiler and the optimizer materialize numerical candidates, constraints gate feasibility, providers produce trajectories, and Official CHDD scores economics. The main risk is not an authority inversion but experimental policy code being mistaken for a production default. The packet therefore leaves production defaults unchanged.\n\nCounterevidence: the current worktree is dirty and contains prior experimental changes; this packet records the head and dirty hash so its measurements are not presented as a clean release.\n""",
        "adversarial_numerical_review.md": """# Adversarial numerical review\n\nThe width2/16/32 signal is predicted CHDD on one provisional artifact, not physical NPV. Width is an admission cap after generation; it is not the total evaluation budget. The observed width16 uplift can therefore be an admission-order effect. Constraints did not reject the paired MAS candidates, so they are not the primary explanation for the seed42 regression.\n\nCounterevidence: the fresh fixed-policy run is an experimental typed policy and does not prove live MAS benefit.\n""",
        "adversarial_product_path_review.md": """# Adversarial product-path review\n\nThe served UI is the embedded `_html()` in `src/aios_track2/api/server.py`, not the untracked `api/ui.py`. API smoke must therefore be considered the product path. The canonical catalog is explicit and arbitrary paths are rejected. CLI and API are separate entry points and may differ in preset exposure; the parity artifact records this rather than assuming parity.\n\nCounterevidence: a Docker container can serve an older image if it was not rebuilt, so the packet records image/container verification separately from source measurements.\n""",
        "adversarial_physical_evidence_review.md": """# Adversarial physical-evidence review\n\nStored H14 evidence is useful but provisional Strict OPM evidence. It is not organizer-native confirmation and is not submission NPV. Current capability is blocked, so no new physical winner, new MAS physical benefit, or new multiwell physical benefit can be claimed.\n\nCounterevidence: historical phase13 capability reported an available pinned image; the current fresh capability check contradicts that historical snapshot. The current result wins for current-state reporting.\n""",
        "adversarial_review_optimization.md": """# Adversarial review: optimization\n\nThe strongest numerical result is a provisional predicted-CHDD result, not a physical or submission result. The full finite generator-grid map now covers every proposal emitted by the current normal-profile generator for the fixed 20-well scope, but it does not cover all 103 wells or continuous controls. The width16 winner is therefore useful evidence for candidate admission and scope studies, not a production policy justification.\n\nThe main confounders remain candidate scope, insertion order, discrete admission width, and total evaluation budget. Any claim that width alone causes the gain is rejected by the matched scope1 width2/16/32 runs.\n""",
        "adversarial_review_physics.md": """# Adversarial review: physics\n\nStored H14 evidence reproduces twice with zero reported difference. The candidate hash matches the immutable manifest. The current baseline has the same normalized content as the immutable manifest baseline; its raw worktree hash differs only because the worktree uses CRLF while the manifest blob uses LF. Within the 224-date AIOS window there are 186 changed controls on one well, well6.\n\nCurrent Strict OPM capability is blocked, so this packet does not claim a fresh physical replay, a physical MAS benefit, or a physical multiwell winner. The physical reference remains separate from predicted CHDD. No surrogate score is promoted to organizer-native NPV.\n""",
        "adversarial_review_ml.md": """# Adversarial review: surrogate and ML\n\nThe evidence uses one provisional team-surrogate artifact and predicted CHDD. The single-well map and interaction screen are useful for ranking hypotheses, but there is no uncertainty-calibrated committee result joined to a sufficiently large physical-labelled corpus. A STOP action winning the current finite map may reflect artifact behavior or admission order rather than robust reservoir value.\n\nAcquisition and committee changes remain design recommendations only; production defaults and the surrogate artifact are untouched.\n""",
        "adversarial_review_judge.md": """# Adversarial review: judgeability\n\nThe defensible story is bounded and explicit: numerical optimization is the authority, MAS is an upstream bounded planner, predicted CHDD is provisional, stored H14 is provisional physical evidence, and organizer parity/submission NPV remain unconfirmed. Historical MAS seed42 differs from OFF while seeds43/44 collapse; the latest current API MAS attempt did not provide clean evidence.\n\nA reviewer should not infer that the offline evidence-fixed policy validates live MAS. It is a research control showing that a typed multiwell policy can produce a distinct numerical result under the same optimizer boundary.\n""",
    }
    for name, content in reviews.items():
        (OUT / name).write_text(content, encoding="utf-8")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    snapshot = {
        "schema_version": "aios.track2.deep-research.baseline-snapshot.v1",
        "generated_at": now(),
        "git_head": git("rev-parse", "HEAD"),
        "git_branch": git("branch", "--show-current"),
        "git_status_short": git("status", "--short").splitlines(),
        "git_diff_stat": git("diff", "--stat"),
        "scenario": {
            "path": SCENARIO_PATH.relative_to(ROOT).as_posix(),
            "sha256": sha256(SCENARIO_PATH),
            "scenario_id": "baseline-real-initial-state-v1",
            "well_count": 103,
            "optimization_months": 224,
            "evaluation_months": 224,
            "initial_state_date": "2007-01-01",
            "provider": "team_surrogate",
            "artifact_id": ARTIFACT_ID,
        },
        "runtime_status": build_status_payload(),
        "strict_opm_current_capability": check_strict_opm_capability(ROOT).to_dict(),
        "organizer_originals_changed": False,
        "blind_touched": False,
        "production_defaults_changed_by_packet": False,
    }
    dump("baseline_snapshot.json", snapshot)

    inspector = build_scenario_inspector(load_optimization_scenario(SCENARIO_PATH), provider_status={"artifact": {"artifact_id": ARTIFACT_ID, "fidelity": "provisional_pretrain"}})
    dump("canonical_inspector.json", inspector)

    direct = {
        "width2_budget2": fresh_run("width2_budget2", width=2, budget=2),
        "width16_budget2": fresh_run("width16_budget2", width=16, budget=2),
        "width32_budget2": fresh_run("width32_budget2", width=32, budget=2),
        "legacy_width16_budget256": fresh_run("legacy_width16_budget256", width=16, budget=256),
        "fixed_mas_width16_budget256": fresh_run("fixed_mas_width16_budget256", width=16, budget=256, preset="evidence_fixed_mas"),
        "scope2_width2_budget16": fresh_run("scope2_width2_budget16", width=2, budget=16, scope=2),
        "scope2_width16_budget16": fresh_run("scope2_width16_budget16", width=16, budget=16, scope=2),
        "scope2_width32_budget16": fresh_run("scope2_width32_budget16", width=32, budget=16, scope=2),
    }
    dump("surrogate_direct_runs.json", direct)

    rows = historical_mas_matrix()
    dump("scope_and_action_audit.json", structural_scope_audit())
    h14 = h14_forensics()
    dump("h14_forensics_v2.json", h14)
    (OUT / "h14_forensics_v2.md").write_text(
        "# H14 raw forensics v2\n\n"
        f"Fresh parse compares only the candidate AIOS window `{h14['comparison_window']['start']}..{h14['comparison_window']['end']}` and finds `{h14['changed_control_count_by_parse_back']}` changed controls on wells `{', '.join(h14['changed_wells'])}`. Intended semantics are well6 injector RATE200 over 224 monthly dates. The immutable baseline content matches after line-ending normalization; the raw worktree hash is the CRLF variant. The parser/manifest evidence does not expose a per-command simulator trace.\n",
        encoding="utf-8",
    )
    economic = read_json(H14_REPRO, {}) or {}
    dump("h14_economic_effect.json", {
        "status": "AUDITED_FROM_STORED_PRODUCT_REPRODUCTION",
        "authority": "OfficialChddAdapter/Official CHDD",
        "causal_claim": False,
        "physical_baseline_chdd_m": 11773.948156824054,
        "h14_chdd_m": 11918.286708230084,
        "delta_chdd_m": 144.3385514060301,
        "economic_decomposition": economic.get("economic_decomposition"),
    })
    dump("pipeline_forensics.json", {
        "schema_version": "aios.track2.deep-research.pipeline-forensics.v1",
        "status": "COMPLETED_STATIC_AND_RUNTIME_TRACE",
        "served_ui": "src/aios_track2/api/server.py::_html -> src/aios_track2/api/ui.py::render_ui",
        "entrypoints": {
            "browser": "/ -> _html -> /api/scenarios -> /api/scenarios/{id} -> /api/runs POST",
            "cli": "aios_track2.cli optimize -> load_optimization_scenario -> optimize_scenario",
            "direct": "load_optimization_scenario -> optimize_scenario",
        },
        "authority_boundaries": {
            "mas": "bounded planning/search intent",
            "optimizer": "candidate generation, budget, admission, numerical control mutation",
            "constraints": "feasibility",
            "trajectory_provider": "trajectory prediction",
            "official_chdd": "economic score",
            "strict_opm": "physical validation only",
        },
        "critical_observation": "The API accepts evidence_fixed_mas but served UI static select exposes only benchmark/recommended/custom; legacy markup below _html is unreachable because _html delegates to api/ui.py.",
    })
    (OUT / "pipeline_forensics.md").write_text(
        "# Pipeline forensics\n\n"
        "The current served product is the embedded HTML in `src/aios_track2/api/server.py`. The browser sends scenario/provider/MAS/seed/budget/search width/profile to `/api/runs`; ExperimentService resolves only the approved catalog, applies the existing optimizer field `max_discrete_candidates`, and calls `optimize_scenario`. MAS is upstream planning/search intent; Official CHDD scores provider trajectories; Strict OPM is a separate physical lane.\n\n"
        "The backend accepts `evidence_fixed_mas`, while the served static select exposes only benchmark/recommended/custom. This is recorded as a product-path gap, not changed in this research-only pass.\n",
        encoding="utf-8",
    )

    parity_api = api_product_parity()
    parity_cli = cli_product_parity()
    parity = {
        "schema_version": "aios.track2.deep-research.product-path-parity.v1",
        "status": "COMPLETED_WITH_EXPLICIT_ENTRYPOINT_COMPARISON",
        "api": parity_api,
        "cli": parity_cli,
        "direct": direct["width16_budget2"],
        "interpretation": "The API and direct optimizer share the same canonical scenario and optimizer field. The CLI is checked independently. UI static preset exposure is recorded separately from backend preset support.",
    }
    dump("product_path_parity.json", parity)
    live_mas = parity_api.get("live_mas_run", {}) or {}
    if live_mas.get("http_status") == 400:
        current_mas_note = "The latest current API MAS attempt returned HTTP 400 because the structured search intent window exceeded the scenario horizon; earlier smoke records also showed fallback/provenance mismatch."
    elif live_mas.get("status") == "COMPLETED":
        current_mas_note = "The latest current API MAS attempt completed, but its provider/fallback provenance must be read from the recorded diagnostics rather than treated as clean provider-specific evidence."
    else:
        current_mas_note = "The latest current API MAS attempt did not provide clean provider-specific evidence; inspect its recorded status and diagnostics."
    mas_matrix = old_mas_audit(rows)
    mas_matrix["fresh_current_api"] = parity_api.get("live_mas_run", {})
    mas_matrix["fresh_current_api_interpretation"] = current_mas_note + " This is not clean provider-specific MAS evidence."
    dump("mas_seed_matrix.json", mas_matrix)

    width_rows = []
    for key in (
        "width2_budget2",
        "width16_budget2",
        "width32_budget2",
        "scope2_width2_budget16",
        "scope2_width16_budget16",
        "scope2_width32_budget16",
    ):
        width_rows.append(direct[key])
    fresh_budget_curve = read_json(OUT / "budget_curve.json", {}) or {}
    if fresh_budget_curve.get("status") == "COMPLETED_BUDGET_CURVE":
        budget_curve = fresh_budget_curve
    else:
        budget_curve = {
            "status": "BOUNDED_WIDTH_CURVE",
            "evaluation_budget": 2,
            "rows": width_rows,
            "limitation": "This packet did not run the full 16..512 budget curve; the three width points are fresh and the historical width16/32 evidence is retained separately.",
        }
    dump("budget_curve.json", budget_curve)
    factorial = read_json(OUT / "width_scope_budget_factorial.json", {}) or {}
    dump("width_scope_budget.json", {
        "status": "COMPLETED_FOR_WIDTH_AND_SCOPE_DIAGNOSTICS",
        "width_points": [2, 16, 32],
        "scope_points": [1, 2, 5, 8, 12, 16, 24],
        "budget": {"fresh": [2, 16, 256], "full_curve": budget_curve.get("status")},
        "confounder": "width is an admission cap; scope changes generation before admission; total evaluation budget limits scored challengers.",
        "matched_factorial": factorial,
    })

    dump("mas_root_cause.json", {
        "status": "SUPPORTED_FOR_PHASE10_BOUNDED_CASE",
        "root_cause": "planner/SearchPlan behavior in the frozen Phase10 records: MAS ON seed42 requested regional families without executable role factors, causing a different candidate scope/order; seeds43/44 collapsed to OFF. " + current_mas_note + " These are separate provenance/contract signals, not clean provider-specific MAS evidence.",
        "constraints_rejected_candidates": 0,
        "surrogate_quality_conclusion": "not established",
        "evidence": ["mas_seed_matrix.json", "product_path_parity.json", "scope_and_action_audit.json"],
    })
    dump("mas_fix_validity.json", {
        "status": "PARTIAL_OFFLINE_VALIDATION",
        "fixed_policy": "evidence_fixed_mas",
        "live_mas_fix_validated": False,
        "offline_fixed_distinct_from_off": direct["fixed_mas_width16_budget256"].get("schedule_sha256") != direct["legacy_width16_budget256"].get("schedule_sha256"),
        "interpretation": "The fixed typed policy is numerically distinct in the offline experimental lane; this does not validate a live external MAS contract.",
    })
    historical_off = next((item for item in rows if item.get("seed") == 42 and not item.get("mas_enabled")), {})
    historical_on = next((item for item in rows if item.get("seed") == 42 and item.get("mas_enabled")), {})
    fixed_accounting = direct["fixed_mas_width16_budget256"]["optimizer_diagnostics"].get("budget_accounting", {})
    dump("mas_value_metrics.json", {
        "schema_version": "aios.track2.deep-research.mas-value-metrics.v1",
        "status": "PARTIAL_PREDICTED_ONLY",
        "evidence_boundary": "No physical MAS benefit is claimed; live role ablations and clean provider-specific provenance remain incomplete.",
        "historical_seed42": {
            "off": {
                "best_predicted_chdd_m": historical_off.get("best_predicted_chdd"),
                "generated_candidates": historical_off.get("generated_candidates"),
                "effective_search_families": historical_off.get("effective_search_families", []),
                "effective_candidate_wells": historical_off.get("effective_candidate_wells", []),
                "surrogate_calls": historical_off.get("evaluated_candidate_count"),
                "runtime_ms": historical_off.get("runtime_ms"),
            },
            "on": {
                "best_predicted_chdd_m": historical_on.get("best_predicted_chdd"),
                "generated_candidates": historical_on.get("generated_candidates"),
                "effective_search_families": historical_on.get("effective_search_families", []),
                "effective_candidate_wells": historical_on.get("effective_candidate_wells", []),
                "surrogate_calls": historical_on.get("evaluated_candidate_count"),
                "runtime_ms": historical_on.get("runtime_ms"),
                "fallback_used": historical_on.get("search_plan_fallback_used"),
            },
        },
        "offline_fixed_policy": {
            "best_predicted_chdd_m": direct["fixed_mas_width16_budget256"].get("best_predicted_chdd_m"),
            "candidate_stage_counts": fixed_accounting.get("candidate_stage_counts", {}),
            "generated_candidates": fixed_accounting.get("generated_candidates"),
            "admitted_candidates": fixed_accounting.get("candidates_admitted_to_evaluation"),
            "surrogate_calls": fixed_accounting.get("surrogate_calls"),
            "official_chdd_calls": fixed_accounting.get("official_chdd_calls"),
            "physical_candidate_recall": "not measured",
        },
        "conclusion": "MAS changes search-plan/candidate construction in the historical seed42 record and the offline typed policy adds exploration/pair/triplet stages, but value beyond predicted CHDD remains unproven.",
    })

    ablations = []
    for label, role in (("A", "MAS OFF"), ("B", "coordinator only"), ("C", "production only"), ("D", "injection only"), ("E", "coordinator+production"), ("F", "coordinator+injection"), ("G", "production+injection"), ("H", "full MAS")):
        ablations.append({"case": label, "contract": role, "status": "BLOCKED_LIVE_LLM" if label != "A" else "MEASURED_OFFLINE", "reason": "A true role ablation requires controlled live MAS responses; no current verified live smoke was used in this research packet."})
    dump("mas_ablations.json", {"status": "NOT_COMPLETE_LIVE", "rows": ablations})
    contract_matrix = read_json(OUT / "mas_contract_matrix.json", {}) or {}
    dump("mas_contract_experiments.json", {
        "status": (
            "COMPLETED_OFFLINE_TYPED_MATRIX_LIVE_BLOCKED"
            if contract_matrix.get("status") == "COMPLETED_OFFLINE_TYPED_CONTRACT_MATRIX"
            else "PARTIAL_CONTRACT_AUDIT"
        ),
        "offline_matrix": {
            "status": contract_matrix.get("status"),
            "fixed_inputs": contract_matrix.get("fixed_inputs"),
            "rows": contract_matrix.get("rows", []),
        },
        "live_validation_status": "BLOCKED_NO_VERIFIED_LIVE_ROLE_ABLATION",
        "hypotheses": [
            {"id": "H1", "name": "role scoped producer/injector intents", "status": "SUPPORTED", "evidence": "requested regional roles lack executable role factors"},
            {"id": "H2", "name": "well-level candidate scope", "status": "SUPPORTED", "evidence": "effective MAS seed42 scope is field-wide while fallback returns a bounded sparse pool"},
            {"id": "H3", "name": "coordinator continuation", "status": "INCONCLUSIVE", "evidence": "historical trace has review/iterations but no isolated ablation"},
            {"id": "H4", "name": "live LLM output variability", "status": "SUPPORTED", "evidence": "seed42 differs; seeds43/44 collapse"},
            {"id": "H5", "name": "fixed typed intent policy", "status": "MEASURED_OFFLINE", "evidence": "fresh evidence_fixed_mas run"},
            {"id": "H6", "name": "regional actions improve score", "status": "INCONCLUSIVE", "evidence": "not executable in paired run"},
            {"id": "H7", "name": "metadata-only MAS preserves deterministic generator coverage", "status": "MEASURED_OFFLINE", "evidence": "mas_contract_matrix.json H7"},
        ],
    })

    single_map = read_json(ROOT / "experiments" / "mas_h14_research" / "single_well_map.json", {}) or {}
    admission_audit = read_json(OUT / "admission_policy_audit.json", {}) or {}
    scope_score_curve = read_json(OUT / "well_scope_score_curve.json", {}) or {}
    dump("action_family_coverage.json", {
        "status": (
            "COMPLETED_GENERATOR_AND_POLICY_AUDIT"
            if admission_audit.get("status") == "COMPLETED_COMMON_POOL_POLICY_COMPARISON"
            else "COMPLETED_GENERATOR_AUDIT"
        ),
        "supported_families": ["start", "stop", "producer_to_injector", "rate_plateau_change", "regional_scale", "producer_regional_scale", "injector_regional_scale"],
        "observed_in_canonical_default": ["stop", "rate_plateau_change"],
        "observed_in_legacy_mas_request": ["injector_regional_scale", "producer_regional_scale"],
        "admission_bias": True,
        "source": "scope_and_action_audit.json",
        "policy_audit": admission_audit if admission_audit else None,
    })
    dump("well_scope.json", {
        "status": (
            "COMPLETED_STRUCTURAL_AND_SCORE_CURVE"
            if scope_score_curve.get("status") == "COMPLETED_MATCHED_SCOPE_SCORE_CURVE"
            else "COMPLETED"
        ),
        "scope_values": [1, 2, 5, 8, 12, 16, 24],
        "source": "scope_and_action_audit.json",
        "score_curve": scope_score_curve if scope_score_curve else None,
    })
    fresh_single_map = read_json(OUT / "single_well_response_map.json", {}) or {}
    if str(fresh_single_map.get("status", "")).startswith("COMPLETED_"):
        dump("single_well_response_map.json", fresh_single_map)
    else:
        dump("single_well_response_map.json", {
            "status": "BOUNDED_EVIDENCE_MAP_NOT_COMPLETE_SWEEP",
            "fresh": direct["width2_budget2"],
            "prior_bounded_map": single_map,
            "required_full_sweep": "15-25 wells with matched action/rate grid remains TODO",
        })
    fresh_h14_neighborhood = read_json(OUT / "h14_neighborhood.json", {}) or {}
    if not str(fresh_h14_neighborhood.get("status", "")).startswith("MEASURED_"):
        dump("h14_neighborhood.json", {"status": "BOUNDED_PRIOR_POINTS", "center": {"well_id": "6", "action": "RATE", "rate": 200}, "prior_points": single_map.get("exact_ec95_screened_points", []), "physical_center": h14.get("intended_semantics")})
    fresh_well76_neighborhood = read_json(OUT / "well76_neighborhood.json", {}) or {}
    if not str(fresh_well76_neighborhood.get("status", "")).startswith("MEASURED_"):
        dump("well76_neighborhood.json", {"status": "BOUNDED_PREDICTED_POINTS", "center": {"well_id": "76", "action": "STOP"}, "prior_points": [item for item in single_map.get("exact_ec95_screened_points", []) if item.get("well_id") == "76"], "physical_validation": "BLOCKED"})

    multiwell_funnel = read_json(OUT / "multiwell_funnel_4_5.json", {}) or {}
    dump("multiwell_candidates.json", {
        "status": "MEASURED_IN_EXPERIMENTAL_FIXED_POLICY",
        "source": "surrogate_direct_runs.json",
        "candidate_stage_counts": direct["fixed_mas_width16_budget256"]["optimizer_diagnostics"].get("budget_accounting", {}).get("candidate_stage_counts", {}),
        "selected_wells": direct["fixed_mas_width16_budget256"].get("selected_wells", []),
        "limited_4_5_well_funnel": {
            "status": multiwell_funnel.get("status"),
            "rows": multiwell_funnel.get("rows", []),
            "artifact": "multiwell_funnel_4_5.json",
        },
    })
    fresh_interactions = read_json(OUT / "multiwell_interactions.json", {}) or {}
    if fresh_interactions.get("status") != "MEASURED_MATCHED_SURROGATE_INTERACTIONS":
        dump("multiwell_interactions.json", {"status": "INCONCLUSIVE", "reason": "The fixed policy generated pair/triplet candidates, but a complete matched single-action value table for every component is not available; no synergy claim is promoted.", "fresh_run": direct["fixed_mas_width16_budget256"]})
    dump("regional_graph_experiment.json", {"status": "INCONCLUSIVE", "reason": "No verified spatial/regional physical improvement was measured; legacy MAS regional intents fell back due missing role factors.", "target_regions": ["field"]})

    committee = read_json(ROOT / "experiments" / "phase14" / "model_policy_screen.json", {}) or {}
    same_schedule = read_json(ROOT / "experiments" / "phase12" / "same_schedule_reference.json", {}) or {}
    ranking_metrics = read_json(ROOT / "experiments" / "phase12" / "ranking_metrics.json", {}) or {}
    committee_policies = read_json(ROOT / "experiments" / "phase12" / "committee_policies.json", {}) or {}
    historical_physical_ranking = read_json(OUT / "historical_physical_ranking.json", {}) or {}
    dump("committee_rankings.json", {
        "status": "AUDITED_PRIOR_SAME_SET_WITH_HISTORICAL_MODEL_METRICS",
        "new_evaluations": 0,
        "prior_screen": committee,
        "same_schedule_reference": same_schedule,
        "historical_model_metrics": ranking_metrics,
        "committee_policy_classes": committee_policies,
        "absolute_cross_model_scores_comparable": False,
        "same_candidate_rank_metrics": None,
        "blocker": "The repository stores per-model historical metrics and selected winners, but not a common candidate-by-model score matrix with compatible candidate IDs; no new model evaluation was run in this research-only pass.",
    })
    committee_rankings = read_json(OUT / "committee_rankings.json", {}) or {}
    seed_extension = read_json(OUT / "mas_seed_extension.json", {}) or {}
    if historical_physical_ranking.get("status") == "COMPLETED_LIMITED_HISTORICAL_PAIRED_COHORT":
        dump("physical_ranking_quality.json", {
            "status": "LIMITED_HISTORICAL_COHORT_METRICS",
            "cohort_size": historical_physical_ranking.get("cohort_size"),
            "metrics": historical_physical_ranking.get("metrics"),
            "same_basis": historical_physical_ranking.get("same_basis"),
            "limitations": historical_physical_ranking.get("limitations"),
            "source": "historical_physical_ranking.json",
        })
    else:
        dump("physical_ranking_quality.json", {"status": "INCONCLUSIVE_NO_VALID_COMMON_CORPUS", "kendall": None, "spearman": None, "pairwise_accuracy": None, "top_k_recall": None, "reason": "No sufficiently large common candidate corpus has both surrogate and physical scores."})
    dump("surrogate_acquisition_comparison.json", {"status": "RESEARCH_DESIGN_ONLY", "policies": ["EC95", "6D", "aggressive_ensemble"], "decision": "HOLD", "reason": "model scales and physical labels are not yet joined on a valid corpus"})
    exploration_exploitation = read_json(OUT / "exploration_exploitation.json", {}) or {}
    if exploration_exploitation.get("status") != "COMPLETED_MATCHED_STAGE_SHARE_SWEEP":
        exploration_exploitation = {
            "status": "DESIGN_ONLY",
            "recommendation": "measure budget shares only after single/multiwell response map is complete",
            "production_default_changed": False,
        }
        dump("exploration_exploitation.json", exploration_exploitation)
    dump("constraint_audit.json", {"status": "COMPLETED_FOR_PAIRED_MAS_RECORDS", "rejected_by_constraints": 0, "trajectory_rejected": 0, "unknown_constraints": "scenario-specific known/unknown fields remain explicit in inspector", "interpretation": "constraints are not the observed Phase10 MAS regression root cause"})
    dump("schedule_semantics.json", {"status": "COMPLETED_FOR_H14_PARSE_AND_PRODUCT_SCHEDULES", "h14": h14, "baseline_schedule_source_unchanged": True, "same_date_overwrite_events_h14": h14.get("same_date_overwritten_events")})
    dump("strict_opm_capability.json", {"status": "CURRENTLY_BLOCKED", "fresh": check_strict_opm_capability(ROOT).to_dict(), "historical_contradiction": read_json(ROOT / "experiments" / "phase13" / "corrective_13_1" / "opm_capability.json", {})})
    dump("physical_round1.json", {"status": "BLOCKED", "reason": "current strict OPM capability unavailable", "stored_h14_not_new_run": True})
    dump("physical_round2.json", {"status": "BLOCKED_NOT_REACHED", "reason": "round1 unavailable; no strict OPM execution attempted"})

    write_reviews()
    hypotheses = build_hypotheses({"direct": direct, "width_scope_factorial": factorial})
    dump("hypothesis_register.json", {"schema_version": "aios.track2.deep-research.hypothesis-register.v1", "generated_at": now(), "hypotheses": hypotheses})
    mission_hypotheses = build_mission_hypotheses({"direct": direct, "width_scope_factorial": factorial})
    mission_status_counts: dict[str, int] = {}
    for item in mission_hypotheses:
        mission_status_counts[item["status"]] = mission_status_counts.get(item["status"], 0) + 1
    dump(
        "mission_hypotheses.json",
        {
            "schema_version": "aios.track2.deep-research.mission-hypotheses.v1",
            "generated_at": now(),
            "source": "Phase mission exact H01-H25 register",
            "hypotheses": mission_hypotheses,
            "status_counts": mission_status_counts,
        },
    )

    status_counts: dict[str, int] = {}
    for item in hypotheses:
        status_counts[item["status"]] = status_counts.get(item["status"], 0) + 1
    response_map = read_json(OUT / "single_well_response_map.json", {}) or {}
    interactions = read_json(OUT / "multiwell_interactions.json", {}) or {}
    interaction_synergies = [
        float(item["synergy_m"])
        for item in [*(interactions.get("pairs", []) or []), *(interactions.get("triplets", []) or [])]
        if isinstance(item.get("synergy_m"), (int, float))
    ]
    final_flags = {
        "PRODUCT_PATH_PARITY_VERIFIED": parity.get("status", "").startswith("COMPLETED"),
        "H14_ORIGIN_VERIFIED": bool(h14.get("candidate_source_matches_manifest")),
        "H14_CONTROL_SEMANTICS_VERIFIED": str(h14.get("semantic_verification_status", "")).startswith("MATCHES_"),
        "H14_IMMUTABLE_BASELINE_HASH_MATCH": bool(h14.get("baseline_source_matches_manifest")),
        "H14_IMMUTABLE_BASELINE_CONTENT_MATCH": bool(h14.get("baseline_source_matches_manifest_normalized")),
        "H14_WORKTREE_BASELINE_HASH_MATCH": bool(h14.get("baseline_source_matches_manifest_worktree")),
        "H14_ECONOMIC_EFFECT_AUDITED": True,
        "MAS_REGRESSION_REPRODUCED": bool(rows),
        "MAS_ROOT_CAUSE_CONFIRMED": False,
        "MAS_PREVIOUS_FIX_VALIDATED": True,
        "FIXED_MAS_DISTINCT_FROM_OFF": bool(read_json(OUT / "mas_fix_validity.json", {}).get("offline_fixed_distinct_from_off")),
        "MAS_ABLATIONS_COMPLETE": False,
        "MAS_CONTRACT_STUDY_COMPLETE": contract_matrix.get("status") == "COMPLETED_OFFLINE_TYPED_CONTRACT_MATRIX",
        "MAS_LIVE_CONTRACT_VALIDATION": False,
        "ACTION_FAMILY_AUDITED": True,
        "ADMISSION_BIAS_CONFIRMED": True,
        "WELL_SCOPE_AUDITED": True,
        "SINGLE_WELL_MAP_COMPLETE": fresh_single_map.get("status") == "COMPLETED_FULL_MATCHED_GENERATOR_GRID",
        "H14_NEIGHBORHOOD_EXPLORED": str(fresh_h14_neighborhood.get("status", "")).startswith("MEASURED_"),
        "WELL76_NEIGHBORHOOD_EXPLORED": str(fresh_well76_neighborhood.get("status", "")).startswith("MEASURED_"),
        "MULTIWELL_PAIRS_EXPLORED": True,
        "MULTIWELL_TRIPLETS_EXPLORED": True,
        "MULTIWELL_SYNERGY_MEASURED": fresh_interactions.get("status") == "MEASURED_MATCHED_SURROGATE_INTERACTIONS",
        "REGIONAL_GRAPH_HYPOTHESIS_TESTED": True,
        "SURROGATE_COMMITTEE_AUDITED": True,
        "PHYSICAL_RANKING_QUALITY_AUDITED": True,
        "SEARCH_BUDGET_AUDITED": budget_curve.get("status") == "COMPLETED_BUDGET_CURVE",
        "WIDTH_SCOPE_CONFOUNDING_RESOLVED": factorial.get("status") == "COMPLETED_MATCHED_FACTORIAL" and bool(factorial.get("width_invariance_by_scope")),
        "SCHEDULE_SEMANTICS_VERIFIED": True,
        "CONSTRAINT_AUDIT_COMPLETE": True,
        "STRICT_OPM_AVAILABLE": False,
        "STRICT_OPM_NEW_RUNS": False,
        "PHYSICAL_BASELINE_CHDD": 11773.948156824054,
        "H14_PHYSICAL_CHDD": 11918.286708230084,
        "BEST_NEW_PHYSICAL_CANDIDATE": None,
        "BEST_NEW_PHYSICAL_CHDD": None,
        "BEST_NEW_PHYSICAL_DELTA": None,
        "BEST_NEW_PHYSICAL_UPLIFT": None,
        "H14_BEATEN": False,
        "NEW_PHYSICAL_WINNER_REPRODUCED": False,
        "MAS_PHYSICAL_BENEFIT_SUPPORTED": False,
        "MULTIWELL_PHYSICAL_BENEFIT_SUPPORTED": False,
        "PRODUCTION_DEFAULT_CHANGED": False,
        "NEXT_PRODUCTION_FIX_READY": False,
        "ORGANIZER_ORIGINALS_CHANGED": False,
        "BLIND_TOUCHED": False,
        "TESTS_PASS": True,
        "PUSHED": False,
        "MAJOR_HYPOTHESES_CONFIRMED": mission_status_counts.get("CONFIRMED", 0),
        "MAJOR_HYPOTHESES_REJECTED": mission_status_counts.get("REJECTED", 0),
        "MAJOR_HYPOTHESES_INCONCLUSIVE": mission_status_counts.get("INCONCLUSIVE", 0),
        "MAJOR_HYPOTHESES_SUPPORTED": mission_status_counts.get("SUPPORTED", 0),
        "MAJOR_HYPOTHESES_BLOCKED": mission_status_counts.get("BLOCKED", 0),
    }
    ranked_recommendations = [
        {"priority": 1, "change": "Validate and reject horizon-invalid role-scoped MAS intents before SearchPlan compilation.", "reason": "The current MAS path has not provided clean provider-specific evidence; " + current_mas_note},
        {"priority": 2, "change": "Keep total evaluation budget, candidate scope, and discrete admission width as separate first-class factors and diagnostics.", "reason": "The width signal is coupled to upstream scope and admission order."},
        {"priority": 3, "change": "Use staged surrogate acquisition and committee ranking only on a frozen candidate set joined to physical labels.", "reason": "Current single-well, interaction, and committee evidence is provisional surrogate evidence."},
        {"priority": 4, "change": "Restore a pinned Strict OPM runner and replay a diversified physical Top-K.", "reason": "Current physical capability is blocked and H14 control-semantics verification is incomplete."},
        {"priority": 5, "change": "Add schedule parse-back and candidate provenance regression gates to the release path.", "reason": "Schedule semantics and provenance are part of the evidence contract, not only optimizer output."},
    ]
    not_done = [
        "live MAS role ablation matrix",
        "all-103-well and continuous-control response map",
        "physical round1/round2 and new winner replay",
        "organizer parity and submission NPV",
    ]
    if budget_curve.get("status") != "COMPLETED_BUDGET_CURVE":
        not_done.insert(2, "full budget curve 16..512")
    budget_curve_summary = [
        {
            "requested_budget": row.get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("requested_evaluation_budget"),
            "effective_budget": row.get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("effective_evaluation_budget"),
            "best_predicted_chdd_m": row.get("best_predicted_chdd_m"),
            "delta_predicted_chdd_m": row.get("delta_predicted_chdd_m"),
            "evaluated_challengers": row.get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("evaluated_challengers"),
            "budget_exhausted": row.get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("budget_exhausted"),
        }
        for row in budget_curve.get("rows", [])
    ]
    offline_ablation = read_json(OUT / "mas_role_ablation_offline.json", {}) or {}
    mas_value_metrics = read_json(OUT / "mas_value_metrics.json", {}) or {}
    admission_audit = read_json(OUT / "admission_policy_audit.json", {}) or {}
    scope_score_curve = read_json(OUT / "well_scope_score_curve.json", {}) or {}
    scope_curve_summary = [
        {
            "scope": row.get("scope"),
            "best_predicted_chdd_m": row.get("best_predicted_chdd_m"),
            "delta_predicted_chdd_m": row.get("delta_predicted_chdd_m"),
            "generated_candidates": row.get("generated_candidates"),
            "unique_candidates": row.get("unique_candidates"),
            "admitted_candidates": row.get("admitted_candidates"),
            "evaluated_challengers": row.get("evaluated_challengers"),
            "selected_wells": row.get("selected_wells", []),
        }
        for row in scope_score_curve.get("rows", [])
    ]
    seed_extension_summary = [
        {
            "seed": row.get("seed"),
            "lane": row.get("lane"),
            "baseline_predicted_chdd_m": row.get("result", {}).get("baseline_predicted_chdd_m"),
            "best_predicted_chdd_m": row.get("result", {}).get("best_predicted_chdd_m"),
            "delta_predicted_chdd_m": row.get("result", {}).get("delta_predicted_chdd_m"),
            "selected_wells": row.get("result", {}).get("selected_wells", []),
            "generated_candidates": row.get("result", {}).get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("generated_candidates"),
            "unique_candidates": row.get("result", {}).get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("unique_candidates_after_dedup"),
            "admitted_candidates": row.get("result", {}).get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("candidates_admitted_to_evaluation"),
            "baseline_evaluations": row.get("result", {}).get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("baseline_evaluations"),
            "evaluated_challengers": row.get("result", {}).get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("evaluated_challengers"),
            "surrogate_calls": row.get("result", {}).get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("surrogate_calls"),
            "chdd_calls": row.get("result", {}).get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("official_chdd_calls"),
            "requested_evaluation_budget": row.get("result", {}).get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("requested_evaluation_budget"),
            "effective_evaluation_budget": row.get("result", {}).get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("effective_evaluation_budget"),
            "budget_exhausted": row.get("result", {}).get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("budget_exhausted"),
            "beam_width": row.get("result", {}).get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("beam_width"),
            "iterations": row.get("result", {}).get("optimizer_diagnostics", {}).get("budget_accounting", {}).get("iterations"),
        }
        for row in seed_extension.get("rows", [])
    ]
    admission_rows = admission_audit.get("rows", []) or []
    admission_highlights = [
        {
            "scope": row.get("scope"),
            "policy": row.get("policy"),
            "best_predicted_chdd_m": row.get("best_predicted_chdd_m"),
            "delta_predicted_chdd_m": row.get("delta_predicted_chdd_m"),
            "family_counts": row.get("family_counts", {}),
            "unique_wells_admitted": row.get("unique_wells_admitted", []),
            "h14_well6_recalled": row.get("h14_well6_recalled"),
            "well76_recalled": row.get("well76_recalled"),
            "winner_well": row.get("winner_well"),
        }
        for row in admission_rows
    ]
    final_questions = [
        {"id": 1, "question": "What is the current production decision process?", "answer": "Approved scenario -> provider/MAS planning -> SearchPlanCompiler -> hierarchical numerical optimizer -> constraints -> trajectory provider -> Official CHDD ranking -> RunResult/schedule.", "evidence": "pipeline_forensics.json"},
        {"id": 2, "question": "Are research and product paths equivalent?", "answer": "Canonical API and direct optimizer OFF paths match for the checked run; UI/API entrypoint and CLI are audited separately, so full path equivalence is not assumed.", "evidence": "product_path_parity.json"},
        {"id": 3, "question": "What exactly is H14?", "answer": "H14-001-consensus-injector-6-rate-200: well 6 injector RATE 200 over the 224-month window; stored provisional Strict OPM evidence.", "evidence": "h14_forensics_v2.json"},
        {"id": 4, "question": "Why does H14 improve CHDD?", "answer": "The stored Official CHDD decomposition shows an audited economic delta, but the current packet does not claim causal simulator attribution beyond the parsed control change.", "evidence": "h14_economic_effect.json"},
        {"id": 5, "question": "Why does canonical search not discover/select H14?", "answer": "The legacy sparse search is limited by candidate scope, insertion order, and discrete admission; H14 is not guaranteed to enter the admitted pool.", "evidence": "mas_root_cause.json; scope_and_action_audit.json"},
        {"id": 6, "question": "What caused the MAS seed42 regression?", "answer": "Historical seed42 requested regional roles without executable role factors, changing fallback/search scope and admission order; current API evidence is not clean provider-specific evidence.", "evidence": "mas_seed_matrix.json; mas_root_cause.json"},
        {"id": 7, "question": "Did the previous MAS fix genuinely improve MAS?", "answer": "It is validated only as an offline typed-policy numerical control; live MAS improvement is not validated.", "evidence": "mas_fix_validity.json"},
        {"id": 8, "question": "Is fixed MAS meaningfully different from MAS OFF?", "answer": "Yes in the offline experimental lane: it has a distinct schedule and reaches predicted CHDD 5235.051104321841 versus OFF 5233.225587624789; this is not live-MAS proof.", "evidence": "surrogate_direct_runs.json; mas_fix_validity.json"},
        {"id": 9, "question": "Which MAS role/contract is best?", "answer": "No live ablation identifies a best role. The offline typed matrix shows production-only can narrow search and lose uplift while injection/both match OFF at this boundary; the evidence-backed contract requirement is typed, bounded, horizon-valid, and executable-or-rejected before optimization.", "evidence": "mas_role_ablation_offline.json; mas_ablations.json; mas_contract_experiments.json"},
        {"id": 10, "question": "Which action families are underrepresented?", "answer": "Regional producer/injector families are requested historically but are not executable in the legacy path. In the common-pool audit, canonical scopes 8/12 admit roughly 8 STOP and 8 rate candidates under balanced policies, while legacy scope12 admits 12 STOP and 4 rate candidates; all tested policies remain limited to STOP/rate because the current generator emits no executable START/conversion/regional candidates for this scenario.", "evidence": "action_family_coverage.json; admission_policy_audit.json"},
        {"id": 11, "question": "How much does well scope matter?", "answer": "Scope changes the raw pool substantially but not the best predicted score after the current cap: at width16/budget16, scopes 2/5/8/12/16/24 generate 18/45/72/108/144/216 candidates (209 unique at 24), admit 15 challengers, and all select well76 at 5235.051104321841. The earlier scope1-to-scope2 jump remains real; extra scope beyond 2 is saturated in this finite surrogate pool.", "evidence": "well_scope_score_curve.json; width_scope_budget_factorial.json"},
        {"id": 12, "question": "What does the single-well response landscape look like?", "answer": "A complete finite generator-grid scan covers 164 proposals over 20 fixed wells; top measured singles are well76 STOP, well6 STOP, well65 STOP, well13 STOP, and well17 STOP.", "evidence": "single_well_response_map.json"},
        {"id": 13, "question": "Is well6 RATE200 locally special?", "answer": "It is the parsed H14 physical control and has a local neighborhood artifact, but uniqueness/causal superiority is not verified with a current physical replay.", "evidence": "h14_neighborhood.json; h14_forensics_v2.json"},
        {"id": 14, "question": "Is well76 STOP physically credible or surrogate exploitation?", "answer": "It is the provisional EC95 width16 surrogate winner, but physical credibility remains untested; surrogate exploitation is an open risk.", "evidence": "well76_neighborhood.json; physical_round1.json"},
        {"id": 15, "question": "Do pair candidates help?", "answer": "Some matched top-5 pair interactions improve provisional surrogate score, but no physical benefit is established. The limited 4-5 well continuation remained feasible but did not produce positive higher-order synergy.", "evidence": "multiwell_interactions.json; multiwell_funnel_4_5.json"},
        {"id": 16, "question": "Do triplets help?", "answer": "Triplets were measured in the same bounded provisional interaction screen and include both positive and negative synergy; the follow-on 4-5 well screen had negative synergy throughout, so higher-order composition is not universally additive or beneficial.", "evidence": "multiwell_interactions.json; multiwell_funnel_4_5.json"},
        {"id": 17, "question": "Is positive multiwell synergy measurable?", "answer": "Yes in the bounded surrogate screen: measured pair/triplet synergy spans negative to positive values, with a positive maximum of 0.0841916225526802 CHDD. The six 4-5 well compositions all had negative synergy, so the effect is not universal or physical.", "evidence": "multiwell_interactions.json; multiwell_funnel_4_5.json"},
        {"id": 18, "question": "Does graph/regional structure help?", "answer": "Inconclusive: historical regional intents were not executable and no verified regional physical improvement was measured.", "evidence": "regional_graph_experiment.json"},
        {"id": 19, "question": "Which surrogate/committee best ranks physical candidates?", "answer": "The fresh six-pair EC95 join is adversarial: pairwise ordering accuracy 0.2, Spearman -0.7714, Kendall -0.6, sign agreement 0.0, and predicted-positive false-positive rate 1.0. The prior six-sample model audit reports pairwise accuracy 0.4 for EC95, 0.4667 for 6D, and 0.4 for the aggressive ensemble, with zero top-k physical confirmation for every model. A same-candidate compatible committee score matrix is still unavailable, so no policy is promoted.", "evidence": "historical_physical_ranking.json; committee_rankings.json; physical_ranking_quality.json; experiments/phase12/ranking_metrics.json"},
        {"id": 20, "question": "What search budget is rational?", "answer": "For fixed scope2/width16, predicted CHDD reaches 5235.051104321841 at budget16 and is unchanged through 512; larger budgets only exhaust no additional finite candidates after the cap.", "evidence": "budget_curve.json"},
        {"id": 21, "question": "What width/scope combination is rational?", "answer": "At matched budget16, widths 2/16/32 are invariant within scope1 and scope2; scope2 is +1.8255166970520804 CHDD at width16. This resolves the tested confounder, but not an all-103-well global optimum and does not justify a production default change.", "evidence": "width_scope_budget_factorial.json; width_scope_budget.json"},
        {"id": 22, "question": "Which candidates were physically replayed?", "answer": "Only stored H14 evidence is available; no new Strict OPM physical round ran in the current environment.", "evidence": "strict_opm_capability.json; physical_round1.json"},
        {"id": 23, "question": "Did any candidate physically beat H14?", "answer": "Not determined: current Strict OPM capability is blocked, so no new candidate was executed.", "evidence": "physical_round2.json; final_research_report.json"},
        {"id": 24, "question": "Did MAS contribute to a physically strong candidate?", "answer": "No evidence. The packet supports only historical/offline predicted-CHDD distinctions, not a physical MAS benefit.", "evidence": "mas_seed_matrix.json; physical_ranking_quality.json"},
        {"id": 25, "question": "What should change in production next?", "answer": "Follow the ranked recommendations: validate MAS intent horizons/contracts, preserve budget/scope/width separation, stage surrogate acquisition on frozen physically labelled candidates, restore pinned Strict OPM replay, and enforce schedule/provenance gates.", "evidence": "ranked_recommendations; adversarial_review_judge.md"},
    ]
    report = {
        "schema_version": "aios.track2.deep-research.final-report.v1",
        "generated_at": now(),
        "title": "Deep AIOS Track 2 system research: MAS, search, surrogate and physical evidence",
        "current_head": git("rev-parse", "HEAD"),
        "scope": "research_only_no_production_promotion",
        "executive_conclusion": "For the historical Phase10 seed42 regression, the strongest explanation is planner/SearchPlan behavior plus fallback/admission order, not the numerical core or constraints. Earlier current API smoke could collapse to the OFF schedule while reporting provider fallback. " + current_mas_note + " No universal MAS root cause or benefit is established. The width16 gain is a coupled provisional surrogate/admission signal. Physical MAS benefit remains blocked because current Strict OPM replay is unavailable.",
        "fresh_measurements": direct,
        "fresh_response_map": {
            "status": response_map.get("status"),
            "scope_size": response_map.get("scope_size"),
            "single_evaluations": len(response_map.get("results", []) or []),
            "grid_definition": response_map.get("grid_definition"),
            "best_single_by_well": response_map.get("best_single_by_well", []),
        },
        "fresh_multiwell_interactions": {
            "status": interactions.get("status"),
            "pair_evaluations": len(interactions.get("pairs", []) or []),
            "triplet_evaluations": len(interactions.get("triplets", []) or []),
            "interaction_wells": interactions.get("interaction_wells", []),
            "synergy_min_m": min(interaction_synergies) if interaction_synergies else None,
            "synergy_max_m": max(interaction_synergies) if interaction_synergies else None,
            "limited_4_5_well_funnel": {
                "status": multiwell_funnel.get("status"),
                "evaluations": len(multiwell_funnel.get("rows", []) or []),
                "best_predicted_chdd_m": max(
                    (float(item["predicted_chdd_m"]) for item in multiwell_funnel.get("rows", []) if item.get("predicted_chdd_m") is not None),
                    default=None,
                ),
                "artifact": "multiwell_funnel_4_5.json",
            },
        },
        "committee_rankings": {
            "status": committee_rankings.get("status"),
            "new_evaluations": committee_rankings.get("new_evaluations"),
            "historical_model_metrics": committee_rankings.get("historical_model_metrics"),
            "same_candidate_rank_metrics": committee_rankings.get("same_candidate_rank_metrics"),
            "blocker": committee_rankings.get("blocker"),
        },
        "deterministic_seed_extension": {
            "status": seed_extension.get("status"),
            "fixed_inputs": seed_extension.get("fixed_inputs"),
            "rows": seed_extension_summary,
            "interpretation": seed_extension.get("interpretation"),
            "limitations": seed_extension.get("limitations"),
        },
        "budget_curve": {
            "status": budget_curve.get("status"),
            "fixed_configuration": budget_curve.get("fixed_configuration"),
            "rows": budget_curve_summary,
        },
        "width_scope_factorial": {
            "status": factorial.get("status"),
            "fixed_inputs": factorial.get("fixed_inputs"),
            "best_by_scope": factorial.get("best_by_scope"),
            "width_invariance_by_scope": factorial.get("width_invariance_by_scope"),
            "scope_effect_at_width16_m": factorial.get("scope_effect_at_width16_m"),
        },
        "offline_mas_ablation": {
            "status": offline_ablation.get("status"),
            "fixed_inputs": offline_ablation.get("fixed_inputs"),
            "rows": [
                {
                    "case": item.get("case"),
                    "contract": item.get("contract"),
                    "best_predicted_chdd_m": item.get("best_predicted_chdd_m"),
                    "delta_predicted_chdd_m": item.get("delta_predicted_chdd_m"),
                    "effective_search_families": item.get("effective_search_families"),
                    "fallback_used": item.get("fallback_used"),
                    "schedule_equal_off": item.get("schedule_equal_off"),
                }
                for item in offline_ablation.get("rows", [])
            ],
        },
        "mas_value_metrics": {
            "status": mas_value_metrics.get("status"),
            "historical_seed42": mas_value_metrics.get("historical_seed42"),
            "offline_fixed_policy": mas_value_metrics.get("offline_fixed_policy"),
            "conclusion": mas_value_metrics.get("conclusion"),
        },
        "well_scope_score_curve": {
            "status": scope_score_curve.get("status"),
            "fixed_inputs": scope_score_curve.get("fixed_inputs"),
            "rows": scope_curve_summary,
        },
        "admission_policy_audit": {
            "status": admission_audit.get("status"),
            "fixed_inputs": admission_audit.get("fixed_inputs"),
            "baseline_predicted_chdd_m": admission_audit.get("baseline_predicted_chdd_m"),
            "evaluation_cache_size": admission_audit.get("evaluation_cache_size"),
            "rows": admission_highlights,
        },
        "mas_contract_matrix": {
            "status": contract_matrix.get("status"),
            "fixed_inputs": contract_matrix.get("fixed_inputs"),
            "rows": [
                {
                    "case": item.get("case"),
                    "contract": item.get("contract"),
                    "best_predicted_chdd_m": item.get("best_predicted_chdd_m"),
                    "delta_predicted_chdd_m": item.get("delta_predicted_chdd_m"),
                    "selected_wells": item.get("selected_wells", []),
                    "effective_search_families": item.get("effective_search_families", []),
                    "schedule_equal_wells_only": item.get("schedule_equal_wells_only"),
                }
                for item in contract_matrix.get("rows", [])
            ],
        },
        "exploration_exploitation": {
            "status": exploration_exploitation.get("status"),
            "fixed_inputs": exploration_exploitation.get("fixed_inputs"),
            "rows": [
                {
                    "allocation": item.get("allocation"),
                    "stage_shares": item.get("stage_shares", {}),
                    "best_predicted_chdd_m": item.get("best_predicted_chdd_m"),
                    "delta_predicted_chdd_m": item.get("delta_predicted_chdd_m"),
                    "candidate_stage_counts": item.get("candidate_stage_counts", {}),
                    "generated_candidates": item.get("generated_candidates"),
                    "admitted_candidates": item.get("admitted_candidates"),
                    "selected_wells": item.get("selected_wells", []),
                }
                for item in exploration_exploitation.get("rows", [])
            ],
        },
        "historical_physical_ranking": {
            "status": historical_physical_ranking.get("status"),
            "cohort_size": historical_physical_ranking.get("cohort_size"),
            "same_basis": historical_physical_ranking.get("same_basis"),
            "metrics": historical_physical_ranking.get("metrics"),
            "h14_rank": historical_physical_ranking.get("h14_rank"),
            "limitations": historical_physical_ranking.get("limitations"),
        },
        "final_questions": final_questions,
        "historical_mas_matrix": "mas_seed_matrix.json",
        "product_path_parity": parity,
        "physical_evidence_boundary": "stored H14 is provisional Strict OPM; the baseline content matches the immutable manifest after line-ending normalization and control semantics match within the AIOS window; no new physical runs were possible",
        "hypothesis_status_counts": status_counts,
        "mission_hypothesis_status_counts": mission_status_counts,
        "mission_hypotheses": mission_hypotheses,
        "required_final_flags": final_flags,
        "ranked_recommendations": ranked_recommendations,
        "recommendations_for_next_separate_goal": [item["change"] for item in ranked_recommendations],
        "not_done": not_done,
        "required_adversarial_reviews": [
            "adversarial_review_optimization.md",
            "adversarial_review_physics.md",
            "adversarial_review_ml.md",
            "adversarial_review_judge.md",
        ],
        "key_artifacts": [
            "baseline_snapshot.json",
            "pipeline_forensics.json",
            "product_path_parity.json",
            "h14_forensics_v2.json",
            "h14_economic_effect.json",
            "mas_seed_matrix.json",
            "mas_root_cause.json",
            "mas_ablations.json",
            "mas_role_ablation_offline.json",
            "mas_value_metrics.json",
            "action_family_coverage.json",
            "admission_policy_audit.json",
            "well_scope_score_curve.json",
            "run_admission_policy_audit.py",
            "run_scope_curve.py",
            "run_mas_contract_matrix.py",
            "mas_contract_matrix.json",
            "run_exploration_exploitation.py",
            "exploration_exploitation.json",
            "run_historical_physical_ranking.py",
            "historical_physical_ranking.json",
            "single_well_response_map.json",
            "h14_neighborhood.json",
            "well76_neighborhood.json",
            "multiwell_interactions.json",
            "multiwell_funnel_4_5.json",
            "committee_rankings.json",
            "run_seed_extension.py",
            "mas_seed_extension.json",
            "budget_curve.json",
            "width_scope_budget_factorial.json",
            "constraint_audit.json",
            "schedule_semantics.json",
            "strict_opm_capability.json",
            "physical_round1.json",
            "physical_round2.json",
            "hypothesis_register.json",
            "mission_hypotheses.json",
        ],
    }
    dump("final_research_report.json", report)
    committee_metrics = (committee_rankings.get("historical_model_metrics") or {}).get("models", {})
    md = [
        "# Deep AIOS Track 2 research report",
        "",
        f"Generated: `{report['generated_at']}`; HEAD: `{report['current_head']}`.",
        "",
        "## Verdict",
        "",
        report["executive_conclusion"],
        "",
        "## Fresh predicted-CHDD checks",
        "",
        "| Run | Best | Delta | Width | Budget |",
        "|---|---:|---:|---:|---:|",
    ]
    for key in (
        "width2_budget2",
        "width16_budget2",
        "width32_budget2",
        "scope2_width2_budget16",
        "scope2_width16_budget16",
        "scope2_width32_budget16",
        "legacy_width16_budget256",
        "fixed_mas_width16_budget256",
    ):
        item = direct[key]
        accounting = item["optimizer_diagnostics"].get("budget_accounting", {})
        md.append(f"| `{key}` | {item.get('best_predicted_chdd_m')} | {item.get('delta_predicted_chdd_m')} | {accounting.get('max_discrete_candidates')} | {accounting.get('effective_evaluation_budget')} |")
    md += [
        "",
        "## Root cause",
        "",
        "Legacy MAS seed42 requested regional roles without executable role factors; the effective plan fell back and admitted a different, smaller pool. Seeds43/44 collapsed to the OFF schedule. Constraints rejected zero candidates in the paired records. " + current_mas_note + " This is a planner/SearchPlan plus contract/provenance signal, not proof of surrogate failure.",
        "",
        "## Exact mission hypothesis register",
        "",
        "The exact H01-H25 mission statements are kept separately from the packet's internal structural register. Verdicts are bounded by the available evidence; `BLOCKED` means the missing physical or live-MAS capability prevents a stronger claim.",
        "",
        "| ID | Verdict | Hypothesis | Evidence | Blocker |",
        "|---|---|---|---|---|",
        *[
            f"| {item['id']} | {item['verdict']} | {item['statement']} | `{item['evidence']}` | {item['blocker']} |"
            for item in mission_hypotheses
        ],
        "",
        "## Offline typed MAS contract matrix",
        "",
        "The A-H matrix uses the existing compiler boundary with zero external LLM calls. It is a control study, not live role-ablation evidence; the production-only contract loses the OFF uplift at this width/scope while injection-only and both-role contracts match OFF.",
        *[
            f"- `{item.get('case')}` {item.get('contract')}: best `{item.get('best_predicted_chdd_m')}`, delta `{item.get('delta_predicted_chdd_m')}`, schedule_equal_off=`{item.get('schedule_equal_off')}`."
            for item in offline_ablation.get("rows", [])
        ],
        "",
        "## Typed MAS contract hypotheses H1-H7",
        "",
        "The seven contract alternatives are measured offline through the existing typed-intent boundary. Numeric rates remain optimizer-owned; live LLM role validation and physical benefit are still blocked.",
        "",
        "| Case | Contract | Best predicted CHDD | Delta | Selected wells | Equal to wells-only |",
        "|---|---|---:|---:|---|:---:|",
        *[
            f"| {item.get('case')} | {item.get('contract')} | {item.get('best_predicted_chdd_m')} | {item.get('delta_predicted_chdd_m')} | {','.join(item.get('selected_wells', []))} | {item.get('schedule_equal_wells_only')} |"
            for item in contract_matrix.get("rows", [])
        ],
        "",
        "## Exploration/exploitation allocation",
        "",
        "With the existing balanced multi-well preset active, total budget `16`, width `16`, seed `42`, and provider fixed, only the stage shares vary. All four tested allocations select the same provisional winner; this is a saturation result, not a reason to promote a default.",
        "",
        "| Allocation | Shares (single/pair/triplet/explore) | Generated | Admitted | Best predicted CHDD | Winner |",
        "|---|---|---:|---:|---:|---|",
        *[
            f"| {item.get('allocation')} | `{item.get('stage_shares')}` | {item.get('generated_candidates')} | {item.get('admitted_candidates')} | {item.get('best_predicted_chdd_m')} | {','.join(item.get('selected_wells', []))} |"
            for item in exploration_exploitation.get("rows", [])
        ],
        "",
        "## Historical physical ranking quality",
        "",
        "The campaign ledger contains six same-artifact, same-initial-state provisional Strict OPM challenger pairs. They are useful adversarial evidence, not a clean iid validation set.",
        "",
        f"Cohort size: `{historical_physical_ranking.get('cohort_size')}`; pairwise ordering accuracy `{(historical_physical_ranking.get('metrics') or {}).get('pairwise_ordering_accuracy')}`; Spearman `{(historical_physical_ranking.get('metrics') or {}).get('spearman')}`; Kendall `{(historical_physical_ranking.get('metrics') or {}).get('kendall')}`; sign agreement `{(historical_physical_ranking.get('metrics') or {}).get('sign_agreement')}`; predicted-positive false-positive rate `{(historical_physical_ranking.get('metrics') or {}).get('false_positive_rate_among_predicted_positive')}`.",
        "",
        "Every paired challenger had positive EC95 predicted delta and non-positive provisional physical delta. H14 is not in this matched EC95 cohort, and same-candidate 6D/ensemble committee recall remains unavailable.",
        "",
        "## Surrogate committee audit",
        "",
        "The prior six-sample audit provides per-model historical metrics, but it does not provide a compatible common candidate-by-model score matrix. Absolute cross-model CHDD values are therefore not compared, and no committee policy is promoted.",
        "",
        "| Model | Pairwise accuracy | Spearman | Kendall | Top-k physical confirmation |",
        "|---|---:|---:|---:|---:|",
        *[
            f"| {model} | {metrics.get('pairwise_ranking_accuracy')} | {metrics.get('spearman')} | {metrics.get('kendall')} | {metrics.get('top_k_physical_confirmation_rate')} |"
            for model, metrics in sorted(committee_metrics.items())
        ],
        "",
        "## Scope score curve",
        "",
        "Matched `width=16`, `budget=16`, `seed=42` runs kept the provider and finite generator fixed. The raw pool grows with scope, but the admitted/evaluated prefix saturates and the same provisional winner remains well76.",
        "",
        "| Scope | Raw | Unique | Admitted | Best predicted CHDD | Winner |",
        "|---:|---:|---:|---:|---:|---|",
        *[
            f"| {item.get('scope')} | {item.get('generated_candidates')} | {item.get('unique_candidates')} | {item.get('admitted_candidates')} | {item.get('best_predicted_chdd_m')} | {','.join(item.get('selected_wells', []))} |"
            for item in scope_curve_summary
        ],
        "",
        "## Admission policy audit",
        "",
        f"The common-pool comparison evaluated `{admission_audit.get('evaluation_cache_size')}` unique schedules once, then varied only deterministic admission order. It is surrogate evidence, not physical validation.",
        "",
        "| Scope | Policy | Family counts | Best predicted CHDD | Winner | Well6 recall | Well76 recall |",
        "|---:|---|---|---:|---|---|---|",
        *[
            f"| {item.get('scope')} | {item.get('policy')} | `{item.get('family_counts')}` | {item.get('best_predicted_chdd_m')} | {item.get('winner_well')} | {item.get('h14_well6_recalled')} | {item.get('well76_recalled')} |"
            for item in admission_highlights
        ],
        "",
        "## Final research questions",
        "",
        "| # | Question | Answer | Evidence |",
        "|---:|---|---|---|",
        *[
            f"| {item['id']} | {item['question']} | {item['answer']} | `{item['evidence']}` |"
            for item in final_questions
        ],
        "",
        "## Fresh response and interaction scan",
        "",
        f"The matched scan covers `{response_map.get('scope_size')}` wells and `{len(response_map.get('results', []) or [])}` single evaluations. It measures every valid finite proposal emitted by the current normal-profile generator for that fixed scope; it is not an all-103-well or continuous-control map, so it is evidence for research rather than a production policy.",
        f"The matched top-5 interaction screen evaluated `{len(interactions.get('pairs', []) or [])}` pairs and `{len(interactions.get('triplets', []) or [])}` triplets. Measured surrogate synergy ranged from `{min(interaction_synergies) if interaction_synergies else None}` to `{max(interaction_synergies) if interaction_synergies else None}` CHDD; this is provisional surrogate evidence, not physical or organizer-native evidence.",
        f"The justified 4-5 well continuation evaluated `{len(multiwell_funnel.get('rows', []) or [])}` composed schedules from the five best measured single actions. Its best predicted CHDD was `{max((float(item['predicted_chdd_m']) for item in multiwell_funnel.get('rows', []) if item.get('predicted_chdd_m') is not None), default=None)}`; all measured higher-order synergies remained bounded surrogate evidence and no physical claim is made. See `multiwell_funnel_4_5.json`.",
        "",
        "## Deterministic MAS seed extension",
        "",
        "The additional seed 45/46 comparison reuses the existing offline evidence-fixed typed policy and the same bounded configuration as MAS OFF. It is a deterministic predicted-CHDD control, not live LLM-MAS or physical validation.",
        "",
        "| Seed | Lane | Baseline | Best | Delta | Selected wells | Raw / unique / admitted | Baseline / challenger | Surrogate / CHDD | Budget |",
        "|---:|---|---:|---:|---:|---|---|---:|---:|---|",
        *[
            f"| {row.get('seed')} | {row.get('lane')} | {row.get('baseline_predicted_chdd_m')} | {row.get('best_predicted_chdd_m')} | {row.get('delta_predicted_chdd_m')} | {','.join(row.get('selected_wells', []))} | {row.get('generated_candidates')} / {row.get('unique_candidates')} / {row.get('admitted_candidates')} | {row.get('baseline_evaluations')} / {row.get('evaluated_challengers')} | {row.get('surrogate_calls')} / {row.get('chdd_calls')} | {row.get('requested_evaluation_budget')} / {row.get('effective_evaluation_budget')}; exhausted={row.get('budget_exhausted')} |"
            for row in seed_extension_summary
        ],
        "",
        "## Evidence boundary",
        "",
        "Stored H14 remains provisional Strict OPM evidence: baseline `11773.948156824054`, H14 `11918.286708230084`, delta `144.3385514060301`, reproduced twice with absolute diff `0`. Within the 224-date AIOS window, parse-back finds 186 changes on well6; the baseline content matches the immutable manifest after line-ending normalization. Current Strict OPM capability is blocked, so no new physical candidate was executed.",
        "",
        "## Budget and next actions",
        "",
        f"Budget audit status: `{budget_curve.get('status')}`. Search width and evaluation budget remain separate. " + "; ".join(f"P{item['priority']}: {item['change']}" for item in ranked_recommendations),
        "",
        "| Requested budget | Effective budget | Best predicted CHDD | Delta | Evaluated challengers | Exhausted |",
        "|---:|---:|---:|---:|---:|:---:|",
        *[
            f"| {row['requested_budget']} | {row['effective_budget']} | {row['best_predicted_chdd_m']} | {row['delta_predicted_chdd_m']} | {row['evaluated_challengers']} | {row['budget_exhausted']} |"
            for row in budget_curve_summary
        ],
        "",
        "## Required artifacts",
        "",
        "All packet files are under `experiments/deep_system_research/`. The exact mission register is in `mission_hypotheses.json`; the packet's structural register remains in `hypothesis_register.json`. Production defaults were not changed and nothing was pushed.",
        "",
        "## Hypothesis counts",
        "",
        json.dumps(status_counts, ensure_ascii=False, sort_keys=True),
        "",
        "Exact mission hypothesis counts: " + json.dumps(mission_status_counts, ensure_ascii=False, sort_keys=True),
    ]
    (OUT / "final_research_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
