"""Run the bounded Phase 14 search-policy screen and prepare new OPM inputs.

This module is research tooling only.  It reuses the production
``SearchPlan`` and ``HierarchicalCandidateGenerator`` contracts, but never
changes their defaults or feeds an experimental admission policy into the
runtime optimizer.
"""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import replace
from datetime import date
import hashlib
import json
from pathlib import Path
from typing import Callable, Iterable, Mapping

from aios_track2.data import ModelZScheduleWriter
from aios_track2.domain import Candidate, ControlSchedule, Provenance
from aios_track2.mas.intents import ConstraintReview
from aios_track2.optimization import (
    HierarchicalCandidateGenerator,
    SearchEventType,
    SearchPlan,
)
from aios_track2.runtime.regions import resolve_region_map
from aios_track2.runtime.scenario import load_optimization_scenario
from aios_track2.runtime.search_plan import SearchPlanCompiler
from aios_track2.runtime.upstream_opm import materialize_opm_candidate_schedule as materializer
from aios_track2.runtime.upstream_opm import prepare_opm_product_replay as replay_preparer


ROOT = Path(__file__).resolve().parents[2]
SCENARIO_PATH = ROOT / "experiments" / "campaign" / "configs" / "baseline_real_initial_state_v1.json"
OPM_BASE_SCHEDULE = ROOT / "external" / "organizer" / "model_z" / "original" / "extracted" / "Model_Z" / "Model_Z_sch.inc"
OUTPUT_ROOT = ROOT / "outputs" / "phase14"
PHYSICAL_ROOT = OUTPUT_ROOT / "physical_candidates"
SCOPE_VALUES = (2, 5, 8, 12)
EVALUATION_BUDGET = 16
RAW_CAP = 512


def _event(candidate: Candidate) -> Mapping[str, object]:
    events = candidate.metadata.get("events", ())
    return events[0] if isinstance(events, (list, tuple)) and events and isinstance(events[0], Mapping) else {}


def _event_key(candidate: Candidate) -> tuple[str, str, str, str]:
    event = _event(candidate)
    return (
        str(event.get("event_type", "unknown")),
        str(event.get("well_id", "field")),
        str(event.get("target_mode", "")),
        str(event.get("target_rate", "")),
    )


def _changed_wells(candidate: Candidate, baseline: ControlSchedule) -> tuple[str, ...]:
    before = {
        (step.date, control.well_id): (control.mode.value, float(control.target_rate))
        for step in baseline.steps
        for control in step.controls
    }
    after = {
        (step.date, control.well_id): (control.mode.value, float(control.target_rate))
        for step in candidate.schedule.steps
        for control in step.controls
    }
    return tuple(sorted({well_id for key in set(before) | set(after) if before.get(key) != after.get(key) for well_id in (key[1],)}))


def _round_robin(candidates: Iterable[Candidate], key: Callable[[Candidate], object], limit: int) -> list[Candidate]:
    buckets: dict[object, deque[Candidate]] = defaultdict(deque)
    order: list[object] = []
    for candidate in candidates:
        bucket_key = key(candidate)
        if bucket_key not in buckets:
            order.append(bucket_key)
        buckets[bucket_key].append(candidate)
    selected: list[Candidate] = []
    while len(selected) < limit and order:
        next_order: list[object] = []
        for bucket_key in order:
            bucket = buckets[bucket_key]
            if bucket:
                selected.append(bucket.popleft())
                if len(selected) >= limit:
                    break
            if bucket:
                next_order.append(bucket_key)
        order = next_order
    return selected


def _policy_candidates(name: str, candidates: tuple[Candidate, ...], limit: int) -> list[Candidate]:
    if name == "CURRENT_ORDER":
        return list(candidates[:limit])
    if name == "WELL_DIVERSIFIED":
        return _round_robin(candidates, lambda item: str(_event(item).get("well_id", "field")), limit)
    if name == "ACTION_BALANCED":
        return _round_robin(candidates, lambda item: str(_event(item).get("event_type", "unknown")), limit)
    if name == "WELL_AND_ACTION_DIVERSIFIED":
        return _round_robin(candidates, lambda item: _event_key(item)[:2], limit)
    raise ValueError(f"unknown research admission policy: {name}")


def _build_plan(base_plan: SearchPlan, *, max_selected_wells: int, candidate_wells: tuple[str, ...] = ()) -> SearchPlan:
    budget = replace(
        base_plan.budget,
        max_discrete_candidates=RAW_CAP,
        max_selected_wells=max_selected_wells,
        total_evaluation_budget=EVALUATION_BUDGET,
    )
    return replace(
        base_plan,
        candidate_wells=candidate_wells,
        budget=budget,
        provenance=f"{base_plan.provenance};phase14_research_only",
    )


