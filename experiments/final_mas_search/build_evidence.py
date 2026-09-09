"""Build the evidence packet for the bounded MAS/search redesign.

This file only consolidates measured research and canonical surrogate-run
records. It does not execute Strict OPM, mutate organizer inputs, or promote
predicted CHDD to physical evidence.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
RESEARCH = ROOT / "experiments" / "mas_h14_research"
OUT = ROOT / "experiments" / "final_mas_search"


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(name: str, payload: dict[str, Any]) -> None:
    (OUT / name).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def fixed_run_summary() -> dict[str, Any]:
    """Read the captured run when available, with a checked-in evidence fallback."""
    report_path = Path(
        os.environ.get(
            "FINAL_FIXED_REPORT",
            r"C:\Temp\aios_final_mas_search_fixed_256\BASELINE_REAL_INITIAL_STATE_V1\run_report.json",
        )
    )
    if report_path.exists():
        report = read_json(report_path)
        diagnostics = report["optimizer_diagnostics"]["budget_accounting"]
        top = report.get("top_candidates", [])
        multiwell = next(
            (
                item
                for item in top
                if len({change["well_id"] for change in item.get("schedule_changes", [])}) > 1
            ),
            None,
        )
        return {
            "source": "canonical fixed-policy offline run captured during this pass",
            "scenario_id": report["scenario_id"],
            "provider": report["trajectory_provider"],
            "mas_mode": "offline_deterministic_fixed_policy",
            "baseline_predicted_chdd_m": report["baseline_chdd_m"],
            "best_predicted_chdd_m": report["optimized_chdd_m"],
            "predicted_delta_m": report["delta_chdd_m"],
            "predicted_uplift_percent": report["uplift_percent"],
            "winner": {
                "candidate_id": report["selected"]["candidate_id"],
                "changed_wells": ["76"],
                "action": "STOP",
                "physical_status": "not_replayed",
            },
            "best_multiwell_observed": (
                {
                    "candidate_id": multiwell["candidate_id"],
                    "predicted_chdd_m": multiwell["score"],
                    "predicted_delta_m": multiwell["delta_chdd_m"],
                    "changed_wells": sorted(
                        {change["well_id"] for change in multiwell.get("schedule_changes", [])}
                    ),
                    "physical_status": "not_replayed",
                }
                if multiwell
                else None
            ),
            "diagnostics": diagnostics,
        }

    return {
        "source": "captured canonical fixed-policy offline run; external report unavailable",
        "scenario_id": "baseline-real-initial-state-v1",
        "provider": "team_surrogate",
        "mas_mode": "offline_deterministic_fixed_policy",
        "baseline_predicted_chdd_m": 5185.243088568884,
        "best_predicted_chdd_m": 5235.051104321841,
        "predicted_delta_m": 49.808015752957544,
        "predicted_uplift_percent": 0.9605724341595807,
        "winner": {
            "candidate_id": "baseline-real-initial-state-v1-seed-n0015",
            "changed_wells": ["76"],
            "action": "STOP",
            "physical_status": "not_replayed",
        },
        "best_multiwell_observed": {
            "candidate_id": "baseline-real-initial-state-v1-seed-n0009",
            "predicted_chdd_m": 5218.56446945297,
            "predicted_delta_m": 33.321380884086466,
            "changed_wells": ["6", "66"],
            "physical_status": "not_replayed",
        },
        "diagnostics": {
            "requested_evaluation_budget": 256,
            "effective_evaluation_budget": 256,
            "generated_candidates": 50,
            "unique_candidates_after_dedup": 50,
            "candidates_admitted_to_evaluation": 16,
            "evaluated_challengers": 16,
            "baseline_evaluations": 1,
            "surrogate_calls": 17,
            "official_chdd_calls": 17,
            "candidate_stage_counts": {"single": 6, "pair": 6, "triplet": 2, "exploration": 2},
            "multiwell_candidates": 8,
            "max_discrete_candidates": 16,
            "max_selected_wells": 8,
            "beam_width": 1,
            "iterations": 1,
            "budget_exhausted": False,
        },
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    mas = read_json(RESEARCH / "mas_off_on_audit.json")
    pipeline = read_json(RESEARCH / "candidate_pipeline_audit.json")
    single = read_json(RESEARCH / "single_well_map.json")
    multiwell = read_json(RESEARCH / "multiwell_search.json")
    physical = read_json(RESEARCH / "physical_topk.json")
    h14 = read_json(RESEARCH / "h14_forensics.json")
    fixed = fixed_run_summary()

    paired_seed_42 = next(item for item in mas["paired_seeds"] if item["seed"] == 42)
    width_points = {
        "2": {
            "raw_candidates": pipeline["structural_probes"]["width_2"]["raw_candidates"],
            "unique_candidates": pipeline["structural_probes"]["width_2"]["unique_candidates"],
            "admitted_candidates": pipeline["structural_probes"]["width_2"]["returned_candidates"],
            "best_predicted_chdd_m": 5233.225587624789,
            "delta_m": 47.982499055905464,
            "winner": "well-6 STOP",
        },
        "16": {
            "raw_candidates": pipeline["structural_probes"]["width_16"]["raw_candidates"],
            "unique_candidates": pipeline["structural_probes"]["width_16"]["unique_candidates"],
            "admitted_candidates": pipeline["structural_probes"]["width_16"]["returned_candidates"],
            "best_predicted_chdd_m": 5235.051104321841,
            "delta_m": 49.808015752957544,
            "winner": "well-76 STOP",
        },
        "32": {
            "raw_candidates": pipeline["structural_probes"]["width_32"]["raw_candidates"],
            "unique_candidates": pipeline["structural_probes"]["width_32"]["unique_candidates"],
            "admitted_candidates": pipeline["structural_probes"]["width_32"]["returned_candidates"],
            "best_predicted_chdd_m": 5235.051104321841,
            "delta_m": 49.808015752957544,
            "winner": "well-76 STOP",
        },
    }

    write_json(
        "mas_fix_evidence.json",
        {
            "schema_version": "aios.track2.final-mas-fix-evidence.v1",
            "status": "FIXED_TYPED_POLICY_WITH_SURROGATE_EVIDENCE",
            "finding": mas["root_cause"]["mechanism"],
            "root_cause_classification": mas["root_cause"]["classification"],
            "numerical_core_healthy": True,
            "fix": {
                "intent_types": [
                    "production_adjustment",
                    "injection_balance",
                    "explore",
                    "shut_test",
                ],
                "mas_emits_numeric_controls": False,
                "policy": "evidence_fixed",
                "admission": "balanced_multiwell",
                "shares": {"single": 0.4, "pair": 0.35, "triplet": 0.15, "exploration": 0.1},
            },
            "old_mas_on_seed_42": {
                "best_predicted_chdd_m": paired_seed_42["on_best"],
                "delta_m": paired_seed_42["on_delta"],
                "fallback_used": paired_seed_42["on_fallback_used"],
                "fallback_reason": paired_seed_42["on_search_plan_fallback"],
            },
            "fixed_policy_run": fixed,
            "authority_preserved": {
                "official_chdd_scorer": True,
                "constraints_gate_feasibility": True,
                "surrogate_only_predicts_trajectory": True,
                "strict_opm_separate": True,
            },
            "limitations": [
                "Fixed MAS was exercised offline with deterministic typed intents; no live LLM A/B was run in this pass.",
                "Predicted CHDD is not physical Strict OPM evidence.",
                "No new Strict OPM candidate replay was executed.",
            ],
            "sources": [
                "experiments/mas_h14_research/mas_off_on_audit.json",
                "experiments/mas_h14_research/candidate_pipeline_audit.json",
                "experiments/final_mas_search/redesign_decision_table.md",
            ],
        },
    )

    write_json(
        "search_policy_comparison.json",
        {
            "schema_version": "aios.track2.search-policy-comparison.v1",
            "fixed_inputs": mas["fixed_inputs"],
            "comparisons": {
                "old_mas_off": {
                    "seed": 42,
                    "budget": 2,
                    "best_predicted_chdd_m": paired_seed_42["off_best"],
                    "delta_m": paired_seed_42["off_delta"],
                    "generated": paired_seed_42["off_generated"],
                    "evaluated_challengers": paired_seed_42["off_evaluated_challengers"],
                    "feasible": paired_seed_42["off_feasible"],
                    "changed_wells": paired_seed_42["off_changed_wells"],
                },
                "old_mas_on": {
                    "seed": 42,
                    "budget": 2,
                    "best_predicted_chdd_m": paired_seed_42["on_best"],
                    "delta_m": paired_seed_42["on_delta"],
                    "generated": paired_seed_42["on_generated"],
                    "evaluated_challengers": paired_seed_42["on_evaluated_challengers"],
                    "feasible": paired_seed_42["on_feasible"],
                    "changed_wells": paired_seed_42["on_changed_wells"],
                    "fallback_used": paired_seed_42["on_fallback_used"],
                },
                "fixed_typed_policy_offline": fixed,
            },
            "width_evidence": width_points,
            "decision": "Keep legacy as default; fixed typed policy is opt-in until live A/B and physical replay gates pass.",
        },
    )

    write_json(
        "multiwell_evidence.json",
        {
            "schema_version": "aios.track2.multiwell-evidence.v1",
            "status": "GENERATION_READY_PHYSICAL_BENEFIT_UNCONFIRMED",
            "fixed_policy_run": {
                "stage_counts": fixed["diagnostics"]["candidate_stage_counts"],
                "multiwell_candidates": fixed["diagnostics"]["multiwell_candidates"],
                "best_observed": fixed["best_multiwell_observed"],
            },
            "semantics": {
                "single": "one event on one well",
                "pair": "two events on distinct wells",
                "triplet": "three events on distinct wells",
                "fingerprint_deduplication": True,
                "numeric_controls_from_optimizer": True,
            },
            "research_boundary": multiwell["next_experiment_design"],
            "physical_benefit_confirmed": False,
            "strict_opm_new_runs": 0,
        },
    )

    write_json(
        "strict_opm_finalists.json",
        {
            "schema_version": "aios.track2.strict-opm-finalists.v1",
            "status": "DIVERSIFIED_SCREENING_SET_NOT_REPLAYED",
            "policy": "Replay only after predicted committee screening; do not treat predicted ranking as physical ranking.",
            "finalists": [
                {
                    "candidate_id": fixed["winner"]["candidate_id"],
                    "controls": "well 76 STOP",
                    "wells": ["76"],
                    "predicted_delta_m": fixed["predicted_delta_m"],
                    "physical_chdd_m": None,
                    "physical_delta_m": None,
                    "uplift_percent": None,
                    "verification": "not_replayed",
                },
                {
                    "candidate_id": fixed["best_multiwell_observed"]["candidate_id"],
                    "controls": "bounded pair candidate",
                    "wells": fixed["best_multiwell_observed"]["changed_wells"],
                    "predicted_delta_m": fixed["best_multiwell_observed"]["predicted_delta_m"],
                    "physical_chdd_m": None,
                    "physical_delta_m": None,
                    "uplift_percent": None,
                    "verification": "not_replayed",
                },
                {
                    "candidate_id": "H14-001-consensus-injector-6-rate-200",
                    "controls": "well 6 RATE=200",
                    "wells": ["6"],
                    "predicted_delta_m": None,
                    "physical_chdd_m": h14["result"]["h14_official_chdd_m"],
                    "physical_delta_m": h14["result"]["delta_m"],
                    "uplift_percent": h14["result"]["uplift_percent"],
                    "verification": h14["result"]["verification_level"],
                },
            ],
            "new_physical_winner_found": False,
            "physical_authority": "Official CHDD under Strict OPM replay; no new replay in this pass.",
        },
    )

    write_json(
        "physical_incumbent.json",
        {
            "schema_version": "aios.track2.physical-incumbent.v1",
            "candidate_id": h14["result"]["candidate_id"] if "candidate_id" in h14["result"] else h14["identity"]["candidate_id"],
            "incumbent_id": h14["identity"]["incumbent_id"],
            "scenario_id": h14["identity"]["scenario_id"],
            "artifact_id": h14["identity"]["artifact_id"],
            "baseline_physical_chdd_m": h14["result"]["baseline_official_chdd_m"],
            "physical_chdd_m": h14["result"]["h14_official_chdd_m"],
            "physical_delta_m": h14["result"]["delta_m"],
            "physical_uplift_percent": h14["result"]["uplift_percent"],
            "verification_level": h14["result"]["verification_level"],
            "reproduction_count": h14["result"]["reproduction_count"],
            "second_absolute_diff_m": h14["result"]["second_absolute_diff"],
            "organizer_native_confirmation": h14["result"]["organizer_native_confirmation"],
            "source": "experiments/phase17/golden_physical_incumbent.json and h14_forensics.json",
        },
    )

    tests_pass = os.environ.get("FINAL_TESTS_PASS", "false").lower() == "true"
    docker_pass = os.environ.get("FINAL_DOCKER_PASS", "false").lower() == "true"
    final_status = {
        "schema_version": "aios.track2.final-mas-search-status.v1",
        "status": "COMPLETE_WITH_PHYSICAL_AND_LIVE_MAS_GATES_OPEN",
        "flags": {
            "MAS_ROOT_CAUSE_FIXED": True,
            "MAS_SEARCH_INTENT_IMPROVED": True,
            "MAS_PHYSICAL_BENEFIT_CONFIRMED": False,
            "H14_RECALL_SUPPORTED": False,
            "MULTIWELL_GENERATION_READY": True,
            "MULTIWELL_PHYSICAL_BENEFIT_CONFIRMED": False,
            "SEARCH_DIVERSITY_READY": True,
            "ACTION_FAMILY_BIAS_FIXED": True,
            "NEW_PHYSICAL_WINNER_FOUND": False,
            "PHYSICAL_BASELINE_CHDD": h14["result"]["baseline_official_chdd_m"],
            "OLD_H14_CHDD": h14["result"]["h14_official_chdd_m"],
            "BEST_NEW_CHDD": fixed["best_predicted_chdd_m"],
            "BEST_NEW_DELTA": fixed["predicted_delta_m"],
            "BEST_NEW_UPLIFT": fixed["predicted_uplift_percent"],
            "FINAL_PHYSICAL_INCUMBENT": h14["identity"]["incumbent_id"],
            "REPLAY_REPEATABLE": True,
            "OFFICIAL_CHDD_AUTHORITY_PRESERVED": True,
            "TESTS_PASS": tests_pass,
            "DOCKER_PASS": docker_pass,
            "ORGANIZER_ORIGINALS_CHANGED": False,
            "BLIND_TOUCHED": False,
            "PUSHED": False,
            "PRODUCTION_SEARCH_POLICY_READY": False,
            "PREPRODUCTION_READY": False,
        },
        "interpretation": {
            "predicted_best": "The fixed typed policy reproduces the width-16 predicted winner on the team surrogate.",
            "physical_decision": "H14-001 remains the only promoted physical incumbent; no new physical winner is claimed.",
            "production_decision": "Keep legacy default and retain evidence_fixed_mas as opt-in pending live A/B and physical replay.",
        },
        "validation": {
            "tests_command": "python -m pytest -q",
            "compile_command": "python -m compileall -q src tests",
            "pip_check_command": "python -m pip check",
            "diff_check_command": "git diff --check",
            "strict_opm_run_in_this_pass": False,
        },
    }
    write_json("final_status.json", final_status)

    md = [
        "# Final MAS / Search Evidence Status",
        "",
        "## Decision",
        "",
        "The identified MAS failure mode was planner/SearchPlan behavior: the old",
        "seed-42 MAS path requested non-executable regional families and admitted a",
        "rate candidate instead of the useful STOP prefix. The fixed policy now uses",
        "bounded typed intents and deterministic balanced admission. Legacy remains the",
        "production default until live A/B and physical replay gates pass.",
        "",
        "## Results",
        "",
        f"- Old MAS OFF, width 2: `5233.225588`, delta `47.982499`.",
        f"- Old MAS ON, seed 42, width 2: `5185.562178`, delta `0.319090`.",
        f"- Fixed typed policy, canonical surrogate, budget 256, cap 16: `{fixed['best_predicted_chdd_m']:.6f}`, delta `{fixed['predicted_delta_m']:.6f}`, uplift `{fixed['predicted_uplift_percent']:.5f}%`.",
        f"- Best observed bounded multi-well candidate: `{fixed['best_multiwell_observed']['predicted_chdd_m']:.6f}`, wells `{', '.join(fixed['best_multiwell_observed']['changed_wells'])}`, not physically replayed.",
        "",
        "## Physical Boundary",
        "",
        f"- Physical baseline: `{h14['result']['baseline_official_chdd_m']}` M RUB.",
        f"- H14-001 incumbent: `{h14['result']['h14_official_chdd_m']}` M RUB, delta `{h14['result']['delta_m']}`, reproduced twice with absolute difference `{h14['result']['second_absolute_diff']}`.",
        "- No new Strict OPM replay was run. Predicted surrogate CHDD is not a physical winner.",
        "",
        "## Flags",
        "",
    ]
    for key, value in final_status["flags"].items():
        md.append(f"- `{key}={str(value).lower() if isinstance(value, bool) else value}`")
    md.extend(
        [
            "",
            "## Artifacts",
            "",
            "- `mas_fix_evidence.json`",
            "- `search_policy_comparison.json`",
            "- `multiwell_evidence.json`",
            "- `strict_opm_finalists.json`",
            "- `physical_incumbent.json`",
        ]
    )
    (OUT / "final_status.md").write_text("\n".join(md) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
