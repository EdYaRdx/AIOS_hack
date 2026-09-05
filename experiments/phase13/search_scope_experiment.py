"""Run the bounded Phase 13 generator-scope experiment.

This experiment deliberately stops at candidate generation. It measures the
search surface and fixed-budget admission without inventing reservoir physics
or promoting a surrogate score.
"""

from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path
from collections import Counter
from typing import Any

from aios_track2.domain import Candidate
from aios_track2.optimization import HierarchicalCandidateGenerator
from aios_track2.runtime import load_optimization_scenario
from aios_track2.runtime.regions import resolve_region_map
from aios_track2.runtime.search_plan import SearchPlanCompiler, ensure_executable_search_plan


ROOT = Path(__file__).resolve().parents[2]
SCENARIO_PATH = ROOT / "experiments" / "campaign" / "configs" / "baseline_real_initial_state_v1.json"
OUTPUT_PATH = ROOT / "experiments" / "phase13" / "search_scope_experiment.json"
FIXED_WIDTH = 16
FIXED_TOTAL_BUDGET = 16
SCOPE_VALUES = (2, 5, 8, 12)


def _changed_wells(baseline: Any, candidate: Candidate) -> tuple[str, ...]:
    changed: set[str] = set()
    for before_step, after_step in zip(baseline.steps, candidate.schedule.steps, strict=True):
        for before, after in zip(before_step.controls, after_step.controls, strict=True):
            if before != after:
                changed.add(after.well_id)
    return tuple(sorted(changed))


def _candidate_hash(candidate: Candidate) -> str:
    payload = [
        [
            step.date.isoformat(),
            control.well_id,
            control.mode.value,
            round(float(control.target_rate), 10),
        ]
        for step in candidate.schedule.steps
        for control in step.controls
    ]
    return hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode("utf-8")).hexdigest()


def run() -> dict[str, Any]:
    scenario = load_optimization_scenario(SCENARIO_PATH)
    results: list[dict[str, Any]] = []
    for max_selected_wells in SCOPE_VALUES:
        optimizer = replace(
            scenario.optimizer,
            max_selected_wells=max_selected_wells,
            max_discrete_candidates=FIXED_WIDTH,
            total_evaluation_budget=FIXED_TOTAL_BUDGET,
            beam_width=1,
            iterations=1,
            seed=42,
        )
        scoped = replace(scenario, optimizer=optimizer)
        region_map = resolve_region_map(scoped)
        requested_plan = SearchPlanCompiler().compile(scoped, region_map=region_map)
        resolution = ensure_executable_search_plan(scoped, requested_plan)
        generator = HierarchicalCandidateGenerator(
            optimizer,
            regions=region_map.mapping,
            search_plan=resolution.effective_plan,
        )
        baseline = Candidate(f"phase13-scope-{max_selected_wells}-baseline", scoped.baseline_schedule)
        candidates = generator.neighbors(baseline)
        changed = sorted({well for candidate in candidates for well in _changed_wells(scoped.baseline_schedule, candidate)})
        fixed_budget_challenger_cap = max(FIXED_TOTAL_BUDGET - 1, 0)
        optimizer_admitted_events = Counter(
            event["event_type"]
            for candidate in candidates[:fixed_budget_challenger_cap]
            for event in candidate.metadata.get("events", ())
        )
        optimizer_admitted_wells = Counter(
            event["well_id"]
            for candidate in candidates[:fixed_budget_challenger_cap]
            for event in candidate.metadata.get("events", ())
            if event.get("well_id") is not None
        )
        results.append(
            {
                "max_selected_wells": max_selected_wells,
                "max_discrete_candidates": FIXED_WIDTH,
                "total_evaluation_budget": FIXED_TOTAL_BUDGET,
                "beam_width": 1,
                "iterations": 1,
                "raw_candidates": generator.last_generated_count,
                "unique_candidates": generator.last_unique_count,
                "generated_candidates_returned": len(candidates),
                "admitted_candidates_at_fixed_budget": min(len(candidates), fixed_budget_challenger_cap),
                "selected_wells": list(generator.last_selected_wells),
                "changed_wells_in_generated_scope": changed,
                "event_counts": dict(sorted(generator.last_event_counts.items())),
                "raw_event_counts": dict(sorted(generator.last_raw_event_counts.items())),
                "admitted_action_family_distribution": dict(sorted(generator.last_event_counts.items())),
                "raw_action_family_distribution": dict(sorted(generator.last_raw_event_counts.items())),
                "optimizer_evaluation_action_family_distribution": dict(sorted(optimizer_admitted_events.items())),
                "raw_well_event_distribution": dict(sorted(generator.last_raw_well_counts.items())),
                "admitted_well_event_distribution": dict(sorted(generator.last_admitted_well_counts.items())),
                "optimizer_evaluation_well_event_distribution": dict(sorted(optimizer_admitted_wells.items())),
                "admission_order": {
                    "generator": [
                        "stop",
                        "start",
                        "producer_to_injector",
                        "regional_scale",
                        "producer_regional_scale",
                        "injector_regional_scale",
                        "rate_plateau_change",
                    ],
                    "deduplication": "insertion_order_of_first_unique_schedule",
                    "discrete_cap": "first max_discrete_candidates unique schedules",
                    "evaluation_budget": "first total_evaluation_budget - 1 challengers after baseline",
                },
                "candidate_schedule_hashes": [_candidate_hash(candidate) for candidate in candidates],
                "search_plan_fallback_used": resolution.fallback_used,
                "search_plan": resolution.effective_plan.to_dict(),
            }
        )
    return {
        "schema_version": "aios.track2.phase13.search-scope.v2",
        "scenario_id": scenario.scenario_id,
        "scenario_path": "experiments/campaign/configs/baseline_real_initial_state_v1.json",
        "horizon_months": scenario.optimization_horizon.months,
        "seed": 42,
        "fixed_width": FIXED_WIDTH,
        "fixed_total_evaluation_budget": FIXED_TOTAL_BUDGET,
        "physical_model_evaluated": False,
        "surrogate_evaluated": False,
        "economic_authority": "not invoked; generation-only scope experiment",
        "scope_values": results,
        "interpretation": {
            "scope_bottleneck": "max_selected_wells upstream; admission ordering also affects action-family composition",
            "width_role": "admission cap after candidate generation",
            "evidence": "Increasing max_selected_wells expands selected and changed-well scope; fixed width and insertion order change admitted action-family composition; fixed budget caps evaluated challengers.",
            "admission_order_effect": True,
            "optimizer_bug_found": False,
            "promotion_decision": "diagnostic_only",
            "optimizer_default_changed": False,
            "reason": "No new strict-OPM truth is available to justify a production search-policy change.",
        },
    }


if __name__ == "__main__":
    payload = run()
    OUTPUT_PATH.write_text(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True))
