"""One-command acceptance workflow for an isolated surrogate artifact.

The workflow deliberately sits outside the normal optimization path.  It
validates a candidate artifact, runs the existing product provider and
economic authority, and writes evidence without copying weights or changing
the current champion.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
from time import perf_counter
from typing import Any, Callable, Iterable, Mapping

from aios_track2.data import ModelZScheduleParser
from aios_track2.constraints import ConstraintEngine
from aios_track2.domain import Candidate
from aios_track2.economics import OfficialChddAdapter
from aios_track2.optimization import CandidateEvaluator
from aios_track2.simulator import TrajectoryProvider, TrajectoryValidator

from .optimize import optimize_scenario
from .providers import build_trajectory_provider
from .scenario import OptimizationScenario, ProviderConfig, load_optimization_scenario
from .search_presets import resolve_search_preset


CANONICAL_SCENARIO = Path("experiments/campaign/configs/baseline_real_initial_state_v1.json")
CHAMPION_ARTIFACT_ID = "wellst-v1-ec95df7f7c95"
CHAMPION_WIDE16_BEST = 5235.051104321839
CHAMPION_NARROW_BASELINE = 5185.243088568884
CHAMPION_PHYSICAL_REFERENCE = 11773.948156824054
_ARTIFACT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_REQUIRED_FILES = (
    "manifest.json",
    "metrics.json",
    "model_config.json",
    "model_state_dict.pt",
    "normalization.json",
    "runtime_context.json",
    "runtime_context.npz",
)


class SurrogateAcceptanceError(RuntimeError):
    """Raised for invalid acceptance inputs, never for model quality claims."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _read_object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path.name} must contain a JSON object")
    return value


def _git_sha(root: Path) -> str | None:
    try:
        return subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _safe_artifact_id(value: object) -> str:
    candidate = str(value or "invalid-artifact")
    return candidate if _ARTIFACT_ID.fullmatch(candidate) else "invalid-artifact"