def _scope_candidates(scenario, base_plan: SearchPlan, max_selected_wells: int, *, candidate_wells: tuple[str, ...] = ()) -> tuple[tuple[Candidate, ...], dict[str, object]]:
    plan = _build_plan(base_plan, max_selected_wells=max_selected_wells, candidate_wells=candidate_wells)
    generator = HierarchicalCandidateGenerator(
        scenario.optimizer,
        regions=resolve_region_map(scenario).mapping,
        search_plan=plan,
    )
    seed = Candidate(
        f"{scenario.scenario_id}-phase14-seed",
        scenario.baseline_schedule,
        metadata={"research_only": True},
    )
    candidates = generator.neighbors(seed)
    return candidates, {
        "search_plan": plan.to_dict(),
        "raw_candidates": generator.last_generated_count,
        "unique_candidates": generator.last_unique_count,
        "raw_event_counts": dict(sorted(generator.last_raw_event_counts.items())),
        "raw_well_event_distribution": dict(sorted(generator.last_raw_well_counts.items())),
        "selected_wells": list(generator.last_selected_wells),
        "generator_admitted_event_counts": dict(sorted(generator.last_event_counts.items())),
    }


def _candidate_metrics(candidates: Iterable[Candidate], baseline: ControlSchedule) -> dict[str, object]:
    items = list(candidates)
    events = [_event(item) for item in items]
    modes = [str(event.get("target_mode", "")) for event in events]
    rates = [event for event in events if event.get("event_type") == SearchEventType.RATE_PLATEAU_CHANGE.value]
    rate_directions = {"increase": 0, "decrease": 0, "same": 0}
    for candidate, event in zip(items, events):
        if event.get("event_type") != SearchEventType.RATE_PLATEAU_CHANGE.value:
            continue
        well_id = str(event.get("well_id"))
        initial = next(
            (control.target_rate for control in baseline.steps[0].controls if control.well_id == well_id),
            None,
        )
        target = float(event.get("target_rate", 0.0))
        direction = "same" if initial is None or target == initial else "increase" if target > initial else "decrease"
        rate_directions[direction] += 1
    changed = [_changed_wells(item, baseline) for item in items]
    return {
        "admitted_candidates": len(items),
        "distinct_changed_wells": sorted({well for wells in changed for well in wells}),
        "distinct_changed_well_count": len({well for wells in changed for well in wells}),
        "injector_candidates": sum(mode == "injector" for mode in modes),
        "producer_candidates": sum(mode == "producer" for mode in modes),
        "stop_candidates": sum(str(event.get("event_type")) == SearchEventType.STOP.value for event in events),
        "rate_change_candidates": len(rates),
        "rate_directions": rate_directions,
        "candidate_schedule_hashes": [hashlib.sha256(ModelZScheduleWriter().render(item.schedule).encode("utf-8")).hexdigest() for item in items],
        "candidate_signatures": [
            {
                "candidate_id": item.candidate_id,
                "event_type": event.get("event_type"),
                "well_id": event.get("well_id"),
                "target_mode": event.get("target_mode"),
                "target_rate": event.get("target_rate"),
            }
            for item, event in zip(items, events)
        ],
    }


def _schedule_changes(candidate: Candidate, baseline: ControlSchedule) -> list[dict[str, object]]:
    """Convert a typed candidate diff to the existing OPM materializer format."""
    before = {
        (step.date, control.well_id): (control.mode.value, float(control.target_rate))
        for step in baseline.steps
        for control in step.controls
    }
    after = {
        (step.date, control.well_id): (control.mode.value, float(control.target_rate))
        for step in candidate.schedule.steps
        for control in step.controls
    }
    changes: list[dict[str, object]] = []
    for key in sorted(set(before) | set(after)):
        if before.get(key) == after.get(key):
            continue
        if key not in before or key not in after:
            raise ValueError(f"candidate diff has an unsupported missing control: {key!r}")
        changes.append(
            {
                "date": key[0].isoformat(),
                "well_id": key[1],
                "before": list(before[key]),
                "after": list(after[key]),
            }
        )
    if not changes:
        raise ValueError(f"candidate {candidate.candidate_id!r} has no schedule changes")
    return changes


