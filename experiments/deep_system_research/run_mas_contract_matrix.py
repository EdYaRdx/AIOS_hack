"""Research-only comparison of the seven typed MAS contract hypotheses.

Each case uses the existing intent classes and the existing compiler/optimizer
boundary.  No LLM is called and no case is promoted to a production policy.
The purpose is to measure which information restriction changes the bounded
search, not to claim that an offline contract is live MAS evidence.
"""

from __future__ import annotations

from dataclasses import replace
import json
from typing import Any

from aios_track2.mas.intents import (
    InjectionSearchIntent,
    ProductionSearchIntent,
    SearchIntentKind,
)
from aios_track2.mas.policy import build_evidence_fixed_intents
from aios_track2.optimization import SearchEventType
from aios_track2.runtime import load_optimization_scenario, optimize_scenario

from run_deep_research import ARTIFACT_ID, OUT, SCENARIO_PATH, now


EVENTS = (SearchEventType.STOP, SearchEventType.RATE_PLATEAU_CHANGE)


def _role_wells(scenario: Any) -> tuple[dict[str, str], tuple[str, ...], tuple[str, ...]]:
    start = scenario.optimization_horizon.start
    step = next(item for item in scenario.baseline_schedule.steps if item.date >= start)
    roles = {control.well_id: control.mode.value for control in step.controls}
    producers = tuple(sorted(well_id for well_id, mode in roles.items() if mode == "producer"))
    injectors = tuple(sorted(well_id for well_id, mode in roles.items() if mode == "injector"))
    return roles, producers, injectors


def _intent_for_well(well_id: str, roles: dict[str, str], *, events: tuple[SearchEventType, ...], **kwargs: Any) -> ProductionSearchIntent | InjectionSearchIntent:
    cls = ProductionSearchIntent if roles[well_id] == "producer" else InjectionSearchIntent
    return cls(candidate_wells=(well_id,), allowed_events=events, **kwargs)


def _summary(payload: dict[str, Any], case: str, contract: str, limitation: str) -> dict[str, Any]:
    diagnostics = payload.get("optimizer_diagnostics", {})
    accounting = diagnostics.get("budget_accounting", {})
    return {
        "case": case,
        "contract": contract,
        "status": "MEASURED_OFFLINE_TYPED_CONTRACT",
        "evidence_kind": "offline_no_llm",
        "limitation": limitation,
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
        "generated_candidates": accounting.get("generated_candidates"),
        "unique_candidates": accounting.get("unique_candidates_after_dedup"),
        "admitted_candidates": accounting.get("candidates_admitted_to_evaluation"),
        "evaluated_challengers": accounting.get("evaluated_challengers"),
        "candidate_stage_counts": accounting.get("candidate_stage_counts", {}),
        "fallback_used": diagnostics.get("search_plan_fallback_used"),
        "fallback_reason": diagnostics.get("search_plan_fallback_reason"),
    }


