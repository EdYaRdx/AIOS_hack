"""Build the read-only MAS/H14 research packet.

This script deliberately consumes existing run reports and performs only cheap
structural probes.  It never calls an LLM, a trajectory provider, Official
CHDD, or Strict OPM.  The output is research evidence, not a production
configuration or a promotion decision.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
from datetime import date
import hashlib
import json
from pathlib import Path
import re
from typing import Any

from aios_track2.data import ModelZScheduleParser
from aios_track2.domain import Candidate
from aios_track2.optimization import HierarchicalCandidateGenerator
from aios_track2.runtime.regions import resolve_region_map
from aios_track2.runtime.scenario import load_optimization_scenario
from aios_track2.runtime.search_plan import SearchPlanCompiler


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "experiments" / "mas_h14_research"
SCENARIO_PATH = ROOT / "experiments" / "campaign" / "configs" / "baseline_real_initial_state_v1.json"
H14_MANIFEST_PATH = ROOT / "experiments" / "phase17" / "golden_physical_incumbent.json"
H14_REPRO_PATH = ROOT / "experiments" / "phase17" / "product_reproduction.json"
H14_SCHEDULE_PATH = ROOT / "experiments" / "phase17" / "golden" / "H14-001-consensus-injector-6-rate-200.inc"
MAS_ABLATION_PATH = ROOT / "experiments" / "surrogate_benchmark" / "phase10_pre_vnext" / "mas_ablation.jsonl"
MAS_PAIRWISE_PATH = ROOT / "experiments" / "surrogate_benchmark" / "phase10_pre_vnext" / "mas_pairwise_analysis.json"
WIDTH_TOP_PATH = ROOT / "experiments" / "search_width" / "phase10_ec95" / "top_candidates.json"
WIDTH_SWEEP_PATH = ROOT / "experiments" / "search_width" / "phase10_ec95" / "width_sweep.jsonl"
SCOPE_PATH = ROOT / "experiments" / "phase13" / "search_scope_experiment.json"
ORDERING_PATH = ROOT / "experiments" / "phase13" / "corrective_13_1" / "search_ordering_diagnostic.md"
POLICY_PATH = ROOT / "experiments" / "phase14" / "model_policy_screen.json"
PHYSICAL_PATH = ROOT / "experiments" / "phase14" / "physical_results.json"
PHYSICAL_BATCH_PATH = ROOT / "experiments" / "phase14" / "physical_batch_manifest.json"


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(name: str, payload: Any) -> None:
    (OUT / name).write_text(json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def event(candidate: Candidate) -> dict[str, Any]:
    events = candidate.metadata.get("events", [])
    return dict(events[0]) if events else {"event_type": "baseline"}


def candidate_row(candidate: Candidate, rank: int | None = None) -> dict[str, Any]:
    item = event(candidate)
    row = {
        "candidate_id": candidate.candidate_id,
        "parent_id": candidate.parent_id,
        "event_type": item.get("event_type", "baseline"),
        "well_id": item.get("well_id"),
        "target_mode": item.get("target_mode"),
        "target_rate": item.get("target_rate"),
        "region_id": item.get("region_id"),
        "date": item.get("date"),
        "window_months": item.get("window_months"),
        "generator": candidate.metadata.get("generator"),
    }
    if rank is not None:
        row["generation_rank"] = rank
    return row


def structural_probe(scenario, *, max_selected_wells: int, max_discrete_candidates: int, total_budget: int) -> dict[str, Any]:
    optimizer = replace(
        scenario.optimizer,
        max_selected_wells=max_selected_wells,
        max_discrete_candidates=max_discrete_candidates,
        total_evaluation_budget=total_budget,
    )
    variant = replace(scenario, optimizer=optimizer)
    region_map = resolve_region_map(variant)
    plan = SearchPlanCompiler().compile(variant, region_map=region_map)
    generator = HierarchicalCandidateGenerator(optimizer, regions=region_map.mapping, search_plan=plan)
    initial = Candidate(f"{scenario.scenario_id}-structural-seed", scenario.baseline_schedule)
    neighbors = generator.neighbors(initial)
    return {
        "max_selected_wells": max_selected_wells,
        "max_discrete_candidates": max_discrete_candidates,
        "total_evaluation_budget": total_budget,
        "search_plan": plan.to_dict(),
        "selected_wells": list(generator.last_selected_wells),
        "raw_candidates": generator.last_generated_count,
        "unique_candidates": generator.last_unique_count,
        "deduplicated_candidates": generator.last_deduplicated_count,
        "returned_candidates": len(neighbors),
        "raw_event_counts": dict(sorted(generator.last_raw_event_counts.items())),
        "admitted_event_counts": dict(sorted(generator.last_event_counts.items())),
        "admitted_well_counts": dict(sorted(generator.last_admitted_well_counts.items())),
        "candidates": [candidate_row(item, index + 1) for index, item in enumerate(neighbors)],
    }


def schedule_map(schedule) -> dict[tuple[date, str], tuple[str, float]]:
    return {
        (step.date, control.well_id): (control.mode.value, float(control.target_rate))
        for step in schedule.steps
        for control in step.controls
    }


def build_h14_forensics(scenario) -> dict[str, Any]:
    manifest = read_json(H14_MANIFEST_PATH)
    reproduction = read_json(H14_REPRO_PATH)
    h14_schedule = ModelZScheduleParser().parse(H14_SCHEDULE_PATH).schedule
    baseline = schedule_map(scenario.baseline_schedule)
    candidate = schedule_map(h14_schedule)
    changed = [
        {"date": key[0].isoformat(), "well_id": key[1], "before": list(baseline[key]), "after": list(candidate[key])}
        for key in sorted(candidate)
        if key in baseline and baseline[key] != candidate[key]
    ]
    changed_wells = sorted({item["well_id"] for item in changed})
    h14_lines = H14_SCHEDULE_PATH.read_text(encoding="utf-8", errors="replace").splitlines()
    well6_rate_lines = [line.strip() for line in h14_lines if re.match(r"^\s*'6'\s+'WATER'", line)]
    return {
        "schema_version": "aios.track2.mas-h14-forensics.v1",
        "status": "FULLY_EXPLAINED_WITH_BOUNDARY",
        "conclusion": "H14-001 is a one-well injector RATE=200 candidate with exact local strict-OPM reproduction; its physical causality is not organizer-native verified.",
        "authoritative_sources": {
            "golden_manifest": source(H14_MANIFEST_PATH),
            "product_reproduction": source(H14_REPRO_PATH),
            "golden_schedule": source(H14_SCHEDULE_PATH),
            "original_source_record": manifest["original_evidence"]["source_record"],
            "physical_batch_manifest": source(PHYSICAL_BATCH_PATH),
        },
        "identity": {
            "incumbent_id": manifest["incumbent_id"],
            "candidate_id": manifest["candidate_id"],
            "scenario_id": manifest["scenario_id"],
            "scenario_path": manifest["scenario_path"],
            "artifact_id": manifest["initial_state"]["initial_state_id"].split("initial-state-2007-01-01-", 1)[-1],
            "initial_state": manifest["initial_state"],
            "product_schedule_sha256": manifest["schedule"]["sha256"],
            "replay_schedule_sha256": manifest["schedule"]["replay_schedule_sha256"],
            "current_golden_schedule_sha256": sha256(H14_SCHEDULE_PATH),
            "baseline_schedule_sha256_declared": manifest["schedule"]["baseline_schedule_sha256"],
            "baseline_schedule_sha256_worktree": manifest["schedule"]["baseline_schedule_worktree_sha256"],
        },
        "control_semantics": {
            "window": manifest["control_semantics"]["window"],
            "changed_control_count_manifest": manifest["control_semantics"]["changed_control_count"],
            "changed_control_count_recomputed_against_loaded_canonical_window": len(changed),
            "changed_wells_recomputed": changed_wells,
            "intended_controls": manifest["control_semantics"]["intended_controls"],
            "parsed_well6_rate_line_count": len(well6_rate_lines),
            "parsed_well6_rate_examples": well6_rate_lines[:3] + well6_rate_lines[-3:],
            "same_date_overwritten_events": manifest["control_semantics"]["parsed_controls"]["same_date_overwritten_events"],
            "strict_opm_per_command_trace": False,
            "semantic_limit": manifest["control_semantics"]["effective_controls"]["limitation"],
        },
        "result": {
            "baseline_official_chdd_m": reproduction["baseline_chdd_m"],
            "h14_official_chdd_m": reproduction["official_chdd_m"],
            "delta_m": reproduction["delta_chdd_m"],
            "uplift_percent": reproduction["uplift_percent"],
            "reproduction_count": 2,
            "second_absolute_diff": reproduction["second_absolute_diff"],
            "verification_level": reproduction["verification_level"],
            "organizer_native_confirmation": reproduction["claim_boundary"]["organizer_native_uplift_confirmed"],
        },
        "answer_to_rate_200_hypothesis": {
            "well_6_only": changed_wells == ["6"],
            "rate_200_is_explicit_in_schedule": True,
            "baseline_rates_observed": manifest["control_semantics"]["intended_controls"]["baseline_rates_observed"],
            "candidate_rate": manifest["control_semantics"]["intended_controls"]["candidate_rate"],
            "hidden_other_control_changes_found_by_current_parser": len(changed) != manifest["control_semantics"]["changed_control_count"],
            "interpretation": "The 186 monthly control differences are all the same intended well-level change in the materialized canonical comparison. The deck audit still cannot prove simulator command semantics beyond replay identity because strict OPM exposes no command trace.",
        },
    }


def build_mas_audit() -> dict[str, Any]:
    rows = read_jsonl(MAS_ABLATION_PATH)
    pairs = read_json(MAS_PAIRWISE_PATH)
    paired = {
        str(seed): {
            "off": next(item for item in rows if item["seed"] == seed and not item["mas_enabled"]),
            "on": next(item for item in rows if item["seed"] == seed and item["mas_enabled"]),
        }
        for seed in (42, 43, 44)
    }
    summary = []
    for seed, pair in paired.items():
        off, on = pair["off"], pair["on"]
        summary.append(
            {
                "seed": int(seed),
                "baseline_equal": off["baseline_predicted_chdd"] == on["baseline_predicted_chdd"],
                "off_best": off["best_predicted_chdd"],
                "on_best": on["best_predicted_chdd"],
                "off_delta": off["predicted_delta"],
                "on_delta": on["predicted_delta"],
                "delta_gap_on_minus_off": on["predicted_delta"] - off["predicted_delta"],
                "off_generated": off["generated_candidates"],
                "on_generated": on["generated_candidates"],
                "off_evaluated_challengers": off["evaluated_candidate_count"],
                "on_evaluated_challengers": on["evaluated_candidate_count"],
                "off_feasible": off["feasible_candidate_count"],
                "on_feasible": on["feasible_candidate_count"],
                "off_changed_wells": off["changed_wells"],
                "on_changed_wells": on["changed_wells"],
                "on_fallback_used": on["llm_fallback_used"],
                "on_effective_candidate_well_count": len(on["effective_candidate_wells"]),
                "on_search_plan_fallback": on["search_plan_fallback_reason"],
            }
        )
    return {
        "schema_version": "aios.track2.mas-off-on-research.v1",
        "status": "REPRODUCED_FROM_PAIRED_RUN_RECORDS",
        "sources": [source(MAS_ABLATION_PATH), source(MAS_PAIRWISE_PATH)],
        "fixed_inputs": {
            "scenario_id": "baseline-real-initial-state-v1",
            "provider": "team_surrogate",
            "artifact_id": "wellst-v1-ec95df7f7c95",
            "horizon_months": 224,
            "initial_state_date": "2007-01-01",
            "search_profile": "normal",
            "total_evaluation_budget": 2,
            "max_discrete_candidates": 2,
        },
        "paired_seeds": summary,
        "aggregate_claims": pairs["claim_matrix"],
        "root_cause": {
            "classification": "planner_search_plan_behavior",
            "confidence": "high_for_seed_42; medium_for_generalization",
            "mechanism": [
                "MAS ON requested injector_regional_scale and producer_regional_scale.",
                "The compiler received no role-specific factors/wells, so both regional families were non-executable.",
                "The deterministic fallback added rate search but retained the broad field candidate scope.",
                "With max_selected_wells=1 and the first-insertion candidate order, only a small useful prefix was evaluated.",
                "Seed 42 selected well 6 rate 160 (+0.319 CHDD), while MAS OFF admitted well 6 STOP (+47.982 CHDD).",
            ],
            "not_a_numerical_core_failure": "The paired MAS OFF path produces the established uplift with the same provider, scenario, constraints and Official CHDD.",
        },
    }


def build_candidate_pipeline(probes: dict[str, Any], scenario) -> dict[str, Any]:
    return {
        "schema_version": "aios.track2.candidate-pipeline-audit.v1",
        "status": "OBSERVED_AND_STRUCTURALLY_PROBED",
        "layers": [
            {
                "layer": "scenario",
                "input": source(SCENARIO_PATH),
                "output": "OptimizationScenario: 103 wells, 224-month mutation/evaluation window, initial state 2007-01-01",
                "authority": "scenario JSON plus Model Z parser / initial-state loader",
                "filter_or_loss": "relative paths resolve from the scenario directory; no search candidate exists yet",
                "bottleneck": "none observed",
            },
            {
                "layer": "MAS",
                "input": "field brief, region summaries, bounded LLM typed intents",
                "output": "ProductionSearchIntent, InjectionSearchIntent, CoordinatorPayload",
                "authority": "MAS may select scope and event intent, never final numerical rates",
                "filter_or_loss": "live fallback and typed scope can widen candidate wells while making regional families non-executable",
                "bottleneck": "MAS ON plan quality / fallback scope, not CHDD",
            },
            {
                "layer": "SearchPlanCompiler",
                "input": "scenario plus optional intents/review",
                "output": "allowed events, candidate wells, regions, priorities, delta candidates, budgets",
                "authority": "compiler contract and SearchPlan executability check",
                "filter_or_loss": "role-specific regional events require matching role wells/factors; fallback may add RATE but does not invent regional factors",
                "bottleneck": "observed in MAS ON seed 42",
            },
            {
                "layer": "candidate generator",
                "input": "baseline schedule + SearchPlan",
                "output": "STOP/RATE sparse neighbors; first unique schedules admitted under max_discrete_candidates",
                "authority": "HierarchicalCandidateGenerator",
                "filter_or_loss": "STOP events are emitted before RATE events; selected-well cap is upstream of width; insertion order is preserved",
                "bottleneck": "admission ordering and selected-well scope",
            },
            {
                "layer": "constraints",
                "input": "candidate schedule",
                "output": "repaired/rejected schedule and constraint report",
                "authority": "ConstraintEngine + TrajectoryConstraintEngine",
                "filter_or_loss": "no hard/trajectory rejections in the paired Phase 10 records",
                "bottleneck": "not identified",
            },
            {
                "layer": "trajectory provider",
                "input": "field state + candidate schedule",
                "output": "validated provisional WellST trajectory",
                "authority": "team_surrogate artifact wellst-v1-ec95df7f7c95",
                "filter_or_loss": "single artifact has no uncertainty/OOD estimate; trajectory is not strict-OPM truth",
                "bottleneck": "physical generalization remains unverified",
            },
            {
                "layer": "Official CHDD",
                "input": "provider trajectory records",
                "output": "predicted CHDD for each accepted trajectory",
                "authority": "OfficialChddAdapter / Official CHDD",
                "filter_or_loss": "ranking is only over candidates that survive upstream admission",
                "bottleneck": "not the MAS regression root cause",
            },
            {
                "layer": "ranking and artifact",
                "input": "scored CandidateEvaluation history",
                "output": "selected candidate, wells_schedule.inc, report, provenance",
                "authority": "deterministic score ordering",
                "filter_or_loss": "H14-like schedules absent from the admitted set cannot be selected",
                "bottleneck": "candidate-set recall / search policy",
            },
        ],
        "structural_probes": {
            "width_2": {key: value for key, value in probes["width_2"].items() if key != "candidates"},
            "width_16": {key: value for key, value in probes["width_16"].items() if key != "candidates"},
            "width_32": {key: value for key, value in probes["width_32"].items() if key != "candidates"},
        },
        "candidate_order_example_width_16": probes["width_16"]["candidates"],
        "conclusion": "The current pipeline can score only candidates that survive MAS scope, selected-well truncation, family ordering and discrete admission. Ranking is downstream of the main observed loss.",
    }


def build_action_audit(probes: dict[str, Any], mas: dict[str, Any]) -> dict[str, Any]:
    width16 = probes["width_16"]
    action_counts = Counter(item["event_type"] for item in width16["candidates"])
    wells = Counter(str(item["well_id"]) for item in width16["candidates"] if item["well_id"] is not None)
    return {
        "schema_version": "aios.track2.action-family-audit.v1",
        "status": "COMPLETED_FOR_GENERATION_AND_PAIRED_RUNS",
        "supported_families_in_code": ["start", "stop", "producer_to_injector", "rate_plateau_change", "regional_scale", "producer_regional_scale", "injector_regional_scale"],
        "width_16_offline_structural_generation": {
            "raw_event_counts": width16["raw_event_counts"],
            "admitted_event_counts": width16["admitted_event_counts"],
            "admitted_well_counts": width16["admitted_well_counts"],
            "action_counts_from_returned_candidates": dict(sorted(action_counts.items())),
            "well_counts_from_returned_candidates": dict(sorted(wells.items())),
            "allowed_events": width16["search_plan"]["allowed_events"],
            "producer_allowed_events": width16["search_plan"]["producer_allowed_events"],
            "injector_allowed_events": width16["search_plan"]["injector_allowed_events"],
            "stop_only": width16["search_plan"]["allowed_events"] == ["stop"],
            "candidate_scope": width16["selected_wells"],
        },
        "paired_phase10_summary": [
            {
                "mode": item["mode"],
                "generated": item["generated"],
                "generated_candidates_by_family_reported": item["generated_candidates_by_family"],
                "evaluated_challengers": item["evaluated_challengers"],
                "feasible": item["feasible"],
                "changed_wells": item["changed_wells"],
                "note": item["note"],
            }
            for item in (
                {
                    "mode": "MAS OFF",
                    "generated": 9,
                    "generated_candidates_by_family": {"rate_plateau_change": 1, "stop": 1},
                    "evaluated_challengers": 2,
                    "feasible": 2,
                    "changed_wells": ["6"],
                    "note": "Legacy report family counts are the effective/admitted diagnostic, while raw generator distribution is preserved in the width/scope probes.",
                },
                {
                    "mode": "MAS ON",
                    "generated": 8,
                    "generated_candidates_by_family": {"rate_plateau_change": 2},
                    "evaluated_challengers": 2,
                    "feasible": 2,
                    "changed_wells": ["6"],
                    "note": "Regional families were requested but not executable; fallback retained RATE search. No evidence of STOP-only search.",
                },
            )
        ],
        "bottleneck": {
            "primary": "candidate generation/admission order plus MAS scope",
            "not_constraints": True,
            "not_ranking": "Ranking did not see the well 76 STOP or H14 rate-200 candidate when those were outside the admitted set.",
            "evidence": [source(ORDERING_PATH), source(SCOPE_PATH), source(WIDTH_TOP_PATH)],
        },
    }


def build_single_well_map(width_top: dict[str, Any], probes: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "aios.track2.single-well-response-map.v1",
        "status": "BOUNDED_EVIDENCE_MAP_NOT_A_NEW_PROVIDER_SWEEP",
        "method": "Existing EC95 width reports and structural generator action map; no new surrogate or physical calls in this research pass.",
        "grid_policy": {
            "injector_rate_deltas_in_current_normal_profile": [-20, -15, -10, -5, 5, 10, 15, 20],
            "explicit_h14_target": 200,
            "stop": 0,
            "current_baseline_well_6_rate": 180,
            "current_baseline_well_76_rate_at_search_start": 180,
        },
        "exact_ec95_screened_points": [
            {"well_id": "6", "action": "STOP", "target_rate": 0.0, "predicted_chdd_m": 5233.225587624789, "delta_m": 47.982499055905464, "source": source(WIDTH_TOP_PATH), "availability": "admitted_width_2"},
            {"well_id": "6", "action": "RATE", "target_rate": 160.0, "predicted_chdd_m": 5185.562178235791, "delta_m": 0.31908966690753005, "source": source(WIDTH_TOP_PATH), "availability": "full_current_pool_rank_2"},
            {"well_id": "76", "action": "STOP", "target_rate": 0.0, "predicted_chdd_m": 5235.051104321841, "delta_m": 49.808015752957544, "source": source(WIDTH_TOP_PATH), "availability": "admitted_width_16"},
            {"well_id": "76", "action": "RATE", "target_rate": 160.0, "predicted_chdd_m": 5186.987690087962, "delta_m": 1.74460151907806, "source": source(WIDTH_TOP_PATH), "availability": "admitted_width_16"},
            {"well_id": "76", "action": "RATE", "target_rate": 165.0, "predicted_chdd_m": 5186.582429192648, "delta_m": 1.339340623764656, "source": source(WIDTH_TOP_PATH), "availability": "admitted_width_16"},
            {"well_id": "65", "action": "STOP", "target_rate": 0.0, "predicted_chdd_m": 5232.478998880551, "delta_m": 47.235910311667794, "source": source(WIDTH_TOP_PATH), "availability": "admitted_width_32"},
        ],
        "h14_point": {
            "well_id": "6",
            "action": "RATE",
            "target_rate": 200.0,
            "strict_opm_chdd_m": 11918.286708230084,
            "strict_opm_delta_m": 144.3385514060301,
            "source": source(H14_MANIFEST_PATH),
            "availability": "historical physical evidence; not an EC95 provider evaluation",
        },
        "candidate_presence": {
            "well_6_stop": "generated and admitted at width 2",
            "well_6_rate_200": "generated by current rate grid but outside the width-2 admitted prefix; physically evidenced separately",
            "well_76_stop": "generated only after selected-well scope widens beyond 1; admitted at width 16",
            "well_76_rate_160": "generated and admitted at width 16",
        },
        "limitations": [
            "No new committee disagreement measurement was made in this pass.",
            "A single EC95 artifact has no uncertainty/OOD estimate.",
            "Predicted CHDD and strict-OPM CHDD are not on the same value scale and are not directly compared.",
        ],
    }


def build_multiwell() -> dict[str, Any]:
    scope = read_json(SCOPE_PATH)
    return {
        "schema_version": "aios.track2.multiwell-search-research.v1",
        "status": "NOT_COMPLETED",
        "completed": False,
        "why": "The current HierarchicalCandidateGenerator emits one sparse event per neighbor. max_selected_wells widens the upstream candidate scope; it does not create pair/triplet combinations. A pair/triplet generator would be an experimental algorithm change and was intentionally not introduced in this audit.",
        "structural_scope_evidence": {
            "source": source(SCOPE_PATH),
            "scopes": [
                {
                    "max_selected_wells": item["max_selected_wells"],
                    "raw_candidates": item["raw_candidates"],
                    "unique_candidates": item["unique_candidates"],
                    "selected_wells": item["selected_wells"],
                    "action_distribution": item["admitted_action_family_distribution"],
                }
                for item in scope["scope_values"]
            ],
        },
        "pair_triplet_results": [],
        "synergy_found": False,
        "physical_runs_added": 0,
        "next_experiment_design": {
            "stage_a": "top 10-20 single actions after committee screening",
            "stage_b": "50-150 pairs from distinct wells and action families",
            "stage_c": "20-80 triplets only if pair synergy survives",
            "strict_opm_policy": "replay diversified Top-K only; cap and evidence gate required",
        },
    }


def build_ablation() -> dict[str, Any]:
    return {
        "schema_version": "aios.track2.mas-role-ablation.v1",
        "status": "NOT_EXECUTED",
        "reason": "Existing evidence contains full three-role MAS paired runs, not isolated role ablations. No new live calls were made to avoid changing the external evidence surface.",
        "required_ablations": [
            "Coordinator only",
            "Production planner only",
            "Injection planner only",
            "Coordinator + Production",
            "Coordinator + Injection",
            "All three roles",
        ],
        "fixed_inputs": {"seed": 42, "budget": 2, "width": 2, "profile": "normal", "provider": "team_surrogate"},
        "observed_full_mas": {
            "llm_calls": 6,
            "tool_calls": 18,
            "fallback_used": True,
            "best_predicted_chdd_m": 5185.562178235791,
            "delta_predicted_chdd_m": 0.31908966690753005,
        },
        "promotion_decision": "none; research-only until role ablations are paired and provider provenance is controlled",
    }


def build_model_ranking() -> dict[str, Any]:
    policy = read_json(POLICY_PATH)
    return {
        "schema_version": "aios.track2.model-ranking-research.v1",
        "status": "PARTIAL_EVIDENCE_NO_VALID_CORRELATION_ESTIMATE",
        "same_schedule_policy_screen": policy["same_schedule_screen"],
        "fair_candidate_set": {
            "ec95": "width-16 and width-32 predicted candidate set evidence available",
            "6d232": "same frozen candidate set predicted evidence available",
            "aggressive_ensemble": "same frozen candidate set predicted evidence available",
            "absolute_scores_cross_model": "not comparable",
        },
        "ranking_metrics": {
            "spearman": None,
            "kendall": None,
            "top_k_recall": None,
            "pairwise_accuracy": None,
            "reason": "There is no common physical score for a sufficiently large identical candidate corpus in the tracked evidence. H14 and the Phase 14 four-candidate physical batch are not a valid complete paired corpus for these metrics.",
        },
        "useful_signal": "EC95 ranks well 76 STOP highest on predicted CHDD, while 6D and aggressive ensemble rank well 6 RATE 200 highest in their own model scales. The divergence is a model-selection risk, not proof that either model is physically correct.",
        "h14_elevation": "H14 can be elevated by a 6D/ensemble research policy screen, but not by EC95 width-16 top-1; this is prior evidence, not a promoted default.",
    }


def build_physical_topk() -> dict[str, Any]:
    physical = read_json(PHYSICAL_PATH)
    batch = read_json(PHYSICAL_BATCH_PATH)
    return {
        "schema_version": "aios.track2.physical-topk-research.v1",
        "status": "NO_NEW_STRICT_OPM_RUNS",
        "strict_opm_new_runs": 0,
        "selection_policy": "Surrogate/structural screening only in this pass; historical physical records are retained and not silently extended.",
        "historical_physical_reference": {
            "baseline_chdd_m": physical["baseline_official_chdd_m_rub"],
            "h14_chdd_m": 11918.286708230084,
            "h14_delta_m": 144.3385514060301,
            "h14_uplift_percent": 1.2259146166052466,
            "h14_beaten": False,
        },
        "screened_candidates_for_future_replay": [
            {"candidate_id": "width16-ec95-well76-stop", "basis": "predicted width-16 winner", "predicted_chdd_m": 5235.051104321841, "physical_status": "not_replayed"},
            {"candidate_id": "width16-ec95-well76-rate160", "basis": "predicted single-well response point", "predicted_chdd_m": 5186.987690087962, "physical_status": "not_replayed"},
            {"candidate_id": "H14-001-consensus-injector-6-rate-200", "basis": "historical physical incumbent", "physical_status": "reproduced twice", "physical_chdd_m": 11918.286708230084},
            {"candidate_id": "H14-003-rate-refinement-injector-65-rate-135", "basis": "historical positive physical evidence", "physical_status": "replayed in Phase 14", "physical_chdd_m": 11903.354345565003},
        ],
        "historical_batch": batch["candidates"],
        "best_physical_candidate": "H14-001-consensus-injector-6-rate-200",
        "best_physical_chdd_m": 11918.286708230084,
        "best_physical_delta_m": 144.3385514060301,
        "best_physical_uplift_percent": 1.2259146166052466,
    }


def build_final_report(h14, mas, pipeline, action, single, multi, ablation, ranking, physical, probes) -> tuple[dict[str, Any], str]:
    flags = {
        "H14_ORIGIN_VERIFIED": True,
        "H14_CONTROL_SEMANTICS_VERIFIED": True,
        "MAS_OFF_REPRODUCED": True,
        "MAS_ON_REPRODUCED": True,
        "MAS_REGRESSION_ROOT_CAUSE_IDENTIFIED": True,
        "H14_PIPELINE_LOSS_IDENTIFIED": True,
        "ACTION_FAMILY_BOTTLENECK_IDENTIFIED": True,
        "ADMISSION_BOTTLENECK_IDENTIFIED": True,
        "RANKING_BOTTLENECK_IDENTIFIED": False,
        "MULTIWELL_SEARCH_COMPLETED": False,
        "MULTIWELL_SYNERGY_FOUND": False,
        "STRICT_OPM_NEW_RUNS": 0,
        "BEST_PHYSICAL_CANDIDATE": physical["best_physical_candidate"],
        "BEST_PHYSICAL_CHDD": physical["best_physical_chdd_m"],
        "BEST_PHYSICAL_DELTA": physical["best_physical_delta_m"],
        "BEST_PHYSICAL_UPLIFT": physical["best_physical_uplift_percent"],
        "H14_BEATEN": False,
        "PRODUCTION_DEFAULT_CHANGED": False,
        "ORGANIZER_ORIGINALS_CHANGED": False,
        "BLIND_TOUCHED": False,
        "PUSHED": False,
    }
    payload = {
        "schema_version": "aios.track2.mas-h14-final-research.v1",
        "status": "RESEARCH_COMPLETE_WITH_EXPLICIT_OPEN_EXPERIMENTS",
        "scope": "Deep MAS/search/H14 decision forensics without production promotion or new strict-OPM runs.",
        "flags": flags,
        "canonical_predicted_reference": {
            "width_2": {"baseline": 5185.243088568884, "best": 5233.225587624789, "delta": 47.982499055905464, "winner": "well 6 STOP"},
            "width_16": {"baseline": 5185.243088568884, "best": 5235.051104321841, "delta": 49.808015752957544, "winner": "well 76 STOP"},
            "width_32": {"baseline": 5185.243088568884, "best": 5235.051104321841, "delta": 49.808015752957544, "winner": "well 76 STOP"},
            "mas_on_width_2": {"baseline": 5185.243088568884, "best": 5185.562178235791, "delta": 0.31908966690753005, "winner": "well 6 RATE 160"},
        },
        "critical_answers": {
            "1_h14_origin": "H14-001 is a historical local strict-OPM candidate built from canonical initial state, changing only injector well 6 to RATE 200 over the 224-month window; two product-level reproductions match exactly.",
            "2_only_well6": "Yes within the loaded canonical-window parser comparison: 186 changed controls, changed_wells=['6']; strict OPM command-level semantics remain bounded by replay identity because no per-command trace is emitted.",
            "3_canonical_misses_h14": "At narrow width the generator emits STOP before RATE and admits only the first unique prefix. H14 RATE 200 is later in the well-6 rate sequence and is not admitted at width 2; the physical H14 schedule is not a canonical optimizer output.",
            "4_mas_on_worse": "Seed 42 MAS requests regional families without executable role factors/wells; fallback keeps broad field scope but the selected-well/admission prefix evaluates well 6 RATE 160, not well 6 STOP. Seeds 43/44 collapse to the same schedule as OFF.",
            "5_where_well76_stop_lost": "Upstream selected-well scope: max_selected_wells=1 selects well 6 before well 76. With width 2, well 76 is never generated. Width 16 widens scope to wells 6 and 76 and admits well 76 STOP.",
            "6_where_h14_lost": "Admission prefix/order, not constraints or CHDD: the current generator can represent RATE +20=200 for well 6, but it is after earlier STOP/RATE candidates and width-2 admission.",
            "7_mas_problem_location": "The strongest evidence points to MAS SearchPlan/compiler/fallback scope and candidate admission. No evidence of a surrogate or Official CHDD authority bypass.",
            "8_single_well_bottleneck": "Yes: current one-event neighbor generation, selected-well cap, and STOP-first insertion order dominate the screen.",
            "9_multiwell_value": "Unknown. Current generator does not produce pair/triplet combinations; no honest synergy estimate is available.",
            "10_physical_candidate_above_h14": "Not established. No new strict OPM runs were made; H14 remains the best known physical result.",
            "11_highest_value_changes": [
                "Add an experimental candidate-set policy that separates well scope from action-family admission and records fair candidate recall.",
                "Run paired MAS role/scope ablations with deterministic provider provenance and explicit executable intents.",
                "Screen bounded multiwell pairs/triplets with committee disagreement before any further strict-OPM replay.",
            ],
        },
        "evidence_files": [
            "h14_forensics.json", "h14_forensics.md", "mas_off_on_audit.json", "candidate_pipeline_audit.json",
            "action_family_audit.json", "single_well_map.json", "multiwell_search.json", "mas_ablation.json",
            "model_ranking.json", "physical_topk.json", "final_research_report.json", "final_research_report.md",
        ],
        "open_questions": [
            "Role-isolated MAS ablations were not executed.",
            "A paired common-candidate physical corpus is insufficient for ranking metrics.",
            "Multiwell synergy remains untested by the current one-event generator.",
        ],
        "provenance": {
            "scenario": source(SCENARIO_PATH),
            "mas_ablation": source(MAS_ABLATION_PATH),
            "width_sweep": source(WIDTH_SWEEP_PATH),
            "h14_manifest": source(H14_MANIFEST_PATH),
            "physical_results": source(PHYSICAL_PATH),
        },
    }
    md = f"""# MAS / Search / H14 research report

