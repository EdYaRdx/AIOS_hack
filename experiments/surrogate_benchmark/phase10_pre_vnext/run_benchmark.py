"""Run the fixed pre-vNext surrogate benchmark protocol.

The script intentionally uses the existing product runtime. It does not tune
the optimizer and never invokes strict OPM. Generated run artifacts belong in
an ignored output directory; this package stores only compact summaries.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import replace
from datetime import date
from pathlib import Path
import sys
from typing import Any, Iterable


REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from aios_track2.runtime import (  # noqa: E402
    ArtifactConfig,
    HorizonConfig,
    load_optimization_scenario,
    optimize_scenario,
)


CANONICAL_SCENARIO = REPO_ROOT / "experiments" / "campaign" / "configs" / "baseline_real_initial_state_v1.json"
INITIAL_STATE_DATE = date(2007, 1, 1)


def _schedule_hash(path: Path, reported: str | None) -> str:
    return reported or hashlib.sha256(path.read_bytes()).hexdigest()


def _changed_wells(changes: Iterable[dict[str, Any]]) -> list[str]:
    return sorted({str(item["well_id"]) for item in changes if item.get("well_id") is not None})


def _case_record(
    *,
    scenario: Any,
    result: Any,
    seed: int,
    mas_enabled: bool,
    case_kind: str,
    horizon_months: int,
) -> dict[str, Any]:
    report = result.report
    diagnostics = report.diagnostics
    search_plan = report.search_plan
    changes = tuple(report.optimized.schedule_changes)
    changed_wells = _changed_wells(changes)
    return {
        "schema_version": "aios.track2.pre-vnext-benchmark-record.v1",
        "case_kind": case_kind,
        "seed": seed,
        "mas_enabled": mas_enabled,
        "run_id": report.run_id,
        "scenario_id": report.scenario_id,
        "provider": report.provider_status.get("name"),
        "artifact_id": report.optimized.provider_metadata.get("artifact_id"),
        "initial_state_date": scenario.initial_state.date.isoformat(),
        "initial_state_id": scenario.initial_state.metadata.get("initial_state_id"),
        "horizon_months": horizon_months,
        "optimization_start": report.optimization_horizon.get("start"),
        "requested_search_families": diagnostics.get("requested_search_families", []),
        "effective_search_families": diagnostics.get("effective_search_families", []),
        "requested_candidate_wells": diagnostics.get("original_candidate_wells", []),
        "effective_candidate_wells": diagnostics.get("effective_candidate_wells", []),
        "selected_regions": search_plan.get("target_regions", []),
        "selected_wells": report.mas_decision.get("selected_wells", []) if mas_enabled else [],
        "producer_delta_candidates": diagnostics.get("producer_delta_candidates", []),
        "injector_delta_candidates": diagnostics.get("injector_delta_candidates", []),
        "generated_candidates_by_family": diagnostics.get("generated_candidates_by_family", {}),
        "generated_candidates": diagnostics.get("generated_candidates", 0),
        "deduplicated_candidates": diagnostics.get("deduplicated_candidates", 0),
        "rejected_by_constraints": diagnostics.get("rejected_by_constraints", 0),
        "control_rejected": diagnostics.get("control_rejected", 0),
        "trajectory_rejected": diagnostics.get("trajectory_rejected", 0),
        "feasible_candidate_count": diagnostics.get("scored", 0),
        "evaluated_candidate_count": diagnostics.get("chdd_evaluated", 0),
        "candidates_per_second": diagnostics.get("candidates_per_second"),
        "mas_iterations": diagnostics.get("mas_iterations", 0),
        "baseline_predicted_chdd": report.baseline_chdd_m,
        "best_predicted_chdd": report.optimized_chdd_m,
        "predicted_delta": report.delta_chdd_m,
        "predicted_uplift_percent": report.uplift_percent,
        "selected_candidate_id": report.optimized.candidate_id,
        "schedule_sha256": _schedule_hash(result.schedule_path, report.schedule_hash),
        "changed_wells": changed_wells,
        "changed_well_count": len(changed_wells),
        "runtime_ms": report.runtime_ms,
        "llm_calls": report.llm_diagnostics.get("llm_calls", 0),
        "tool_calls": report.llm_diagnostics.get("tool_calls", 0),
        "search_plan_fallback_used": diagnostics.get("search_plan_fallback_used", False),
        "search_plan_fallback_reason": diagnostics.get("search_plan_fallback_reason"),
        "llm_provider_match_status": report.llm_provenance.get("provider_match_status"),
        "llm_fallback_used": report.llm_provenance.get("fallback_used", False),
    }


def run_case(
    *,
    scenario_path: Path = CANONICAL_SCENARIO,
    artifact_path: Path | None = None,
    seed: int,
    mas_enabled: bool,
    horizon_months: int,
    case_kind: str,
    run_output_root: Path,
) -> dict[str, Any]:
    base = load_optimization_scenario(scenario_path)
    horizon = HorizonConfig(INITIAL_STATE_DATE, horizon_months)
    run_id = f"phase10-{case_kind}-{'mas-on' if mas_enabled else 'mas-off'}-seed-{seed}"
    provider = base.provider
    if artifact_path is not None:
        provider = replace(provider, settings={**provider.settings, "artifact_path": str(artifact_path)})
    scenario = replace(
        base,
        run_id=run_id,
        provider=provider,
        horizon=horizon,
        evaluation_horizon=horizon,
        optimizer=replace(base.optimizer, seed=seed, total_evaluation_budget=2, max_discrete_candidates=2),
        mas=replace(
            base.mas,
            mode="live" if mas_enabled else "offline_deterministic",
            routing_mode="auto" if mas_enabled else "strict",
            allow_fallbacks=mas_enabled,
        ),
        artifacts=replace(base.artifacts, output_root=run_output_root, top_k=3),
    )
    result = optimize_scenario(scenario, collect_performance=True)
    return _case_record(
        scenario=scenario,
        result=result,
        seed=seed,
        mas_enabled=mas_enabled,
        case_kind=case_kind,
        horizon_months=horizon_months,
    )


def _write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="outputs/phase10_pre_vnext_runs", type=Path)
    parser.add_argument("--scenario-path", default=CANONICAL_SCENARIO, type=Path)
    parser.add_argument("--artifact-path", default=None, type=Path)
    parser.add_argument("--skip-live-mas", action="store_true")
    args = parser.parse_args()
    output_dir = args.output_dir if args.output_dir.is_absolute() else REPO_ROOT / args.output_dir
    scenario_path = args.scenario_path if args.scenario_path.is_absolute() else REPO_ROOT / args.scenario_path
    artifact_path = None if args.artifact_path is None else (args.artifact_path if args.artifact_path.is_absolute() else REPO_ROOT / args.artifact_path)
    run_output_root = output_dir / "runs"
    output_dir.mkdir(parents=True, exist_ok=True)
    run_output_root.mkdir(parents=True, exist_ok=True)

    ablation: list[dict[str, Any]] = []
    for seed in (42, 43, 44):
        ablation.append(
            run_case(
                scenario_path=scenario_path,
                artifact_path=artifact_path,
                seed=seed,
                mas_enabled=False,
                horizon_months=224,
                case_kind="ablation",
                run_output_root=run_output_root,
            )
        )
        if not args.skip_live_mas:
            ablation.append(
                run_case(
                    scenario_path=scenario_path,
                    artifact_path=artifact_path,
                    seed=seed,
                    mas_enabled=True,
                    horizon_months=224,
                    case_kind="ablation",
                    run_output_root=run_output_root,
                )
            )
    _write_jsonl(output_dir / "mas_ablation.jsonl", ablation)

    horizons = [
        run_case(
            scenario_path=scenario_path,
            artifact_path=artifact_path,
            seed=42,
            mas_enabled=False,
            horizon_months=months,
            case_kind="horizon",
            run_output_root=run_output_root,
        )
        for months in (12, 48, 120, 224)
    ]
    _write_jsonl(output_dir / "horizon_sensitivity.jsonl", horizons)
    print(json.dumps({"ablation_runs": len(ablation), "horizon_runs": len(horizons), "output_dir": str(output_dir)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