def main() -> int:
    source = load_optimization_scenario(SCENARIO_PATH)
    roles, producers, injectors = _role_wells(source)
    top_producer = producers[0]
    top_injector = next(well_id for well_id in ("76", "6", "65", "13", "17") if well_id in injectors)

    exact = _intent_for_well(
        top_injector,
        roles,
        events=(SearchEventType.STOP,),
        intent_type=SearchIntentKind.SHUT_TEST,
        reason_codes=("contract_exact_well_action",),
        confidence=1.0,
    )
    wells_only_production = ProductionSearchIntent(
        candidate_wells=(top_producer,),
        allowed_events=EVENTS,
        reason_codes=("contract_wells_only",),
        confidence=1.0,
    )
    wells_only_injection = InjectionSearchIntent(
        candidate_wells=(top_injector,),
        allowed_events=EVENTS,
        reason_codes=("contract_wells_only",),
        confidence=1.0,
    )
    region_production = ProductionSearchIntent(
        target_regions=("field",),
        allowed_events=EVENTS,
        intent_type=SearchIntentKind.REGIONAL_COORDINATION,
        reason_codes=("contract_region_intent",),
        confidence=1.0,
    )
    region_injection = InjectionSearchIntent(
        target_regions=("field",),
        allowed_events=EVENTS,
        intent_type=SearchIntentKind.REGIONAL_COORDINATION,
        reason_codes=("contract_region_intent",),
        confidence=1.0,
    )
    exploit = _intent_for_well(
        top_producer,
        roles,
        events=(SearchEventType.STOP,),
        intent_type=SearchIntentKind.EXPLOIT,
        reason_codes=("contract_exploit",),
        confidence=1.0,
    )
    explore = InjectionSearchIntent(
        candidate_wells=injectors[:8],
        allowed_events=EVENTS,
        intent_type=SearchIntentKind.EXPLORE,
        exploration=True,
        reason_codes=("contract_explore",),
        confidence=1.0,
    )
    priority_production = ProductionSearchIntent(
        priority={top_producer: 1.0},
        allowed_events=EVENTS,
        reason_codes=("contract_family_priority_only",),
        confidence=1.0,
    )
    priority_injection = InjectionSearchIntent(
        priority={top_injector: 0.9},
        allowed_events=EVENTS,
        reason_codes=("contract_family_priority_only",),
        confidence=1.0,
    )

    cases = [
        ("H1", "exact well + action", exact, None, (), "Typed event and well restriction approximate exact-action planning; numeric rate remains optimizer-owned."),
        ("H2", "wells only", wells_only_production, wells_only_injection, (), "MAS restricts wells while optimizer retains STOP/rate action choice."),
        ("H3", "region + intent", region_production, region_injection, (), "Field is the only available region factor; no regional physical claim is made."),
        ("H4", "multiple competing typed intents", None, None, build_evidence_fixed_intents(ProductionSearchIntent(), InjectionSearchIntent()), "Uses the existing evidence-fixed expansion, including explore/shut-test intents."),
        ("H5", "separate exploit + explore plans", exploit, explore, (), "One typed exploit and one typed exploration intent share the same optimizer boundary."),
        ("H6", "family priorities without exclusion", priority_production, priority_injection, (), "Priority metadata changes ordering only; the valid STOP/rate families remain allowed."),
        ("H7", "constraints/priorities only; baseline generator coverage", None, None, (), "No role-scoped intent is applied; this is the deterministic generator control for a MAS contract that only proposes metadata outside the optimizer boundary."),
    ]

    rows: list[dict[str, Any]] = []
    for case, contract, production, injection, additional, limitation in cases:
        optimizer = replace(
            source.optimizer,
            max_discrete_candidates=16,
            max_selected_wells=2,
            total_evaluation_budget=16,
            seed=42,
        )
        scenario = replace(
            source,
            optimizer=optimizer,
            mas=replace(source.mas, mode="offline_deterministic"),
            run_id=f"deep-contract-{case.lower()}",
            artifacts=replace(source.artifacts, output_root=OUT / "runs", top_k=12),
        )
        try:
            payload = optimize_scenario(
                scenario,
                production_intent=production,
                injection_intent=injection,
                additional_intents=additional,
            ).to_dict()
            rows.append(_summary(payload, case, contract, limitation))
        except Exception as exc:
            rows.append({
                "case": case,
                "contract": contract,
                "status": "BLOCKED_OFFLINE_CONTRACT",
                "evidence_kind": "offline_no_llm",
                "limitation": limitation,
                "error_type": type(exc).__name__,
                "error": str(exc),
            })

    off = next((row for row in rows if row.get("case") == "H2"), {})
    off_ids = set(off.get("candidate_ids", []))
    off_hash = off.get("schedule_sha256")
    for row in rows:
        ids = set(row.get("candidate_ids", []))
        union = ids | off_ids
        row["candidate_id_jaccard_vs_wells_only"] = len(ids & off_ids) / len(union) if union else None
        row["schedule_equal_wells_only"] = row.get("schedule_sha256") == off_hash if off_hash else None

    payload = {
        "schema_version": "aios.track2.deep-research.mas-contract-matrix.v1",
        "status": "COMPLETED_OFFLINE_TYPED_CONTRACT_MATRIX",
        "generated_at": now(),
        "fixed_inputs": {
            "scenario_id": source.scenario_id,
            "provider": source.provider.type,
            "artifact_id": ARTIFACT_ID,
            "seed": 42,
            "search_profile": "normal",
            "width": 16,
            "max_selected_wells": 2,
            "total_evaluation_budget": 16,
            "external_llm_calls": 0,
        },
        "role_context": {"producer_count": len(producers), "injector_count": len(injectors), "exact_producer": top_producer, "exact_injector": top_injector},
        "rows": rows,
        "interpretation": "All seven contracts are offline typed controls. They identify how restrictions and metadata alter the existing numerical boundary, but they do not complete live MAS ablation or physical benefit validation.",
        "limitations": [
            "One scenario, one seed, one provisional surrogate artifact.",
            "Exact-action numeric controls remain optimizer-owned by contract.",
            "No live LLM, Strict OPM, or organizer-native NPV was used.",
        ],
    }
    (OUT / "mas_contract_matrix.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"status": payload["status"], "rows": rows}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