def _public_manifest(manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Keep arbitrary artifact metadata from becoming an output exfiltration path."""
    public: dict[str, Any] = {}
    for key in (
        "schema_version",
        "artifact_id",
        "architecture_id",
        "feature_schema_version",
        "target_schema_version",
        "checkpoint_sha256",
        "model_config_hash",
        "normalization_hash",
        "dataset_manifest_hash",
        "split_manifest_hash",
        "seed",
        "runtime_context",
    ):
        if key in manifest:
            public[key] = manifest[key]
    metadata = manifest.get("metadata")
    if isinstance(metadata, Mapping):
        public["metadata"] = {
            key: metadata[key]
            for key in ("dataset_version", "fidelity", "training_git_commit", "product_git_commit")
            if key in metadata
        }
    return public


def validate_surrogate_artifact(artifact_path: str | Path) -> dict[str, Any]:
    """Validate identity, hashes and required files without importing torch.

    Full model/config compatibility is checked by the existing
    ``TeamSurrogateTrajectoryProvider`` when the workflow creates it.  Keeping
    this first stage framework-free makes malformed artifacts diagnosable even
    on machines without the optional ML runtime.
    """

    path = Path(artifact_path).expanduser().resolve()
    result: dict[str, Any] = {
        "path": str(path),
        "artifact_id": None,
        "artifact_sha256": None,
        "required_files": list(_REQUIRED_FILES),
        "missing_files": [],
        "file_hashes": {},
        "manifest": {},
        "artifact_valid": False,
        "errors": [],
    }
    if not path.is_dir():
        result["errors"] = ["artifact path is not a directory"]
        return result
    missing = [name for name in _REQUIRED_FILES if not (path / name).is_file()]
    result["missing_files"] = missing
    if missing:
        result["errors"] = [f"missing required artifact files: {', '.join(missing)}"]
        return result
    try:
        manifest = _read_object(path / "manifest.json")
        result["manifest"] = _public_manifest(manifest)
        result["artifact_id"] = (
            manifest.get("artifact_id")
            if isinstance(manifest.get("artifact_id"), str) and _ARTIFACT_ID.fullmatch(manifest["artifact_id"])
            else None
        )
        if not isinstance(manifest.get("artifact_id"), str) or not _ARTIFACT_ID.fullmatch(manifest["artifact_id"]):
            raise ValueError("artifact_id is missing or unsafe")
        if manifest.get("schema_version") != "aios.track2.wellst-artifact.v1":
            raise ValueError("unsupported artifact schema")
        required_identity = (
            "architecture_id",
            "feature_schema_version",
            "target_schema_version",
            "checkpoint_sha256",
            "model_config_hash",
            "normalization_hash",
            "dataset_manifest_hash",
            "split_manifest_hash",
        )
        missing_identity = [name for name in required_identity if not manifest.get(name)]
        if missing_identity:
            raise ValueError(f"manifest identity is incomplete: {', '.join(missing_identity)}")
        for name in _REQUIRED_FILES:
            result["file_hashes"][name] = {
                "sha256": _sha256(path / name),
                "size": (path / name).stat().st_size,
            }
        if result["file_hashes"]["model_state_dict.pt"]["sha256"] != manifest.get("checkpoint_sha256"):
            raise ValueError("checkpoint sha256 mismatch")
        config = _read_object(path / "model_config.json")
        normalization = _read_object(path / "normalization.json")
        if hashlib.sha256(_canonical_json(config)).hexdigest() != manifest.get("model_config_hash"):
            raise ValueError("model config sha256 mismatch")
        if hashlib.sha256(_canonical_json(normalization)).hexdigest() != manifest.get("normalization_hash"):
            raise ValueError("normalization sha256 mismatch")
        runtime_hashes = manifest.get("runtime_context")
        if not isinstance(runtime_hashes, Mapping):
            raise ValueError("runtime context hashes are missing")
        if result["file_hashes"]["runtime_context.json"]["sha256"] != runtime_hashes.get("json_sha256"):
            raise ValueError("runtime context JSON sha256 mismatch")
        if result["file_hashes"]["runtime_context.npz"]["sha256"] != runtime_hashes.get("arrays_sha256"):
            raise ValueError("runtime context arrays sha256 mismatch")
        result["artifact_sha256"] = hashlib.sha256(
            _canonical_json({name: result["file_hashes"][name]["sha256"] for name in _REQUIRED_FILES})
        ).hexdigest()
        result["artifact_valid"] = True
    except (OSError, TypeError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
        result["errors"] = [str(exc)]
    return result


def _metadata(root: Path, scenario_path: Path, scenario: OptimizationScenario, *, provider: str, preset: str | None, seed: int, budget: int, width: int, fidelity: str) -> dict[str, Any]:
    return {
        "git_sha": _git_sha(root),
        "scenario_path": scenario_path.relative_to(root).as_posix() if scenario_path.is_relative_to(root) else str(scenario_path),
        "scenario_sha256": _sha256(scenario_path),
        "scenario_id": scenario.scenario_id,
        "initial_state_sha256": scenario.initial_state.metadata.get("state_hash"),
        "provider": provider,
        "preset": preset,
        "seed": seed,
        "requested_evaluation_budget": budget,
        "search_width": width,
        "economic_authority": "OfficialChddAdapter/Official CHDD",
        "fidelity": fidelity,
        "physical_verification_required": True,
    }


def _result_row(payload: Mapping[str, Any], *, preset: str, seed: int, budget: int) -> dict[str, Any]:
    diagnostics = payload.get("optimizer_diagnostics", {})
    accounting = diagnostics.get("budget_accounting", {}) if isinstance(diagnostics, Mapping) else {}
    selected = payload.get("selected", {})
    changes = payload.get("candidate_change_summary", ())
    changed_wells = sorted(
        {
            str(item.get("well_id"))
            for item in changes
            if isinstance(item, Mapping) and item.get("well_id") is not None
        }
    ) if isinstance(changes, (list, tuple)) else []
    return {
        "schema_version": "aios.track2.surrogate-acceptance-benchmark.v1",
        "run_id": payload.get("run_id"),
        "preset": preset,
        "seed": seed,
        "requested_evaluation_budget": budget,
        "effective_evaluation_budget": accounting.get("effective_evaluation_budget"),
        "search_width": accounting.get("max_discrete_candidates"),
        "max_selected_wells": accounting.get("max_selected_wells"),
        "baseline_predicted_chdd": payload.get("baseline_chdd_m"),
        "best_predicted_chdd": payload.get("optimized_chdd_m"),
        "delta_predicted_chdd": payload.get("delta_chdd_m"),
        "delta_predicted_percent": payload.get("delta_chdd_percent"),
        "selected_candidate_id": selected.get("candidate_id") if isinstance(selected, Mapping) else None,
        "selected_wells": changed_wells,
        "diagnostics": {
            key: diagnostics.get(key)
            for key in (
                "generated_candidates",
                "unique_candidates_after_dedup",
                "candidates_admitted_to_evaluation",
                "evaluation_budget_used",
                "sent_to_provider",
                "chdd_evaluated",
                "budget_exhausted",
                "candidate_wells_considered",
            )
        },
        "beam_width": accounting.get("beam_width", diagnostics.get("beam_width")),
        "iterations": accounting.get("iterations", diagnostics.get("iterations")),
        "runtime_ms": payload.get("runtime_ms"),
        "schedule_hash": payload.get("schedule_hash"),
        "provider": payload.get("trajectory_provider"),
        "fidelity": payload.get("provider_status", {}).get("provenance") if isinstance(payload.get("provider_status"), Mapping) else None,
        "economic_authority": payload.get("official_chdd_authority"),
    }


def _write_json(path: Path, value: Mapping[str, Any]) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n", encoding="utf-8")


def _write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True, default=str) + "\n" for row in rows),
        encoding="utf-8",
    )


def _gate(*, artifact_valid: bool, schema_compatible: bool, full_horizon: bool, runtime_acceptable: bool, benchmark_executed: bool, hard_negatives_executed: bool, ranking: bool, false_positives: bool, no_major_regression: bool) -> dict[str, Any]:
    flags = {
        "ARTIFACT_VALID": artifact_valid,
        "SCHEMA_COMPATIBLE": schema_compatible,
        "FULL_HORIZON_ACCEPTED": full_horizon,
        "RUNTIME_ACCEPTABLE": runtime_acceptable,
        "BENCHMARK_EXECUTED": benchmark_executed,
        "HARD_NEGATIVES_EXECUTED": hard_negatives_executed,
        "RANKING_BETTER_OR_EQUAL": ranking,
        "FALSE_POSITIVES_ACCEPTABLE": false_positives,
        "NO_MAJOR_REGRESSION": no_major_regression,
        "PHYSICAL_VERIFICATION_REQUIRED": True,
    }
    if not artifact_valid or not schema_compatible:
        recommendation = "REJECT"
    elif not all(flags[name] for name in ("FULL_HORIZON_ACCEPTED", "BENCHMARK_EXECUTED", "HARD_NEGATIVES_EXECUTED")):
        recommendation = "INCONCLUSIVE"
    else:
        # Predicted CHDD is deliberately insufficient for promotion.  The
        # physical gate remains open even when every software gate passes.
        recommendation = "HOLD"
    return {"flags": flags, "recommendation": recommendation}


def _summary(report: Mapping[str, Any]) -> str:
    gate = report["promotion_gate"]
    identity = report["artifact_identity"]
    lines = [
        "# Surrogate acceptance summary",
        "",
        f"- Artifact: `{identity.get('artifact_id') or 'unknown'}`",
        f"- Recommendation: **{gate['recommendation']}**",
        f"- Artifact valid: `{gate['flags']['ARTIFACT_VALID']}`; schema compatible: `{gate['flags']['SCHEMA_COMPATIBLE']}`",
        f"- Full horizon: `{gate['flags']['FULL_HORIZON_ACCEPTED']}`; benchmarks: `{gate['flags']['BENCHMARK_EXECUTED']}`; hard negatives: `{gate['flags']['HARD_NEGATIVES_EXECUTED']}`",
        "- Economic authority: `OfficialChddAdapter/Official CHDD`",
        "- Physical verification remains required; predicted CHDD never auto-promotes an artifact.",
        "",
        "## Benchmarks",
        "",
        "| Preset | Seed | Width | Baseline predicted CHDD | Best predicted CHDD | Delta |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in report.get("benchmarks", []):
        lines.append(
            f"| {row.get('preset')} | {row.get('seed')} | {row.get('search_width')} | {row.get('baseline_predicted_chdd')} | {row.get('best_predicted_chdd')} | {row.get('delta_predicted_chdd')} |"
        )
    if report.get("errors"):
        lines.extend(["", "## Errors", "", *[f"- {error}" for error in report["errors"]]])
    return "\n".join(lines) + "\n"


def run_surrogate_acceptance(
    artifact_path: str | Path,
    *,
    repo_root: str | Path | None = None,
    output_root: str | Path = "outputs/surrogate_acceptance",
    scenario_path: str | Path | None = None,
    provider_factory: Callable[[Path], TrajectoryProvider] | None = None,
    artifact_validator: Callable[[str | Path], Mapping[str, Any]] | None = None,
    now: Callable[[], datetime] | None = None,
) -> dict[str, Any]:
    """Run artifact acceptance and persist a stable, secret-free evidence set."""

    root = Path(repo_root or Path.cwd()).resolve()
    artifact = Path(artifact_path).expanduser().resolve()
    output_base = Path(output_root).expanduser()
    if not output_base.is_absolute():
        output_base = (root / output_base).resolve()
    if output_base == artifact or output_base.is_relative_to(artifact):
        raise SurrogateAcceptanceError("acceptance output must not be inside the artifact directory")
    identity = dict((artifact_validator or validate_surrogate_artifact)(artifact))
    artifact_id = _safe_artifact_id(identity.get("artifact_id"))
    output_dir = output_base / artifact_id
    output_dir.mkdir(parents=True, exist_ok=True)
    scenario_file = Path(scenario_path or (root / CANONICAL_SCENARIO)).expanduser()
    if not scenario_file.is_absolute():
        scenario_file = (root / scenario_file).resolve()
    errors: list[str] = []
    benchmarks: list[dict[str, Any]] = []
    hard_negative_rows: list[dict[str, Any]] = []
    compatibility: dict[str, Any] = {"schema_compatible": False, "provider_metadata": {}, "errors": []}
    full_horizon: dict[str, Any] = {"accepted": False, "expected_wells": 103, "expected_months": 224}
    provider: TrajectoryProvider | None = None
    scenario: OptimizationScenario | None = None
    artifact_valid = bool(identity.get("artifact_valid"))
    schema_compatible = False
    fidelity = "unknown"
    generated_at = (now or (lambda: datetime.now(timezone.utc)))().isoformat()

    if not artifact_valid:
        errors.extend(str(item) for item in identity.get("errors", ["artifact validation failed"]))
    elif not scenario_file.is_file():
        errors.append(f"canonical scenario not found: {scenario_file}")
    else:
        try:
            scenario = load_optimization_scenario(scenario_file)
            provider = (
                provider_factory(artifact)
                if provider_factory is not None
                else build_trajectory_provider(ProviderConfig("team_surrogate", {"artifact_path": str(artifact), "device": "cpu"}))
            )
            status = provider.status()
            provider_metadata = getattr(provider, "provider_metadata", None)
            metadata = provider_metadata() if callable(provider_metadata) else {}
            compatibility["provider_metadata"] = dict(metadata) if isinstance(metadata, Mapping) else {}
            compatibility["provider_status"] = {
                "available": status.available,
                "authoritative": status.authoritative,
                "provenance": status.provenance.value,
                "detail": status.detail,
            }
            fidelity = str(compatibility["provider_metadata"].get("fidelity", status.provenance.value))
            schema_compatible = bool(status.available and provider.name == "team_surrogate")
            compatibility["schema_compatible"] = schema_compatible
            if not schema_compatible:
                raise SurrogateAcceptanceError("provider did not expose the team_surrogate contract")
            trajectory = provider.predict(scenario.initial_state, scenario.baseline_schedule)
            validation = TrajectoryValidator().validate(
                trajectory,
                expected_well_ids=scenario.baseline_schedule.well_ids,
                expected_dates=tuple(step.date for step in scenario.baseline_schedule.steps),
                expected_provider=provider.name,
                expected_provenance=provider.provenance,
                expected_units=getattr(provider, "trajectory_units", None),
            )
            full_horizon = {
                "accepted": bool(validation.valid and validation.actual_point_count == 103 * 224),
                "expected_wells": 103,
                "expected_months": 224,
                "expected_point_count": 103 * 224,
                "actual_point_count": validation.actual_point_count,
                "provider": validation.provider,
                "provenance": validation.provenance,
            }
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            errors.append(message)
            compatibility["errors"] = [message]

    if provider is not None and scenario is not None and full_horizon.get("accepted"):
        benchmark_root = output_dir / "runtime_runs"
        for preset, seed in (
            ("benchmark_narrow", 42),
            ("recommended_wide_16", 42),
            ("benchmark_narrow", 43),
            ("benchmark_narrow", 44),
        ):
            started = perf_counter()
            try:
                preset_config = resolve_search_preset(preset)
                run_scenario = replace(
                    scenario,
                    run_id=f"surrogate-acceptance-{artifact_id}-{preset}-seed-{seed}",
                    optimizer=replace(
                        preset_config.apply(scenario.optimizer),
                        total_evaluation_budget=256,
                        seed=seed,
                    ),
                    artifacts=replace(scenario.artifacts, output_root=benchmark_root),
                )
                result = optimize_scenario(
                    run_scenario,
                    provider=provider,
                    collect_performance=True,
                    search_preset=preset,
                )
                row = _result_row(result.payload, preset=preset, seed=seed, budget=256)
                row["acceptance_runtime_ms"] = (perf_counter() - started) * 1000.0
                benchmarks.append(row)
            except Exception as exc:
                errors.append(f"benchmark {preset}/seed {seed}: {type(exc).__name__}: {exc}")

        # Historical Phase 9 hard negatives are evaluated through the current
        # provider when their audited schedules are available.  Their labels
        # remain historical strict-OPM evidence, never independent vNext test
        # data or an automatic promotion signal.
        hard_negative_file = root / "experiments" / "surrogate_handoff" / "phase9_campaign_01" / "campaign_candidates.jsonl"
        try:
            evaluator = CandidateEvaluator(
                provider,
                ConstraintEngine(scenario.constraints),
                OfficialChddAdapter(runtime_config=scenario.economic),
                risk_config=scenario.risk,
                evaluation_start=scenario.evaluation_horizon.start,
                evaluation_end=scenario.evaluation_horizon.end,
            )
            baseline_value = next(
                (row.get("baseline_predicted_chdd") for row in benchmarks if row.get("preset") == "benchmark_narrow" and row.get("seed") == 42),
                None,
            )
            if hard_negative_file.is_file():
                for line in hard_negative_file.read_text(encoding="utf-8").splitlines():
                    historical = json.loads(line)
                    schedule_path = root / str(historical.get("schedule_path", ""))
                    item: dict[str, Any] = {
                        "hypothesis_id": historical.get("hypothesis_id"),
                        "schedule_path": str(schedule_path),
                        "historical_strict_opm_delta": historical.get("strict_opm_delta_vs_baseline_m"),
                        "split_role": "historical_campaign_evidence",
                        "independent_evaluation": False,
                        "executed": False,
                    }
                    if schedule_path.is_file():
                        parsed = ModelZScheduleParser().parse(schedule_path)
                        evaluation = evaluator.evaluate(
                            Candidate(str(historical.get("hypothesis_id", "hard-negative")), parsed.schedule),
                            scenario.initial_state,
                        )
                        item.update(
                            {
                                "executed": True,
                                "status": evaluation.status.value,
                                "predicted_chdd": evaluation.predicted_chdd_m,
                                "predicted_delta": (
                                    evaluation.predicted_chdd_m - baseline_value
                                    if evaluation.predicted_chdd_m is not None and baseline_value is not None
                                    else None
                                ),
                                "failure_type": evaluation.failure_type,
                                "trajectory_validated": evaluation.trajectory_validated,
                            }
                        )
                    hard_negative_rows.append(item)
        except Exception as exc:
            errors.append(f"hard-negative evaluation: {type(exc).__name__}: {exc}")

    expected_benchmarks = 4
    benchmark_executed = len(benchmarks) == expected_benchmarks
    executable_hard_negatives = [
        row for row in hard_negative_rows
        if "<" not in str(row.get("schedule_path", ""))
    ]
    hard_negatives_executed = bool(executable_hard_negatives) and all(
        bool(row.get("executed")) for row in executable_hard_negatives
    )
    runtime_acceptable = benchmark_executed and all(
        isinstance(row.get("acceptance_runtime_ms"), (int, float)) and row["acceptance_runtime_ms"] < 300_000
        for row in benchmarks
    )
    wide = next((row for row in benchmarks if row.get("preset") == "recommended_wide_16" and row.get("seed") == 42), {})
    ranking = isinstance(wide.get("best_predicted_chdd"), (int, float)) and wide["best_predicted_chdd"] >= CHAMPION_WIDE16_BEST
    false_positives = bool(hard_negative_rows) and all(
        not (
            isinstance(row.get("predicted_delta"), (int, float))
            and isinstance(row.get("historical_strict_opm_delta"), (int, float))
            and row["predicted_delta"] > 0
            and row["historical_strict_opm_delta"] < 0
        )
        for row in hard_negative_rows
        if row.get("executed")
    )
    narrow = next((row for row in benchmarks if row.get("preset") == "benchmark_narrow" and row.get("seed") == 42), {})
    no_major_regression = isinstance(narrow.get("baseline_predicted_chdd"), (int, float)) and narrow["baseline_predicted_chdd"] >= CHAMPION_NARROW_BASELINE - 1e-6
    gate = _gate(
        artifact_valid=artifact_valid,
        schema_compatible=schema_compatible,
        full_horizon=bool(full_horizon.get("accepted")),
        runtime_acceptable=runtime_acceptable,
        benchmark_executed=benchmark_executed,
        hard_negatives_executed=hard_negatives_executed,
        ranking=ranking,
        false_positives=false_positives,
        no_major_regression=no_major_regression,
    )
    metadata = _metadata(
        root,
        scenario_file,
        scenario,
        provider="team_surrogate",
        preset="recommended_wide_16",
        seed=42,
        budget=256,
        width=16,
        fidelity=fidelity,
    ) if scenario is not None else {
        "git_sha": _git_sha(root),
        "provider": "team_surrogate",
        "economic_authority": "OfficialChddAdapter/Official CHDD",
        "physical_verification_required": True,
    }
    report: dict[str, Any] = {
        "schema_version": "aios.track2.surrogate-acceptance.v1",
        "generated_at": generated_at,
        "artifact_identity": identity,
        "metadata": metadata,
        "compatibility": compatibility,
        "full_horizon": full_horizon,
        "benchmarks": benchmarks,
        "hard_negative_summary": {
            "count": len(hard_negative_rows),
            "executed_count": sum(bool(row.get("executed")) for row in hard_negative_rows),
            "independent_evaluation": False,
            "train_used_status": "not_claimed; historical campaign evidence only",
        },
        "comparison_vs_champion": {
            "champion_artifact_id": CHAMPION_ARTIFACT_ID,
            "candidate_artifact_id": identity.get("artifact_id"),
            "champion_wide16_best_predicted_chdd": CHAMPION_WIDE16_BEST,
            "candidate_wide16_best_predicted_chdd": wide.get("best_predicted_chdd"),
            "ranking_better_or_equal": ranking,
            "physical_reference_chdd": CHAMPION_PHYSICAL_REFERENCE,
            "physical_verification_required": True,
        },
        "promotion_gate": gate,
        "recommendation": gate["recommendation"],
        "errors": errors,
    }
    _write_json(output_dir / "artifact_identity.json", identity)
    _write_json(output_dir / "compatibility.json", compatibility)
    _write_jsonl(output_dir / "benchmark_results.jsonl", benchmarks)
    _write_jsonl(output_dir / "hard_negative_results.jsonl", hard_negative_rows)
    _write_json(output_dir / "comparison_vs_champion.json", report["comparison_vs_champion"])
    _write_json(output_dir / "acceptance_report.json", report)
    (output_dir / "acceptance_summary.md").write_text(_summary(report), encoding="utf-8")
    report["output_dir"] = str(output_dir)
    return report


__all__ = [
    "CANONICAL_SCENARIO",
    "CHAMPION_ARTIFACT_ID",
    "SurrogateAcceptanceError",
    "run_surrogate_acceptance",
    "validate_surrogate_artifact",
]