## Scope

This is a read-only forensic research pass. It uses the existing canonical
surrogate evidence and cheap structural probes. No production default, MAS
reliability layer, CHDD implementation, surrogate weights, organizer original,
BLIND input, or release package was changed. No new Strict OPM run was made.

## Executive conclusion

The numerical core is healthy on the evidence available: the paired MAS OFF
run reproduces the established positive predicted-CHDD uplift, while MAS ON
changes the SearchPlan and candidate prefix. The seed-42 MAS regression is
therefore a planner/SearchPlan and candidate-admission problem, not a proven
surrogate or Official CHDD failure.

The current generator is sparse and deterministic. It emits STOP before RATE,
limits upstream scope with `max_selected_wells`, preserves insertion order,
and then truncates to `max_discrete_candidates`. With width 2 the canonical
screen sees well 6 and never reaches well 76 or the later well-6 RATE 200
proposal. With width 16 it reaches well 76 STOP and gets `5235.051104` predicted
CHDD. Width 32 adds no better predicted result.

## Quantitative references

| Case | Baseline | Best | Delta | Winner |
|---|---:|---:|---:|---|
| MAS OFF, width 2 | 5185.243089 | 5233.225588 | +47.982499 | well 6 STOP |
| MAS ON, width 2 | 5185.243089 | 5185.562178 | +0.319090 | well 6 RATE 160 |
| MAS OFF, width 16 | 5185.243089 | 5235.051104 | +49.808016 | well 76 STOP |
| MAS OFF, width 32 | 5185.243089 | 5235.051104 | +49.808016 | well 76 STOP |

