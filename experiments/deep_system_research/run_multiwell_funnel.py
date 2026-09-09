"""Run a bounded 4-5 well continuation of the surrogate interaction funnel.

This research-only screen reuses the best measured single action for each of
the top five wells, then evaluates all five 4-well combinations and the one
5-well combination. It does not alter the production candidate generator or
any default optimizer setting.
"""

from __future__ import annotations

from dataclasses import replace
from itertools import combinations
import json
from typing import Any

from aios_track2.constraints import ConstraintEngine
from aios_track2.domain import Candidate
from aios_track2.economics import OfficialChddAdapter
from aios_track2.optimization import HierarchicalCandidateGenerator
from aios_track2.runtime import build_trajectory_provider, load_optimization_scenario
from aios_track2.runtime.regions import resolve_region_map
from aios_track2.runtime.search_plan import SearchPlanCompiler, ensure_executable_search_plan

from run_deep_research import ARTIFACT_ID, OUT, SCENARIO_PATH, now
from run_response_map_sweep import SCOPE, _event, _merge_schedules, _schedule_hash


def _changed_wells(baseline: Any, schedule: Any) -> list[str]:
    changed: set[str] = set()
    for before_step, after_step in zip(baseline.steps, schedule.steps, strict=True):
        for before, after in zip(before_step.controls, after_step.controls, strict=True):
            if before != after:
                changed.add(after.well_id)
    return sorted(changed)


def main() -> int:
    previous = json.loads((OUT / "single_well_response_map.json").read_text(encoding="utf-8"))
    best_by_well = {
        str(item["well_id"]): item
        for item in previous.get("best_single_by_well", [])
    }
    top_wells = tuple(
        item["well_id"]
        for item in sorted(
            previous.get("best_single_by_well", []),
            key=lambda item: float(item["predicted_chdd_m"]),
            reverse=True,
        )[:5]
    )
    if len(top_wells) != 5:
        raise RuntimeError(f"expected five measured single wells, got {top_wells!r}")

    source = load_optimization_scenario(SCENARIO_PATH)
    scenario = replace(
        source,
        optimizer=replace(
            source.optimizer,
            max_selected_wells=len(SCOPE),
            max_discrete_candidates=512,
            total_evaluation_budget=512,
            beam_width=1,
            iterations=1,
            seed=42,
        ),
    )
    region_map = resolve_region_map(scenario)
    requested = SearchPlanCompiler().compile(scenario, region_map=region_map)
    resolution = ensure_executable_search_plan(
        scenario,
        replace(requested, candidate_wells=SCOPE),
    )
    generator = HierarchicalCandidateGenerator(
        scenario.optimizer,
        regions=region_map.mapping,
        search_plan=resolution.effective_plan,
    )
    generated = generator.neighbors(Candidate("research-baseline", scenario.baseline_schedule))
    candidates = {candidate.candidate_id: candidate for candidate in generated}

    components: list[dict[str, Any]] = []
    component_schedules = []
    for well_id in top_wells:
        record = best_by_well[well_id]
        candidate_id = str(record["candidate_id"])
        candidate = candidates.get(candidate_id)
        if candidate is None:
            raise RuntimeError(f"measured single candidate {candidate_id!r} was not regenerated")
        components.append(
            {
                "well_id": well_id,
                "candidate_id": candidate_id,
                "action": record.get("action"),
                "target_rate": record.get("target_rate"),
                "predicted_chdd_m": record.get("predicted_chdd_m"),
                "delta_predicted_chdd_m": record.get("delta_predicted_chdd_m"),
                "schedule_sha256": _schedule_hash(candidate.schedule),
            }
        )
        component_schedules.append(candidate.schedule)

    provider = build_trajectory_provider(scenario.provider)
    from aios_track2.optimization import CandidateEvaluator

    evaluator = CandidateEvaluator(
        provider,
        ConstraintEngine(scenario.constraints),
        OfficialChddAdapter(runtime_config=scenario.economic),
        evaluation_start=scenario.evaluation_horizon.start,
        evaluation_end=scenario.evaluation_horizon.end,
    )
    baseline_eval = evaluator.evaluate(
        Candidate("research-baseline", scenario.baseline_schedule),
        scenario.initial_state,
    )
    if baseline_eval.predicted_chdd_m is None:
        raise RuntimeError(f"baseline evaluation failed: {baseline_eval.error}")
    baseline_value = float(baseline_eval.predicted_chdd_m)

    rows: list[dict[str, Any]] = []
    for order in (4, 5):
        for indexes in combinations(range(len(top_wells)), order):
            well_ids = tuple(top_wells[index] for index in indexes)
            schedule = _merge_schedules(
                scenario.baseline_schedule,
                tuple(component_schedules[index] for index in indexes),
            )
            candidate = Candidate(
                f"research-{order}-" + "-".join(well_ids),
                schedule,
                metadata={"interaction_order": order, "source_wells": list(well_ids)},
            )
            evaluation = evaluator.evaluate(candidate, scenario.initial_state)
            value = evaluation.predicted_chdd_m
            combined_delta = value - baseline_value if value is not None else None
            sum_delta = sum(
                float(components[index]["delta_predicted_chdd_m"])
                for index in indexes
            )
            rows.append(
                {
                    "candidate_id": candidate.candidate_id,
                    "order": order,
                    "well_ids": list(well_ids),
                    "component_candidate_ids": [components[index]["candidate_id"] for index in indexes],
                    "predicted_chdd_m": value,
                    "delta_predicted_chdd_m": combined_delta,
                    "sum_individual_deltas_m": sum_delta,
                    "synergy_m": combined_delta - sum_delta if combined_delta is not None else None,
                    "schedule_sha256": _schedule_hash(schedule),
                    "changed_wells": _changed_wells(scenario.baseline_schedule, schedule),
                    "search_feasible": evaluation.search_feasible,
                    "trajectory_validated": evaluation.trajectory_validated,
                    "status": str(evaluation.status),
                    "error": evaluation.error,
                }
            )

    payload = {
        "schema_version": "aios.track2.deep-research.multiwell-funnel.v1",
        "status": "COMPLETED_LIMITED_4_5_WELL_FUNNEL",
        "generated_at": now(),
        "evidence_kind": "fresh_matched_surrogate_screen",
        "scenario_id": scenario.scenario_id,
        "provider": scenario.provider.type,
        "artifact_id": ARTIFACT_ID,
        "fixed_inputs": {
            "seed": 42,
            "search_profile": scenario.optimizer.search_profile.value,
            "single_action_source": "single_well_response_map.json best_single_by_well",
            "component_wells": list(top_wells),
            "max_selected_wells": len(SCOPE),
            "total_evaluation_budget": 512,
            "strict_opm_runs": 0,
        },
        "baseline_predicted_chdd_m": baseline_value,
        "components": components,
        "rows": rows,
        "comparison_basis": "synergy is composed delta minus the sum of the measured component single deltas; no physical claim",
        "selection_reason": "positive bounded pair/triplet interactions justified a limited 4-5 well continuation",
        "limitations": [
            "Only the top five measured single actions were composed.",
            "This is not an all-103-well combinatorial search.",
            "Predicted CHDD is provisional surrogate evidence and is not strict-OPM truth.",
            "No production policy or optimizer default was changed.",
        ],
    }
    (OUT / "multiwell_funnel_4_5.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"status": payload["status"], "top_wells": top_wells, "rows": rows}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