def _write_horizon_base(schedule: ControlSchedule, output: Path) -> Path:
    """Keep the source deck's complete blocks, limited to the product horizon."""
    lines = OPM_BASE_SCHEDULE.read_text(encoding="utf-8").splitlines(keepends=True)
    prefix, segments = replay_preparer._split_segments(lines)
    horizon_dates = {step.date for step in schedule.steps}
    selected = [segment for segment in segments if replay_preparer._parse_date(segment) in horizon_dates]
    if len(selected) != len(horizon_dates):
        raise ValueError("OPM source does not contain every canonical horizon date")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(prefix + [line for segment in selected for line in segment]), encoding="utf-8", newline="\n")
    return output


def _ensure_replay_blocks(schedule_path: Path) -> None:
    """Add explicit empty management blocks required by the replay boundary."""
    lines = schedule_path.read_text(encoding="utf-8").splitlines(keepends=True)
    prefix, segments = replay_preparer._split_segments(lines)
    normalized: list[list[str]] = []
    for segment in segments:
        current = list(segment)
        present = replay_preparer._blocks(current)
        for header in ("WCONPROD", "WCONINJE", "WELOPEN"):
            if header not in present:
                current.extend((f"{header}\n", "/\n", "\n"))
        normalized.append(current)
    schedule_path.write_text("".join(prefix + [line for segment in normalized for line in segment]), encoding="utf-8", newline="\n")


def _load_screened_signals() -> dict[tuple[str, str, str, str], dict[str, object]]:
    """Load only already-recorded model screens; missing values stay missing."""
    signals: dict[tuple[str, str, str, str], dict[str, object]] = {}
    paths = (
        ROOT / "outputs" / "search_width_audit" / "width_16" / "BASELINE_REAL_INITIAL_STATE_V1" / "run_report.json",
        ROOT / "outputs" / "search_width_audit" / "width_32" / "BASELINE_REAL_INITIAL_STATE_V1" / "run_report.json",
    )
    for path in paths:
        if not path.is_file():
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        for item in payload.get("top_candidates", ()):
            changes = item.get("schedule_changes") or []
            if not changes:
                continue
            change = changes[0]
            before = change.get("before") or []
            after = change.get("after") or []
            key = ("stop" if after[0] == "shut" else "rate_plateau_change", str(change.get("well_id")), str(after[0]), str(after[1]))
            signals.setdefault(key, {})["ec95"] = {
                "predicted_delta_m": item.get("delta_chdd_m"),
                "source": path.as_posix(),
            }
    same_schedule = ROOT / "outputs" / "phase12" / "research" / "same_schedule_wide16.json"
    if same_schedule.is_file():
        payload = json.loads(same_schedule.read_text(encoding="utf-8"))
        for model_name, model in payload.items():
            if not isinstance(model, Mapping):
                continue
            model_key = "6d232" if model_name == "6d232" else "aggressive_ensemble" if model_name == "aggressive_vnext_ensemble" else model_name
            for item in model.get("candidates", ()):
                candidate_id = item.get("candidate_id", "")
                # The frozen same-schedule records are used for model-policy
                # labels only; their event signature is recovered from ID.
                if candidate_id.endswith("n0010"):
                    key = ("rate_plateau_change", "6", "injector", "200.0")
                else:
                    continue
                signals.setdefault(key, {})[model_key] = {
                    "predicted_delta_m": item.get("predicted_delta_m"),
                    "disagreement": item.get("disagreement"),
                    "source": same_schedule.as_posix(),
                }
    return signals