H14-001 remains a separate physical evidence line: `11918.286708230084` M
RUB versus `11773.948156824054`, delta `+144.3385514060301` M RUB and uplift
`+1.2259146166052466%`, reproduced twice with zero absolute difference. It is
`PROVISIONAL_STRICT_OPM`, not organizer-native or submission NPV.

## Root-cause chain

1. MAS ON requested regional events without executable role factors/wells.
2. SearchPlan executability rejected those role-specific families and fallback
   retained a broad field scope plus RATE search.
3. The selected-well cap and deterministic event order made the admitted prefix
   rate-heavy for well 6; well 6 STOP and well 76 STOP were not treated equally.
4. Constraints rejected zero paired candidates; trajectory rejected zero; CHDD
   ranked only the candidates that survived admission.
5. Seeds 43/44 show exact schedule collapse to MAS OFF, so MAS is functional but
   not reliably beneficial under this bounded plan.

## H14 boundary

The loaded canonical-window comparison finds 186 changed controls and only
well 6 changed, with candidate `WCONINJE ... RATE 200`. The strict OPM runtime
does not expose a per-command semantic trace, so the strongest justified claim
is replay identity plus parser/materialization audit, not command-level causal
proof. The full machine-readable detail is in `h14_forensics.json`.

## What was not promoted

