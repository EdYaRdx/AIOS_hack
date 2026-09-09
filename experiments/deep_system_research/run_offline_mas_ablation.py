"""Research-only offline typed MAS contract ablation matrix.

This exercises the existing intent/compiler boundary without external LLM
calls. It is deliberately not promoted to the live MAS ablation flag.
"""

from __future__ import annotations

from dataclasses import replace

from aios_track2.mas.intents import InjectionSearchIntent, ProductionSearchIntent
from aios_track2.mas.policy import build_evidence_fixed_intents
from aios_track2.optimization import SearchEventType
from aios_track2.runtime import load_optimization_scenario, optimize_scenario

from run_deep_research import ARTIFACT_ID, OUT, SCENARIO_PATH, dump, now


EVENTS = (SearchEventType.STOP, SearchEventType.RATE_PLATEAU_CHANGE)


def _role_wells(scenario):
    start = scenario.optimization_horizon.start
    step = next(item for item in scenario.baseline_schedule.steps if item.date >= start)
    producers = tuple(sorted(control.well_id for control in step.controls if control.mode.value == "producer"))
    injectors = tuple(sorted(control.well_id for control in step.controls if control.mode.value == "injector"))
    return producers, injectors


def _production(wells, *, reason: str) -> ProductionSearchIntent:
    return ProductionSearchIntent(
        candidate_wells=wells,
        allowed_events=EVENTS,
        reason_codes=(reason,),
        confidence=1.0,
    )


def _injection(wells, *, reason: str) -> InjectionSearchIntent:
    return InjectionSearchIntent(
        candidate_wells=wells,
        allowed_events=EVENTS,
        reason_codes=(reason,),
        confidence=1.0,
    )


def _record(payload: dict, case: str, contract: str) -> dict:
    diagnostics = payload.get("optimizer_diagnostics", {})
    accounting = diagnostics.get("budget_accounting", {})
    return {
        "case": case,
        "contract": contract,
        "status": "MEASURED_OFFLINE_TYPED_CONTRACT",
        "evidence_kind": "offline_no_llm",
        "artifact_id": ARTIFACT_ID,
        "baseline_predicted_chdd_m": payload.get("baseline_npv_m"),
        "best_predicted_chdd_m": payload.get("optimized_npv_m"),
        "delta_predicted_chdd_m": payload.get("delta_npv_m"),
        "schedule_sha256": payload.get("schedule_hash"),
        "selected_wells": sorted({str(item.get("well_id")) for item in payload.get("candidate_change_summary", []) if item.get("well_id") is not None}),
        "candidate_ids": [item.get("candidate_id") for item in payload.get("top_candidates", [])],
        "requested_search_families": diagnostics.get("requested_search_families", []),
        "effective_search_families": diagnostics.get("effective_search_families", []),
        "requested_candidate_wells": diagnostics.get("original_candidate_wells", []),
        "effective_candidate_wells": diagnostics.get("effective_candidate_wells", []),
        "search_intent_types": diagnostics.get("search_intent_types", []),
        "fallback_used": diagnostics.get("search_plan_fallback_used"),
        "fallback_reason": diagnostics.get("search_plan_fallback_reason"),
        "generated_candidates": accounting.get("generated_candidates"),
        "unique_candidates": accounting.get("unique_candidates_after_dedup"),
        "admitted_candidates": accounting.get("candidates_admitted_to_evaluation"),
        "evaluated_challengers": accounting.get("evaluated_challengers"),
        "feasible_candidates": max(0, int(diagnostics.get("sent_to_provider", 0)) - int(diagnostics.get("rejected_by_constraints", 0)) - int(diagnostics.get("trajectory_rejected", 0))),
        "candidate_stage_counts": accounting.get("candidate_stage_counts", {}),
        "agent_trace_count": len(payload.get("agent_trace", [])),
        "llm_calls": payload.get("llm_diagnostics", {}).get("calls", 0),
    }


def main() -> int:
    source = load_optimization_scenario(SCENARIO_PATH)
    producers, injectors = _role_wells(source)
    cases = [
        ("A", "MAS OFF / deterministic default", None, None, ()),
        ("B", "Coordinator only (same deterministic boundary; no role planner)", None, None, ()),
        ("C", "Production planner only", _production(producers, reason="offline_production_only"), None, ()),
        ("D", "Injection planner only", None, _injection(injectors, reason="offline_injection_only"), ()),
        ("E", "Coordinator + production", _production(producers, reason="offline_coordinator_production"), None, ()),
        ("F", "Coordinator + injection", None, _injection(injectors, reason="offline_coordinator_injection"), ()),
        ("G", "Production + injection", _production(producers, reason="offline_both_roles"), _injection(injectors, reason="offline_both_roles"), ()),
        ("H", "Full evidence-fixed typed policy", None, None, build_evidence_fixed_intents(ProductionSearchIntent(), InjectionSearchIntent())),
    ]
    rows = []
    for case, contract, production, injection, additional in cases:
        optimizer = replace(
            source.optimizer,
            max_discrete_candidates=2,
            max_selected_wells=1,
            total_evaluation_budget=2,
            seed=42,
        )
        scenario = replace(
            source,
            optimizer=optimizer,
            mas=replace(source.mas, mode="offline_deterministic"),
            run_id=f"deep-offline-ablation-{case.lower()}",
            artifacts=replace(source.artifacts, output_root=OUT / "runs", top_k=12),
        )
        try:
            payload = optimize_scenario(
                scenario,
                production_intent=production,
                injection_intent=injection,
                additional_intents=additional,
            ).to_dict()
            rows.append(_record(payload, case, contract))
        except Exception as exc:  # research matrix records a contract blocker instead of hiding it
            rows.append({
                "case": case,
                "contract": contract,
                "status": "BLOCKED_OFFLINE_CONTRACT",
                "evidence_kind": "offline_no_llm",
                "error_type": type(exc).__name__,
                "error": str(exc),
            })

    off = next((item for item in rows if item.get("case") == "A"), {})
    off_hash = off.get("schedule_sha256")
    for item in rows:
        ids = set(item.get("candidate_ids", []))
        off_ids = set(off.get("candidate_ids", []))
        union = ids | off_ids
        item["candidate_id_jaccard_vs_off"] = len(ids & off_ids) / len(union) if union else None
        item["schedule_equal_off"] = item.get("schedule_sha256") == off_hash if off_hash else None

    dump(
        "mas_role_ablation_offline.json",
        {
            "schema_version": "aios.track2.deep-research.mas-role-ablation-offline.v1",
            "status": "COMPLETED_OFFLINE_TYPED_MATRIX",
            "generated_at": now(),
            "fixed_inputs": {
                "scenario_id": source.scenario_id,
                "provider": "team_surrogate",
                "seed": 42,
                "budget": 2,
                "width": 2,
                "max_selected_wells": 1,
                "search_profile": "normal",
                "external_llm_calls": 0,
            },
            "role_well_counts": {"producer": len(producers), "injector": len(injectors)},
            "rows": rows,
            "interpretation": "This matrix measures existing typed SearchPlan contracts offline. It does not validate live LLM role ablations, provider provenance, or physical MAS benefit; MAS_ABLATIONS_COMPLETE remains false.",
        },
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