def run() -> dict[str, object]:
    scenario = load_optimization_scenario(SCENARIO_PATH)
    base_plan = SearchPlanCompiler().compile(scenario, constraint_review=ConstraintReview())
    result: dict[str, object] = {
        "schema_version": "aios.track2.phase14.search-policy-screen.v1",
        "scenario_id": scenario.scenario_id,
        "scenario_path": SCENARIO_PATH.relative_to(ROOT).as_posix(),
        "horizon": {"start": scenario.optimization_horizon.start.isoformat(), "months": scenario.optimization_horizon.months},
        "seed": scenario.optimizer.seed,
        "evaluation_budget": EVALUATION_BUDGET,
        "raw_candidate_cap": RAW_CAP,
        "experimental_only": True,
        "production_defaults_changed": False,
        "economic_authority": "OfficialChddAdapter; not invoked by structural screen",
        "screened_signals_are_prior_evidence_only": True,
        "scopes": {},
    }
    signals = _load_screened_signals()
    for scope in SCOPE_VALUES:
        candidates, generation = _scope_candidates(scenario, base_plan, scope)
        policies: dict[str, object] = {}
        for name in ("CURRENT_ORDER", "WELL_DIVERSIFIED", "ACTION_BALANCED", "WELL_AND_ACTION_DIVERSIFIED"):
            selected = _policy_candidates(name, candidates, EVALUATION_BUDGET - 1)
            metrics = _candidate_metrics(selected, scenario.baseline_schedule)
            screened = []
            for signature in metrics["candidate_signatures"]:
                key = (
                    str(signature["event_type"]),
                    str(signature["well_id"]),
                    str(signature["target_mode"]),
                    str(signature["target_rate"]),
                )
                screened.append(signals.get(key, {}))
            metrics["screened_signal_count"] = sum(bool(item) for item in screened)
            metrics["screened_positive_by_model"] = {
                model: sum(float(item.get(model, {}).get("predicted_delta_m", 0.0)) > 0 for item in screened if model in item)
                for model in ("ec95", "6d232", "aggressive_ensemble")
            }
            metrics["screened_signal_source"] = "existing Phase 12/13 reports; not a new model evaluation"
            policies[name] = metrics
        result["scopes"][str(scope)] = {"generation": generation, "policies": policies}

    # Prepare only four meaningful schedules for the staged physical batch.
    physical_specs = {
        "H14-001-consensus-injector-6-rate-200": (4, (), "rate_plateau_change", "6", "injector", 200.0),
        "H14-002-diverse-injector-13-stop": (4, (), "stop", "13", "shut", 0.0),
        "H14-003-rate-refinement-injector-65-rate-135": (4, (), "rate_plateau_change", "65", "injector", 135.0),
        "H14-004-producer-stop-well-1": (1, ("1",), "stop", "1", "shut", 0.0),
    }
    prepared: list[dict[str, object]] = []
    for candidate_id, (scope, candidate_wells, event_type, well_id, target_mode, target_rate) in physical_specs.items():
        candidates, _ = _scope_candidates(scenario, base_plan, scope, candidate_wells=candidate_wells)
        chosen = next(
            (
                candidate
                for candidate in candidates
                if _event(candidate).get("event_type") == event_type
                and str(_event(candidate).get("well_id")) == well_id
                and str(_event(candidate).get("target_mode")) == target_mode
                and abs(float(_event(candidate).get("target_rate", 0.0)) - target_rate) < 1e-9
            ),
            None,
        )
        if chosen is None:
            raise RuntimeError(f"research candidate not generated: {candidate_id}")
        output = PHYSICAL_ROOT / f"{candidate_id}.inc"
        report = PHYSICAL_ROOT / f".{candidate_id}.candidate.json"
        report.write_text(
            json.dumps(
                {
                    "top_candidates": [
                        {
                            "candidate_id": candidate_id,
                            "schedule_changes": _schedule_changes(chosen, scenario.baseline_schedule),
                        }
                    ]
                },
                ensure_ascii=True,
            ),
            encoding="utf-8",
        )
        horizon_base = _write_horizon_base(
            scenario.baseline_schedule,
            PHYSICAL_ROOT / f".{candidate_id}.horizon-base.inc",
        )
        materialized_manifest = materializer.materialize(
            horizon_base,
            report,
            candidate_id,
            output,
        )
        _ensure_replay_blocks(output)
        materialized_manifest["materialized_schedule_sha256"] = hashlib.sha256(output.read_bytes()).hexdigest().upper()
        materialized_manifest["replay_boundary_empty_blocks_added"] = True
        (output.with_name("candidate_materialization.json")).write_text(
            json.dumps(materialized_manifest, ensure_ascii=True, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        prepared.append(
            {
                "candidate_id": candidate_id,
                "event": dict(_event(chosen)),
                "changed_wells": list(_changed_wells(chosen, scenario.baseline_schedule)),
                "schedule_path": output.relative_to(ROOT).as_posix(),
                "schedule_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
                "materialization": materialized_manifest,
                "logical_schedule_sha256": hashlib.sha256(
                    json.dumps(
                        [
                            [step.date.isoformat(), control.well_id, control.mode.value, float(control.target_rate), control.control_mode]
                            for step in chosen.schedule.steps
                            for control in step.controls
                        ],
                        sort_keys=True,
                        separators=(",", ":"),
                    ).encode("utf-8")
                ).hexdigest(),
                "source_policy": "Phase 14 staged physical batch; not production admission",
            }
        )
    result["prepared_physical_batch"] = prepared
    return result


if __name__ == "__main__":
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    payload = run()
    output = OUTPUT_ROOT / "search_policy_screen.json"
    output.write_text(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True))
