"""Research-only admission-policy comparison.

The production generator and evaluator are unchanged.  A common raw candidate
pool is generated for scopes 2/5/8/12, every unique schedule is evaluated once,
and only the deterministic admission order is varied afterwards.  This
isolates ordering/admission from surrogate noise and keeps the result out of
production policy.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
import json
import random
from typing import Any, Iterable

from aios_track2.constraints import ConstraintEngine
from aios_track2.domain import Candidate
from aios_track2.economics import OfficialChddAdapter
from aios_track2.optimization import CandidateEvaluator, HierarchicalCandidateGenerator
from aios_track2.runtime import build_trajectory_provider, load_optimization_scenario
from aios_track2.runtime.regions import resolve_region_map
from aios_track2.runtime.search_plan import SearchPlanCompiler, ensure_executable_search_plan
from aios_track2.optimization.search import schedule_fingerprint

from run_deep_research import OUT, SCENARIO_PATH, now


WIDTH = 16
EVALUATION_BUDGET = 16
POLICY_CAP = 16
SCOPES = (2, 5, 8, 12)


def _event(candidate: Candidate) -> dict[str, Any]:
    events = candidate.metadata.get("events", ())
    return dict(events[0]) if events else {}


def _family(candidate: Candidate) -> str:
    return str(_event(candidate).get("event_type", "unknown"))


def _well(candidate: Candidate) -> str:
    return str(_event(candidate).get("well_id") or "field")


def _round_robin(groups: dict[str, list[Candidate]], keys: Iterable[str], cap: int) -> list[Candidate]:
    cursors = {key: 0 for key in keys}
    ordered: list[Candidate] = []
    keys = tuple(keys)
    while len(ordered) < cap:
        progressed = False
        for key in keys:
            values = groups.get(key, [])
            index = cursors[key]
            if index >= len(values):
                continue
            ordered.append(values[index])
            cursors[key] += 1
            progressed = True
            if len(ordered) >= cap:
                break
        if not progressed:
            break
    return ordered


def _quota(groups: dict[str, list[Candidate]], keys: Iterable[str], cap: int) -> list[Candidate]:
    keys = tuple(keys)
    if not keys:
        return []
    base, remainder = divmod(cap, len(keys))
    selected: list[Candidate] = []
    for index, key in enumerate(keys):
        quota = base + (1 if index < remainder else 0)
        selected.extend(groups.get(key, [])[:quota])
    return selected[:cap]


def _diversity_greedy(pool: list[Candidate], cap: int) -> list[Candidate]:
    remaining = list(pool)
    selected: list[Candidate] = []
    families: set[str] = set()
    wells: set[str] = set()
    while remaining and len(selected) < cap:
        ranked = sorted(
            enumerate(remaining),
            key=lambda item: (
                int(_family(item[1]) not in families),
                int(_well(item[1]) not in wells),
                -item[0],
            ),
            reverse=True,
        )
        _, candidate = ranked[0]
        remaining.remove(candidate)
        selected.append(candidate)
        families.add(_family(candidate))
        wells.add(_well(candidate))
    return selected


def _policy_orders(pool: list[Candidate], cap: int) -> dict[str, list[Candidate]]:
    families = sorted({_family(item) for item in pool})
    family_groups: dict[str, list[Candidate]] = defaultdict(list)
    well_groups: dict[str, list[Candidate]] = defaultdict(list)
    for candidate in pool:
        family_groups[_family(candidate)].append(candidate)
        well_groups[_well(candidate)].append(candidate)
    shuffled = list(pool)
    random.Random(42).shuffle(shuffled)
    return {
        "legacy_insertion": pool[:cap],
        "round_robin_family": _round_robin(family_groups, families, cap),
        "quota_family": _quota(family_groups, families, cap),
        "well_action_stratified": _round_robin(well_groups, sorted(well_groups), cap),
        "diversity_greedy": _diversity_greedy(pool, cap),
        "seeded_random": shuffled[:cap],
    }


def _make_pool(source: Any, scope: int) -> tuple[Any, list[Candidate], dict[str, Any]]:
    optimizer = replace(
        source.optimizer,
        max_discrete_candidates=512,
        max_selected_wells=scope,
        total_evaluation_budget=EVALUATION_BUDGET,
        seed=42,
    )
    scenario = replace(source, optimizer=optimizer)
    region_map = resolve_region_map(scenario)
    requested = SearchPlanCompiler().compile(scenario, region_map=region_map)
    resolution = ensure_executable_search_plan(scenario, requested)
    generator = HierarchicalCandidateGenerator(
        optimizer,
        regions=region_map.mapping,
        search_plan=resolution.effective_plan,
    )
    baseline = Candidate(f"policy-baseline-scope{scope}", scenario.baseline_schedule)
    pool = list(generator.neighbors(baseline))
    return scenario, pool, {
        "scope": scope,
        "raw_candidates": generator.last_generated_count,
        "unique_candidates": generator.last_unique_count,
        "returned_at_pool_cap": len(pool),
        "raw_event_counts": generator.last_raw_event_counts,
        "unique_event_counts": generator.last_event_counts,
        "selected_wells": list(generator.last_selected_wells),
        "fallback_used": resolution.fallback_used,
        "fallback_reason": resolution.fallback_reason,
        "search_plan": resolution.effective_plan.to_dict(),
    }


def _evaluate_all(scenario: Any, pools: dict[int, list[Candidate]]) -> tuple[float, dict[str, Any]]:
    provider = build_trajectory_provider(scenario.provider)
    evaluator = CandidateEvaluator(
        provider,
        ConstraintEngine(scenario.constraints),
        OfficialChddAdapter(runtime_config=scenario.economic),
        evaluation_start=scenario.evaluation_horizon.start,
        evaluation_end=scenario.evaluation_horizon.end,
    )
    baseline_eval = evaluator.evaluate(
        Candidate("policy-baseline", scenario.baseline_schedule),
        scenario.initial_state,
    )
    if baseline_eval.predicted_chdd_m is None:
        raise RuntimeError(f"baseline evaluation failed: {baseline_eval.error}")
    baseline_value = float(baseline_eval.predicted_chdd_m)
    records: dict[str, Any] = {}
    candidates_by_fingerprint: dict[str, Candidate] = {}
    for pool in pools.values():
        for candidate in pool:
            candidates_by_fingerprint.setdefault(schedule_fingerprint(candidate.schedule), candidate)
    for fingerprint, candidate in candidates_by_fingerprint.items():
        evaluation = evaluator.evaluate(candidate, scenario.initial_state)
        records[fingerprint] = {
            "predicted_chdd_m": evaluation.predicted_chdd_m,
            "delta_predicted_chdd_m": (
                evaluation.predicted_chdd_m - baseline_value
                if evaluation.predicted_chdd_m is not None
                else None
            ),
            "status": str(evaluation.status),
            "search_feasible": evaluation.search_feasible,
            "trajectory_validated": evaluation.trajectory_validated,
            "error": evaluation.error,
        }
    return baseline_value, records


def _summarize(policy: str, selected: list[Candidate], records: dict[str, Any], baseline: float) -> dict[str, Any]:
    family_counts: dict[str, int] = defaultdict(int)
    well_counts: dict[str, int] = defaultdict(int)
    scored: list[tuple[float, Candidate]] = []
    feasible = 0
    for candidate in selected:
        family_counts[_family(candidate)] += 1
        well_counts[_well(candidate)] += 1
        record = records[schedule_fingerprint(candidate.schedule)]
        if record["search_feasible"] and record["predicted_chdd_m"] is not None:
            feasible += 1
            scored.append((float(record["predicted_chdd_m"]), candidate))
    best_value, winner = max(scored, default=(baseline, None), key=lambda item: item[0])
    winner_event = _event(winner) if winner is not None else {}
    return {
        "policy": policy,
        "admitted_candidates": len(selected),
        "evaluated_candidates": len(selected),
        "feasible_candidates": feasible,
        "family_counts": dict(sorted(family_counts.items())),
        "unique_wells_admitted": sorted(well_counts),
        "well_counts": dict(sorted(well_counts.items())),
        "h14_well6_recalled": "6" in well_counts,
        "well76_recalled": "76" in well_counts,
        "best_predicted_chdd_m": best_value,
        "delta_predicted_chdd_m": best_value - baseline,
        "winner_well": winner_event.get("well_id"),
        "winner_action": winner_event.get("event_type"),
        "winner_target_rate": winner_event.get("target_rate"),
    }


def main() -> int:
    source = load_optimization_scenario(SCENARIO_PATH)
    pools: dict[int, list[Candidate]] = {}
    pool_meta: dict[str, Any] = {}
    scenario_for_eval = None
    for scope in SCOPES:
        scenario, pool, meta = _make_pool(source, scope)
        pools[scope] = pool
        scenario_for_eval = scenario_for_eval or scenario
        pool_meta[str(scope)] = meta
    assert scenario_for_eval is not None
    baseline, records = _evaluate_all(scenario_for_eval, pools)
    rows: list[dict[str, Any]] = []
    for scope, pool in pools.items():
        orders = _policy_orders(pool, POLICY_CAP)
        for policy, selected in orders.items():
            row = _summarize(policy, selected, records, baseline)
            row["scope"] = scope
            row["raw_candidates"] = pool_meta[str(scope)]["raw_candidates"]
            row["unique_candidates"] = pool_meta[str(scope)]["unique_candidates"]
            row["candidate_pool_size"] = len(pool)
            rows.append(row)
    payload = {
        "schema_version": "aios.track2.deep-research.admission-policy-audit.v1",
        "status": "COMPLETED_COMMON_POOL_POLICY_COMPARISON",
        "generated_at": now(),
        "fixed_inputs": {
            "scenario_id": source.scenario_id,
            "provider": source.provider.type,
            "seed": 42,
            "search_profile": "normal",
            "discrete_width_for_pool": 512,
            "policy_admission_cap": POLICY_CAP,
            "total_evaluation_budget": EVALUATION_BUDGET,
            "scope_points": list(SCOPES),
            "common_surrogate_evaluation": True,
        },
        "baseline_predicted_chdd_m": baseline,
        "pool_metadata": pool_meta,
        "rows": rows,
        "evaluation_cache_size": len(records),
        "interpretation": (
            "Policies are compared on the same generated schedules and the "
            "same cached surrogate evaluations within each scope. This isolates "
            "admission order from candidate-generation changes; it is predicted "
            "CHDD evidence only and does not validate physical ranking."
        ),
        "limitations": [
            "One seed, one provisional team-surrogate artifact, and one normal-profile generator.",
            "The policy variants are research controls, not production implementations.",
            "No Strict OPM replay was attempted.",
        ],
    }
    (OUT / "admission_policy_audit.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": payload["status"],
        "baseline_predicted_chdd_m": baseline,
        "evaluation_cache_size": len(records),
        "rows": rows,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
