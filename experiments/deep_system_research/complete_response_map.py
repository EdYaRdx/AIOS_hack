"""Complete the research-only single-well response map.

This is an incremental companion to ``run_response_map_sweep.py``.  It reuses
the existing measured records and evaluates every valid proposal emitted by
the current normal-profile generator for the fixed 20-well research scope.
It does not change production optimizer settings or scenario files.
"""

from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
from typing import Any

from aios_track2.constraints import ConstraintEngine
from aios_track2.domain import Candidate
from aios_track2.economics import OfficialChddAdapter
from aios_track2.optimization import CandidateEvaluator, HierarchicalCandidateGenerator
from aios_track2.paths import discover_repo_root
from aios_track2.runtime import build_trajectory_provider, load_optimization_scenario
from aios_track2.runtime.regions import resolve_region_map
from aios_track2.runtime.search_plan import SearchPlanCompiler, ensure_executable_search_plan

from run_response_map_sweep import (
    SCOPE,
    _changed_wells,
    _event,
    _evaluation_record,
)


ROOT = discover_repo_root()
OUT = ROOT / "experiments" / "deep_system_research"
SCENARIO_PATH = ROOT / "experiments" / "campaign" / "configs" / "baseline_real_initial_state_v1.json"


def main() -> None:
    old = json.loads((OUT / "single_well_response_map.json").read_text(encoding="utf-8"))
    old_records = {str(item["candidate_id"]): item for item in old.get("results", [])}
    scenario_base = load_optimization_scenario(SCENARIO_PATH)
    scenario = replace(
        scenario_base,
        optimizer=replace(
            scenario_base.optimizer,
            max_selected_wells=len(SCOPE),
            max_discrete_candidates=512,
            total_evaluation_budget=512,
            beam_width=1,
            iterations=1,
            seed=42,
        ),
    )
    region_map = resolve_region_map(scenario)
    plan = SearchPlanCompiler().compile(scenario, region_map=region_map)
    resolution = ensure_executable_search_plan(scenario, replace(plan, candidate_wells=SCOPE))
    generator = HierarchicalCandidateGenerator(
        scenario.optimizer,
        regions=region_map.mapping,
        search_plan=resolution.effective_plan,
    )
    candidates = generator.neighbors(Candidate("research-baseline", scenario.baseline_schedule))

    provider = build_trajectory_provider(scenario.provider)
    evaluator = CandidateEvaluator(
        provider,
        ConstraintEngine(scenario.constraints),
        OfficialChddAdapter(runtime_config=scenario.economic),
        evaluation_start=scenario.evaluation_horizon.start,
        evaluation_end=scenario.evaluation_horizon.end,
    )
    baseline_candidate = Candidate("research-baseline", scenario.baseline_schedule)
    baseline_eval = evaluator.evaluate(baseline_candidate, scenario.initial_state)
    if baseline_eval.predicted_chdd_m is None:
        raise RuntimeError(f"baseline evaluation failed: {baseline_eval.error}")
    baseline_value = float(baseline_eval.predicted_chdd_m)

    records: list[dict[str, Any]] = []
    reused = 0
    evaluated = 0
    for candidate in candidates:
        if candidate.candidate_id in old_records:
            records.append(old_records[candidate.candidate_id])
            reused += 1
            continue
        event = _event(candidate)
        evaluation = evaluator.evaluate(candidate, scenario.initial_state)
        records.append(
            _evaluation_record(
                candidate,
                evaluation,
                baseline_value,
                action=str(event.get("event_type", "unknown")),
                well_ids=(str(event.get("well_id")),),
                target_rates=(float(event.get("target_rate", 0.0)),),
            )
        )
        evaluated += 1

    by_well: dict[str, list[dict[str, Any]]] = {well_id: [] for well_id in SCOPE}
    for item in records:
        for well_id in item.get("well_ids", []):
            if well_id in by_well:
                by_well[well_id].append(item)
    best_single: list[dict[str, Any]] = []
    for well_id in SCOPE:
        scored = [item for item in by_well[well_id] if item.get("predicted_chdd_m") is not None]
        if scored:
            best_single.append(max(scored, key=lambda item: float(item["predicted_chdd_m"])))
    best_single.sort(key=lambda item: float(item["predicted_chdd_m"]), reverse=True)

    role_points: dict[str, int] = {}
    for candidate in candidates:
        event = _event(candidate)
        role = str(event.get("target_mode", "unknown"))
        role_points[role] = role_points.get(role, 0) + 1
    # Every selected well has one STOP; the remaining proposal count is
    # determined by the existing producer/injector profile contract.
    points_by_well = {
        well_id: len(by_well[well_id])
        for well_id in SCOPE
    }
    payload = {
        "schema_version": "aios.track2.single-well-response-map.v3",
        "status": "COMPLETED_FULL_MATCHED_GENERATOR_GRID",
        "evidence_kind": "fresh_measurement_with_reused_prior_points",
        "scenario_id": scenario.scenario_id,
        "provider": scenario.provider.type,
        "artifact_id": "wellst-v1-ec95df7f7c95",
        "seed": scenario.optimizer.seed,
        "scope_wells": list(SCOPE),
        "scope_size": len(SCOPE),
        "baseline_predicted_chdd_m": baseline_value,
        "grid_definition": {
            "source": "current normal-profile HierarchicalCandidateGenerator",
            "all_valid_generated_proposals": True,
            "proposal_points_by_well": points_by_well,
            "proposal_points_by_target_mode": role_points,
            "continuous_search": False,
            "no_synthetic_actions": True,
            "note": "complete for the current generator proposal grid over this fixed 20-well scope; not exhaustive over continuous controls or all 103 wells",
        },
        "generator": {
            "raw_candidates": generator.last_generated_count,
            "unique_candidates": generator.last_unique_count,
            "selected_wells": list(generator.last_selected_wells),
            "search_plan": resolution.effective_plan.to_dict(),
            "fallback_used": resolution.fallback_used,
        },
        "reuse_accounting": {
            "records_reused": reused,
            "records_evaluated_in_this_completion": evaluated,
            "records_total": len(records),
        },
        "results": records,
        "best_single_by_well": [
            {
                "well_id": item["well_ids"][0],
                "candidate_id": item["candidate_id"],
                "action": item["action"],
                "target_rate": item["target_rates"][0],
                "predicted_chdd_m": item["predicted_chdd_m"],
                "delta_predicted_chdd_m": item["delta_predicted_chdd_m"],
            }
            for item in best_single
        ],
        "limitations": [
            "Complete only for the existing finite normal-profile proposal grid and selected 20-well scope.",
            "This does not claim a continuous optimum or all-103-well exhaustive map.",
            "Predicted CHDD is provisional surrogate evidence and is not strict-OPM truth.",
            "No physical replay was run.",
        ],
    }
    (OUT / "single_well_response_map.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    for name, well_id in (("h14_neighborhood.json", "6"), ("well76_neighborhood.json", "76")):
        neighborhood = [item for item in records if item.get("well_ids") == [well_id]]
        (OUT / name).write_text(
            json.dumps(
                {
                    "schema_version": "aios.track2.single-well-neighborhood.v3",
                    "status": "MEASURED_FULL_GENERATOR_NEIGHBORHOOD",
                    "evidence_kind": "fresh_measurement_with_reused_prior_points",
                    "well_id": well_id,
                    "provider": scenario.provider.type,
                    "baseline_predicted_chdd_m": baseline_value,
                    "records": neighborhood,
                    "physical_h14_reference": {
                        "available": well_id == "6",
                        "strict_opm_delta_m": 144.3385514060301 if well_id == "6" else None,
                        "note": "stored provisional H14 reference is separate from this surrogate neighborhood",
                    },
                    "limitations": [
                        "Finite current generator grid, not continuous local optimization.",
                        "No direct predicted-vs-physical comparability is assumed.",
                    ],
                },
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )
    print(json.dumps({
        "status": payload["status"],
        "scope_size": len(SCOPE),
        "records_total": len(records),
        "records_reused": reused,
        "records_evaluated_in_this_completion": evaluated,
        "best_single_by_well": payload["best_single_by_well"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
