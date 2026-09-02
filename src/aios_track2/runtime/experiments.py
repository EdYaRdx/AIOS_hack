from __future__ import annotations

from dataclasses import dataclass, replace
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from typing import Any, Iterable

from .optimize import optimize_scenario
from .scenario import ArtifactConfig, MasConfig, ProviderConfig, load_optimization_scenario


@dataclass(frozen=True, slots=True)
class ExperimentSpec:
    experiment_id: str
    scenario: str | Path
    provider: str = "synthetic_mock"
    seed: int | None = None
    budget: int | None = None
    profile: str | None = None
    mas_enabled: bool = False
    output_root: str | Path = "outputs/experiments"


def run_experiment(spec: ExperimentSpec, *, repo_root: str | Path | None = None) -> dict[str, Any]:
    root = Path(repo_root or Path.cwd()).resolve()
    scenario = load_optimization_scenario(root / spec.scenario if not Path(spec.scenario).is_absolute() else spec.scenario)
    optimizer = scenario.optimizer
    if spec.seed is not None:
        optimizer = replace(optimizer, seed=spec.seed)
    if spec.budget is not None:
        optimizer = replace(optimizer, total_evaluation_budget=spec.budget)
    if spec.profile is not None:
        optimizer = replace(optimizer, search_profile=spec.profile)
    artifacts = replace(scenario.artifacts, output_root=Path(spec.output_root) / spec.experiment_id)
    mode = "live" if spec.mas_enabled else "offline_deterministic"
    scenario = replace(
        scenario,
        provider=ProviderConfig(spec.provider, scenario.provider.settings if spec.provider == scenario.provider.type else {}),
        optimizer=optimizer,
        mas=replace(scenario.mas, mode=mode),
        artifacts=artifacts,
        run_id=spec.experiment_id,
    )
    result = optimize_scenario(scenario, collect_performance=True)
    payload = result.to_dict()
    diagnostics = payload.get("optimizer_diagnostics", {})
    artifact = payload.get("provider_status", {}).get("artifact", {})
    record = {
        "schema_version": "aios.track2.experiment-record.v1",
        "experiment_id": spec.experiment_id,
        "timestamp": payload.get("timestamp") or datetime.now(timezone.utc).isoformat(),
        "product_commit": _git_commit(root),
        "artifact_id": artifact.get("artifact_id"),
        "artifact_hash_reference": artifact.get("checkpoint_sha256") or artifact.get("artifact_id"),
        "scenario": payload.get("scenario_inspector", {"scenario_id": scenario.scenario_id}),
        "provider": payload.get("trajectory_provider"),
        "seed": scenario.optimizer.seed,
        "profile": scenario.optimizer.search_profile.value,
        "budget": scenario.optimizer.total_evaluation_budget,
        "mas_mode": "on" if spec.mas_enabled else "off",
        "baseline_npv_m": payload.get("baseline_npv_m"),
        "optimized_npv_m": payload.get("optimized_npv_m"),
        "delta_npv_m": payload.get("delta_npv_m"),
        "uplift_percent": payload.get("uplift_percent"),
        "generated_candidates": diagnostics.get("generated_candidates", 0),
        "deduplicated_candidates": diagnostics.get("deduplicated_candidates", 0),
        "control_rejects": diagnostics.get("control_rejected", diagnostics.get("rejected_by_constraints", 0)),
        "trajectory_rejects": diagnostics.get("trajectory_rejected", 0),
        "unknown_constraints": payload.get("constraint_summary", {}).get("unknown_constraints", []),
        "evaluated_candidates": diagnostics.get("evaluation_budget_used", 0),
        "chdd_evaluations": diagnostics.get("chdd_evaluated", 0),
        "runtime_ms": payload.get("runtime_ms"),
        "candidates_per_second": diagnostics.get("candidates_per_second", 0.0),
        "fidelity": artifact.get("fidelity", payload.get("provider_status", {}).get("provenance")),
        "validation_state": payload.get("validation_status"),
        "scenario_config_hash": payload.get("scenario_config_hash"),
        "schedule_hash": payload.get("schedule_hash"),
    }
    path = Path(spec.output_root) / spec.experiment_id
    path.mkdir(parents=True, exist_ok=True)
    (path / "record.json").write_text(json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    export_experiment_csv((record,), path / "records.csv")
    return record


def export_experiment_csv(records: Iterable[dict[str, Any]], path: str | Path) -> Path:
    rows = list(records)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fields = sorted({key for row in rows for key in row})
    with target.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False, sort_keys=True) if isinstance(value, (dict, list)) else value for key, value in row.items()})
    return target


def _git_commit(root: Path) -> str | None:
    try:
        return subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
