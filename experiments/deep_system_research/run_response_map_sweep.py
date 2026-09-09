"""Run a bounded, research-only surrogate response and interaction sweep.

The production optimizer is deliberately not changed here.  This script uses
the existing candidate generator and CandidateEvaluator to measure a matched
three-point grid (STOP, lowest proposed rate, highest proposed rate) for a
fixed 20-well scope, then evaluates matched pair/triplet combinations of the
best single-well responses.  All output stays in this research packet.
"""

from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from typing import Any

from aios_track2.constraints import ConstraintEngine
from aios_track2.domain import Candidate, ControlSchedule, ScheduleStep
from aios_track2.economics import OfficialChddAdapter
from aios_track2.optimization import CandidateEvaluator, HierarchicalCandidateGenerator
from aios_track2.runtime import build_trajectory_provider, load_optimization_scenario
from aios_track2.runtime.regions import resolve_region_map
from aios_track2.runtime.search_plan import SearchPlanCompiler, ensure_executable_search_plan
from aios_track2.paths import discover_repo_root


ROOT = discover_repo_root()
OUT = ROOT / "experiments" / "deep_system_research"
SCENARIO = ROOT / "experiments" / "campaign" / "configs" / "baseline_real_initial_state_v1.json"
SCOPE = (
    "6", "76", "65", "13", "8", "53", "102", "17", "27", "83",
    "25", "59", "18", "33", "61", "62", "3", "63", "66", "55",
)


def _schedule_hash(schedule: ControlSchedule) -> str:
    payload = [
        [
            step.date.isoformat(),
            control.well_id,
            control.mode.value,
            round(float(control.target_rate), 10),
        ]
        for step in schedule.steps
        for control in step.controls
    ]
    return sha256(json.dumps(payload, separators=(",", ":")).encode("utf-8")).hexdigest()


def _event(candidate: Candidate) -> dict[str, Any]:
    events = candidate.metadata.get("events", ())
    return dict(events[0]) if events else {}


def _changed_wells(baseline: ControlSchedule, schedule: ControlSchedule) -> tuple[str, ...]:
    changed: set[str] = set()
    for before_step, after_step in zip(baseline.steps, schedule.steps, strict=True):
        for before, after in zip(before_step.controls, after_step.controls, strict=True):
            if before != after:
                changed.add(after.well_id)
    return tuple(sorted(changed))


def _merge_schedules(baseline: ControlSchedule, schedules: tuple[ControlSchedule, ...]) -> ControlSchedule:
    """Compose non-overlapping single-well schedules on the same baseline."""
    changed: dict[tuple[object, str], object] = {}
    for schedule in schedules:
        for step in schedule.steps:
            for control in step.controls:
                for base_step in baseline.steps:
                    if base_step.date != step.date:
                        continue
                    base_control = next(item for item in base_step.controls if item.well_id == control.well_id)
                    if control != base_control:
                        changed[(step.date, control.well_id)] = control
                    break
    steps: list[ScheduleStep] = []
    for step in baseline.steps:
        controls = tuple(
            changed.get((step.date, control.well_id), control)
            for control in step.controls
        )
        steps.append(ScheduleStep(step.date, controls))
    return ControlSchedule(tuple(steps), name="research-composed", provenance=baseline.provenance)


def _evaluation_record(
    candidate: Candidate,
    evaluation: Any,
    baseline_value: float,
    *,
    action: str,
    well_ids: tuple[str, ...],
    target_rates: tuple[float, ...],
) -> dict[str, Any]:
    value = evaluation.predicted_chdd_m
    return {
        "candidate_id": candidate.candidate_id,
        "action": action,
        "well_ids": list(well_ids),
        "target_rates": list(target_rates),
        "status": str(evaluation.status),
        "search_feasible": evaluation.search_feasible,
        "trajectory_validated": evaluation.trajectory_validated,
        "predicted_chdd_m": value,
        "delta_predicted_chdd_m": value - baseline_value if value is not None else None,
        "schedule_sha256": _schedule_hash(candidate.schedule),
        "changed_wells": list(_changed_wells(BASELINE_SCHEDULE, candidate.schedule)),
        "error": evaluation.error,
    }


