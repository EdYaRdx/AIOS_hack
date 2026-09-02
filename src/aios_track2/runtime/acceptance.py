from __future__ import annotations

from dataclasses import replace
from datetime import date
from pathlib import Path
from time import perf_counter
from typing import Any

from aios_track2.data import ModelZScheduleParser

from .optimize import optimize_scenario
from .scenario import HorizonConfig, ProviderConfig, _materialize_schedule_window, load_optimization_scenario


def build_full_horizon_scenario(
    *,
    repo_root: str | Path | None = None,
    output_root: str | Path = "outputs/runs",
    provider_type: str = "synthetic_mock",
):
    root = Path(repo_root or Path.cwd()).resolve()
    base = load_optimization_scenario(root / "configs" / "kt2_surrogate_demo.json")
    source = root / "external" / "organizer" / "model_z" / "original" / "extracted" / "Model_Z" / "Model_Z_sch.inc"
    parsed = ModelZScheduleParser().parse(source)
    start = date(2007, 1, 1)
    months = 224
    schedule = _materialize_schedule_window(
        parsed.schedule,
        tuple(item.well_id for item in parsed.locations),
        start,
        months,
        "model-z-full-horizon-acceptance",
        missing_well_mode="shut",
    )
    optimizer = replace(
        base.optimizer,
        beam_width=1,
        iterations=1,
        max_discrete_candidates=2,
        max_regions=1,
        max_selected_wells=1,
        total_evaluation_budget=2,
        continuous_population=0,
        continuous_iterations=0,
    )
    return replace(
        base,
        scenario_id=f"{base.scenario_id}-full-horizon",
        run_id=f"{base.scenario_id}-full-horizon-{provider_type}",
        baseline_schedule=schedule,
        horizon=HorizonConfig(start, months),
        evaluation_horizon=HorizonConfig(start, months),
        # The source baseline itself contains historical producer-to-injector
        # conversions. Keep those controls admissible for this scale smoke;
        # unresolved organizer limits remain explicit in the report.
        constraints=replace(base.constraints, allow_producer_to_injector_conversion=True),
        provider=ProviderConfig(provider_type, {}),
        optimizer=optimizer,
        artifacts=replace(base.artifacts, output_root=Path(output_root)),
        source_path="configs/kt2_surrogate_demo.json",
    )


def run_full_horizon_acceptance(
    *,
    repo_root: str | Path | None = None,
    output_root: str | Path = "outputs/runs",
    provider_type: str = "synthetic_mock",
) -> dict[str, Any]:
    started = perf_counter()
    preparation_started = perf_counter()
    scenario = build_full_horizon_scenario(
        repo_root=repo_root,
        output_root=output_root,
        provider_type=provider_type,
    )
    scenario_preparation_ms = (perf_counter() - preparation_started) * 1000.0
    result = optimize_scenario(scenario, collect_performance=True)
    payload = result.to_dict()
    diagnostics = payload.get("optimizer_diagnostics", {})
    artifact = payload.get("provider_status", {}).get("artifact", {})
    elapsed_ms = (perf_counter() - started) * 1000.0
    product_runtime_ready = bool(
        payload.get("accepted_by_pipeline")
        and payload.get("schedule_parseback", {}).get("supported_subset_match")
    )
    current_surrogate_ready = provider_type == "team_surrogate" and product_runtime_ready
    return {
        "schema_version": "aios.track2.full-horizon-acceptance.v1",
        "status": "PASSED" if product_runtime_ready else "FAILED",
        "full_horizon_product_runtime_ready": product_runtime_ready,
        "full_horizon_current_surrogate_ready": current_surrogate_ready,
        "blocker": None if provider_type != "team_surrogate" or current_surrogate_ready else "INITIAL_STATE",
        "provider": provider_type,
        "well_count": len(scenario.baseline_schedule.well_ids),
        "schedule_steps": len(scenario.baseline_schedule.steps),
        "trajectory_points_expected": len(scenario.baseline_schedule.well_ids) * len(scenario.baseline_schedule.steps),
        "trajectory_points_validated": payload.get("selected", {}).get("trajectory_validated", False),
        "baseline_npv_m": payload.get("baseline_npv_m"),
        "optimized_npv_m": payload.get("optimized_npv_m"),
        "delta_npv_m": payload.get("delta_npv_m"),
        "schedule_parseback": payload.get("schedule_parseback", {}),
        "artifact": artifact,
        "performance": {
            "scenario_preparation_ms": scenario_preparation_ms,
            "phase_timings_ms": diagnostics.get("phase_timings", {}),
            "runtime_ms": result.report.runtime_ms or elapsed_ms,
            "candidates_per_second": diagnostics.get("candidates_per_second", 0.0),
            "generated_candidates": diagnostics.get("generated_candidates", 0),
            "deduplicated_candidates": diagnostics.get("deduplicated_candidates", 0),
            "control_rejected": diagnostics.get("control_rejected", 0),
            "trajectory_rejected": diagnostics.get("trajectory_rejected", 0),
            "evaluated_candidates": diagnostics.get("evaluation_budget_used", 0),
            "chdd_evaluated": diagnostics.get("chdd_evaluated", 0),
        },
        "initial_state": dict(scenario.initial_state.metadata),
    }