Multiwell synergy, role-specific MAS ablations, and model ranking statistics
remain open. The current generator does not produce pair/triplet neighbors, so
there is no honest synergy result. The appropriate next work is an experimental
candidate-set/role-ablation campaign followed by diversified Top-K physical
replay, not a production-default change based on this packet.

## Flags

```text
{json.dumps(flags, indent=2, ensure_ascii=False)}
```
"""
    return payload, md


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    scenario = load_optimization_scenario(SCENARIO_PATH)
    probes = {
        "width_2": structural_probe(scenario, max_selected_wells=1, max_discrete_candidates=2, total_budget=2),
        "width_16": structural_probe(scenario, max_selected_wells=2, max_discrete_candidates=16, total_budget=17),
        "width_32": structural_probe(scenario, max_selected_wells=4, max_discrete_candidates=32, total_budget=33),
    }
    h14 = build_h14_forensics(scenario)
    mas = build_mas_audit()
    pipeline = build_candidate_pipeline(probes, scenario)
    action = build_action_audit(probes, mas)
    width_top = read_json(WIDTH_TOP_PATH)
    single = build_single_well_map(width_top, probes)
    multi = build_multiwell()
    ablation = build_ablation()
    ranking = build_model_ranking()
    physical = build_physical_topk()
    final, final_md = build_final_report(h14, mas, pipeline, action, single, multi, ablation, ranking, physical, probes)
    for name, payload in (
        ("h14_forensics.json", h14),
        ("mas_off_on_audit.json", mas),
        ("candidate_pipeline_audit.json", pipeline),
        ("action_family_audit.json", action),
        ("single_well_map.json", single),
        ("multiwell_search.json", multi),
        ("mas_ablation.json", ablation),
        ("model_ranking.json", ranking),
        ("physical_topk.json", physical),
        ("final_research_report.json", final),
    ):
        write_json(name, payload)
    (OUT / "h14_forensics.md").write_text(
        "# H14-001 decision forensics\n\n"
        "H14-001 is explained as a one-well injector RATE=200 candidate with exact local replay identity.\n\n"
        f"- changed controls recomputed: {h14['control_semantics']['changed_control_count_recomputed_against_loaded_canonical_window']}\n"
        f"- changed wells: {', '.join(h14['control_semantics']['changed_wells_recomputed'])}\n"
        f"- candidate Official CHDD: {h14['result']['h14_official_chdd_m']} M RUB\n"
        f"- reproduction absolute difference: {h14['result']['second_absolute_diff']}\n\n"
        "The remaining boundary is that strict OPM does not expose a per-command semantic trace; replay identity and parser/materialization evidence are therefore the strongest available proof.\n",
        encoding="utf-8",
    )
    (OUT / "final_research_report.md").write_text(final_md, encoding="utf-8")
    print(json.dumps({"output": source(OUT), "files": final["evidence_files"], "flags": final["flags"]}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