SCENARIO_OBJECT = load_optimization_scenario(SCENARIO)
BASELINE_SCHEDULE = SCENARIO_OBJECT.baseline_schedule


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    scenario = replace(
        SCENARIO_OBJECT,
        optimizer=replace(
            SCENARIO_OBJECT.optimizer,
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

    provider = build_trajectory_provider(scenario.provider)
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

    by_well: dict[str, list[Candidate]] = {well_id: [] for well_id in SCOPE}
    for candidate in generated:
        event = _event(candidate)
        well_id = str(event.get("well_id", ""))
        if well_id in by_well:
            by_well[well_id].append(candidate)

    # The same rank positions are measured for every well: STOP, lowest rate,
    # and highest rate from the existing normal-profile proposal grid.
    selected: list[Candidate] = []
    selection_manifest: dict[str, list[dict[str, Any]]] = {}
    for well_id in SCOPE:
        values = by_well[well_id]
        stops = [item for item in values if _event(item).get("event_type") == "stop"]
        rates = sorted(
            (item for item in values if _event(item).get("event_type") == "rate_plateau_change"),
            key=lambda item: float(_event(item).get("target_rate", 0.0)),
        )
        chosen = stops[:1] + ([rates[0]] if rates else []) + ([rates[-1]] if rates else [])
        selected.extend(chosen)
        selection_manifest[well_id] = [
            {
                "candidate_id": item.candidate_id,
                "event_type": _event(item).get("event_type"),
                "target_rate": _event(item).get("target_rate"),
            }
            for item in chosen
        ]

    single_records: list[dict[str, Any]] = []
    single_candidates_by_well: dict[str, list[tuple[Candidate, Any]]] = {well_id: [] for well_id in SCOPE}
    for candidate in selected:
        event = _event(candidate)
        well_id = str(event.get("well_id"))
        evaluation = evaluator.evaluate(candidate, scenario.initial_state)
        single_candidates_by_well[well_id].append((candidate, evaluation))
        single_records.append(
            _evaluation_record(
                candidate,
                evaluation,
                baseline_value,
                action=str(event.get("event_type", "unknown")),
                well_ids=(well_id,),
                target_rates=(float(event.get("target_rate", 0.0)),),
            )
        )

    best_single: list[tuple[str, Candidate, Any]] = []
    for well_id, records in single_candidates_by_well.items():
        scored = [(candidate, evaluation) for candidate, evaluation in records if evaluation.predicted_chdd_m is not None]
        if scored:
            candidate, evaluation = max(scored, key=lambda item: float(item[1].predicted_chdd_m))
            best_single.append((well_id, candidate, evaluation))
    best_single.sort(key=lambda item: float(item[2].predicted_chdd_m), reverse=True)

    pair_records: list[dict[str, Any]] = []
    triplet_records: list[dict[str, Any]] = []
    # Keep the interaction matrix bounded while retaining the top five single
    # wells and their matched best actions.
    interaction_wells = best_single[:5]
    for order, target in ((2, pair_records), (3, triplet_records)):
        for group in combinations(interaction_wells, order):
            well_ids = tuple(item[0] for item in group)
            schedule = _merge_schedules(scenario.baseline_schedule, tuple(item[1].schedule for item in group))
            candidate = Candidate(
                f"research-{order}-" + "-".join(well_ids),
                schedule,
                metadata={"interaction_order": order, "source_wells": list(well_ids)},
            )
            evaluation = evaluator.evaluate(candidate, scenario.initial_state)
            value = evaluation.predicted_chdd_m
            individual_delta = sum(
                float(item[2].predicted_chdd_m) - baseline_value
                for item in group
                if item[2].predicted_chdd_m is not None
            )
            combined_delta = value - baseline_value if value is not None else None
            target.append(
                {
                    "candidate_id": candidate.candidate_id,
                    "well_ids": list(well_ids),
                    "status": str(evaluation.status),
                    "predicted_chdd_m": value,
                    "delta_predicted_chdd_m": combined_delta,
                    "sum_individual_deltas_m": individual_delta,
                    "synergy_m": combined_delta - individual_delta if combined_delta is not None else None,
                    "schedule_sha256": _schedule_hash(schedule),
                    "search_feasible": evaluation.search_feasible,
                    "trajectory_validated": evaluation.trajectory_validated,
                    "error": evaluation.error,
                }
            )

    single_payload = {
        "schema_version": "aios.track2.single-well-response-map.v2",
        "status": "COMPLETED_BOUNDED_MATCHED_GRID",
        "evidence_kind": "fresh_measurement",
        "scenario_id": scenario.scenario_id,
        "provider": scenario.provider.type,
        "artifact_id": "wellst-v1-ec95df7f7c95",
        "seed": scenario.optimizer.seed,
        "scope_wells": list(SCOPE),
        "scope_size": len(SCOPE),
        "grid_definition": {
            "same_for_each_well": True,
            "points_per_well": 3,
            "actions": ["stop", "lowest_normal_profile_rate_proposal", "highest_normal_profile_rate_proposal"],
            "full_generator_grid_size_per_well": 9,
            "note": "bounded matched grid; not a complete 9-point sweep",
        },
        "baseline_predicted_chdd_m": baseline_value,
        "generator": {
            "raw_candidates": generator.last_generated_count,
            "unique_candidates": generator.last_unique_count,
            "selected_wells": list(generator.last_selected_wells),
            "search_plan": resolution.effective_plan.to_dict(),
            "fallback_used": resolution.fallback_used,
        },
        "selection_manifest": selection_manifest,
        "results": single_records,
        "best_single_by_well": [
            {
                "well_id": well_id,
                "candidate_id": candidate.candidate_id,
                "action": _event(candidate).get("event_type"),
                "target_rate": _event(candidate).get("target_rate"),
                "predicted_chdd_m": evaluation.predicted_chdd_m,
                "delta_predicted_chdd_m": evaluation.predicted_chdd_m - baseline_value,
            }
            for well_id, candidate, evaluation in best_single
        ],
        "limitations": [
            "This is a bounded 3-point matched grid, not a complete 9-point response map.",
            "Predicted CHDD is provisional surrogate evidence and is not strict-OPM truth.",
            "No physical replay was run.",
        ],
    }
    (OUT / "single_well_response_map.json").write_text(
        json.dumps(single_payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    interaction_payload = {
        "schema_version": "aios.track2.multiwell-interactions.v2",
        "status": "MEASURED_MATCHED_SURROGATE_INTERACTIONS",
        "evidence_kind": "fresh_measurement",
        "scenario_id": scenario.scenario_id,
        "provider": scenario.provider.type,
        "baseline_predicted_chdd_m": baseline_value,
        "interaction_wells": [item[0] for item in interaction_wells],
        "pairs": pair_records,
        "triplets": triplet_records,
        "interpretation": "Synergy is surrogate-space delta(composed) minus the sum of matched single-well deltas; it is not a physical or organizer-native claim.",
        "limitations": [
            "Interactions are evaluated only for the top five wells from the bounded single-well screen.",
            "The composed schedules use the best measured single action per component.",
            "Strict OPM is unavailable in the current environment.",
        ],
    }
    (OUT / "multiwell_interactions.json").write_text(
        json.dumps(interaction_payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    for name, well_id in (("h14_neighborhood.json", "6"), ("well76_neighborhood.json", "76")):
        records = [item for item in single_records if item["well_ids"] == [well_id]]
        payload = {
            "schema_version": "aios.track2.single-well-neighborhood.v2",
            "status": "MEASURED_BOUNDED_SURROGATE_NEIGHBORHOOD",
            "evidence_kind": "fresh_measurement",
            "well_id": well_id,
            "provider": scenario.provider.type,
            "baseline_predicted_chdd_m": baseline_value,
            "records": records,
            "physical_h14_reference": {
                "available": well_id == "6",
                "strict_opm_delta_m": 144.3385514060301 if well_id == "6" else None,
                "note": "stored provisional H14 reference is separate from this surrogate neighborhood",
            },
            "limitations": [
                "Bounded 3-point neighborhood only; not a full local rate sweep.",
                "No direct predicted-vs-physical comparability is assumed.",
            ],
        }
        (OUT / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(json.dumps({
        "status": "completed",
        "scope_size": len(SCOPE),
        "single_evaluations": len(single_records),
        "pair_evaluations": len(pair_records),
        "triplet_evaluations": len(triplet_records),
        "best_single_by_well": single_payload["best_single_by_well"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
