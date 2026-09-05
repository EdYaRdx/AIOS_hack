"""Run the Phase 12 same-schedule surrogate comparison.

The script generates the canonical wide-16 schedules once, persists a
model-independent CandidateSet, and replays that set through each configured
trajectory provider. Historical rows are filtered to schedules with valid
strict-OPM evidence; invalid or missing rows remain visible in the corpus
manifest but never become ranking truth.

This is a screening/evidence tool. OfficialChddAdapter remains the only
economic authority, predicted values are not physical verification, and OPM
is never invoked here.
"""

from __future__ import annotations

import argparse
from dataclasses import replace
from datetime import date
import hashlib
import json
from pathlib import Path
import sys
from typing import Any, Iterable, Mapping


REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from aios_track2.data import ModelZScheduleParser  # noqa: E402
from aios_track2.constraints import ConstraintEngine  # noqa: E402
from aios_track2.domain import Candidate  # noqa: E402
from aios_track2.economics import OfficialChddAdapter  # noqa: E402
from aios_track2.optimization import CandidateEvaluator, HierarchicalCandidateGenerator  # noqa: E402
from aios_track2.runtime import CandidateSet, load_optimization_scenario  # noqa: E402
from aios_track2.runtime.providers import build_trajectory_provider  # noqa: E402
from aios_track2.runtime.regions import resolve_region_map  # noqa: E402
from aios_track2.runtime.scenario import ProviderConfig  # noqa: E402
from aios_track2.runtime.search_plan import SearchPlanCompiler, ensure_executable_search_plan  # noqa: E402
from aios_track2.runtime.search_presets import resolve_search_preset  # noqa: E402


CANONICAL_SCENARIO = REPO_ROOT / "experiments" / "campaign" / "configs" / "baseline_real_initial_state_v1.json"
CHAMPION_ARTIFACT = REPO_ROOT / "artifacts" / "team_surrogate" / "model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42"
CHALLENGER_ARTIFACT = REPO_ROOT / "artifacts" / "team_surrogate" / "wellst-v1-6d2320a08a0a"
ENSEMBLE_ROOT = REPO_ROOT / "artifacts" / "team_surrogate" / "aggressive_vnext_ensemble_20260905"
ENSEMBLE_MEMBERS = ("seed07", "seed17", "seed42")
HISTORICAL_CANDIDATES = REPO_ROOT / "experiments" / "surrogate_handoff" / "phase9_campaign_01" / "campaign_candidates.jsonl"


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n"


def _write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_json(value), encoding="utf-8")


def _provider_configs() -> dict[str, ProviderConfig]:
    return {
        "ec95": ProviderConfig("team_surrogate", {"artifact_path": str(CHAMPION_ARTIFACT), "device": "cpu"}),
        "6d232": ProviderConfig(
            "team_surrogate_challenger", {"artifact_path": str(CHALLENGER_ARTIFACT), "device": "cpu"}
        ),
        "aggressive_vnext_ensemble": ProviderConfig(
            "team_surrogate_ensemble",
            {
                "artifact_paths": [str(ENSEMBLE_ROOT / member) for member in ENSEMBLE_MEMBERS],
                "device": "cpu",
            },
        ),
    }


def _schedule_hash(schedule: Any) -> str:
    payload = [
        [step.date.isoformat(), control.well_id, control.mode.value, float(control.target_rate), control.control_mode]
        for step in schedule.steps
        for control in step.controls
    ]
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _changed_wells(baseline: Any, schedule: Any) -> list[str]:
    before = {
        (step.date, control.well_id): (control.mode.value, float(control.target_rate))
        for step in baseline.steps
        for control in step.controls
    }
    after = {
        (step.date, control.well_id): (control.mode.value, float(control.target_rate))
        for step in schedule.steps
        for control in step.controls
    }
    return sorted(
        {
            well_id
            for key, value in after.items()
            if before.get(key) != value
            for well_id in (key[1],)
        }
    )


def build_frozen_candidate_set(scenario: Any) -> tuple[Any, CandidateSet, dict[str, Any]]:
    preset = resolve_search_preset("recommended_wide_16")
    wide = replace(
        scenario,
        optimizer=replace(preset.apply(scenario.optimizer), total_evaluation_budget=256, seed=42),
    )
    region_map = resolve_region_map(wide)
    requested = SearchPlanCompiler().compile(wide, region_map=region_map)
    resolution = ensure_executable_search_plan(wide, requested)
    generator = HierarchicalCandidateGenerator(
        wide.optimizer,
        regions=region_map.mapping,
        search_plan=resolution.effective_plan,
    )
    baseline = Candidate(f"{wide.scenario_id}-seed", wide.baseline_schedule)
    candidates = generator.neighbors(baseline)
    candidate_set = CandidateSet.from_candidates(
        scenario_id=wide.scenario_id,
        scenario_identity={
            "scenario_config_sha256": hashlib.sha256(CANONICAL_SCENARIO.read_bytes()).hexdigest(),
            "initial_state_date": wide.initial_state.date.isoformat(),
            "initial_state_hash": wide.initial_state.metadata.get("state_hash"),
            "well_count": len(wide.baseline_schedule.well_ids),
            "horizon_months": len(wide.baseline_schedule.steps),
        },
        search_preset="recommended_wide_16",
        seed=42,
        generator_config={
            "max_discrete_candidates": wide.optimizer.max_discrete_candidates,
            "max_selected_wells": wide.optimizer.max_selected_wells,
            "beam_width": wide.optimizer.beam_width,
            "iterations": wide.optimizer.iterations,
            "raw_generated_candidates": generator.last_generated_count,
            "unique_candidates": generator.last_unique_count,
            "admitted_candidates": len(candidates),
            "allowed_events": [event.value for event in resolution.effective_plan.allowed_events],
        },
        candidates=candidates,
        baseline_schedule=wide.baseline_schedule,
    )
    manifest = {
        "schema_version": "aios.track2.phase12.frozen-candidate-set.v1",
        "candidate_set_id": candidate_set.candidate_set_id,
        "candidate_count": len(candidate_set.candidates),
        "raw_generated_candidates": generator.last_generated_count,
        "unique_candidates": generator.last_unique_count,
        "admitted_candidates": len(candidates),
        "baseline_schedule_sha256": candidate_set.baseline_schedule_hash,
        "search_plan": resolution.effective_plan.to_dict(),
        "search_plan_resolution": resolution.to_dict(),
        "schedule_sha256": [_schedule_hash(candidate.schedule) for candidate in candidates],
        "changed_wells": [_changed_wells(wide.baseline_schedule, candidate.schedule) for candidate in candidates],
        "economic_authority": "OfficialChddAdapter/Official CHDD",
        "physical_verification": "not run by this script",
    }
    return wide, candidate_set, manifest


def _member_scores(provider: Any, chdd: OfficialChddAdapter, candidate_id: str) -> list[float]:
    trajectories = getattr(provider, "last_member_trajectories", ())
    values = []
    for index, trajectory in enumerate(trajectories):
        result = chdd.evaluate(chdd.records_from_trajectory(trajectory), name=f"{candidate_id}-member-{index}")
        values.append(float(result.total_chdd_m))
    return values


def _evaluation_row(evaluation: Any, baseline: Any, provider: Any, chdd: OfficialChddAdapter) -> dict[str, Any]:
    value = evaluation.predicted_chdd_m
    baseline_value = baseline.predicted_chdd_m
    row = {
        "candidate_id": evaluation.candidate.candidate_id,
        "status": evaluation.status.value,
        "predicted_chdd_m": value,
        "predicted_delta_m": value - baseline_value if value is not None and baseline_value is not None else None,
        "sign": 1 if value is not None and baseline_value is not None and value > baseline_value else -1 if value is not None and baseline_value is not None and value < baseline_value else 0,
        "changed_wells": _changed_wells(baseline.candidate.schedule, evaluation.candidate.schedule),
        "schedule_sha256": _schedule_hash(evaluation.candidate.schedule),
        "trajectory_validated": evaluation.trajectory_validated,
        "failure_type": evaluation.failure_type,
        "provider": provider.name,
        "artifact_id": evaluation.trajectory.metadata.get("artifact_id") if evaluation.trajectory else None,
        "disagreement": evaluation.trajectory.metadata.get("ensemble_disagreement") if evaluation.trajectory else None,
        "member_predicted_chdd_m": _member_scores(provider, chdd, evaluation.candidate.candidate_id),
    }
    return row


def score_candidate_set(scenario: Any, candidate_set: CandidateSet) -> dict[str, Any]:
    results: dict[str, Any] = {}
    for model_id, provider_config in _provider_configs().items():
        provider = build_trajectory_provider(provider_config)
        chdd = OfficialChddAdapter(runtime_config=scenario.economic)
        evaluator = CandidateEvaluator(
            provider,
            ConstraintEngine(scenario.constraints),
            chdd,
            risk_config=scenario.risk,
            evaluation_start=scenario.evaluation_horizon.start,
            evaluation_end=scenario.evaluation_horizon.end,
        )
        baseline = evaluator.evaluate(Candidate(f"{scenario.scenario_id}-baseline-{model_id}", scenario.baseline_schedule), scenario.initial_state)
        rows = [_evaluation_row(baseline, baseline, provider, chdd)]
        for candidate in candidate_set.replay():
            evaluation = evaluator.evaluate(candidate, scenario.initial_state)
            rows.append(_evaluation_row(evaluation, baseline, provider, chdd))
        ranked = sorted(rows[1:], key=lambda row: (-(row["predicted_delta_m"] if row["predicted_delta_m"] is not None else float("-inf")), row["candidate_id"]))
        for rank, row in enumerate(ranked, start=1):
            row["rank"] = rank
        results[model_id] = {
            "model_id": model_id,
            "provider": provider.name,
            "provider_status": provider.status().detail,
            "baseline": rows[0],
            "candidates": rows[1:],
            "ranked_candidates": ranked,
            "selected_candidate_id": ranked[0]["candidate_id"] if ranked else rows[0]["candidate_id"],
            "provider_calls": getattr(provider, "invocation_count", None),
            "economic_authority": "OfficialChddAdapter/Official CHDD",
            "prediction_is_physical": False,
        }
    return results


def _historical_rows() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    all_rows: list[dict[str, Any]] = []
    compatible: list[dict[str, Any]] = []
    for line in HISTORICAL_CANDIDATES.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        schedule_path = REPO_ROOT / str(row.get("schedule_path", ""))
        item = {
            "candidate_id": row.get("candidate_id"),
            "hypothesis_id": row.get("hypothesis_id"),
            "candidate_family": row.get("candidate_family"),
            "changed_wells": row.get("effective_opm_changed_wells", []),
            "action_family": row.get("candidate_family"),
            "initial_state_identity": "initial-state-2007-01-01-wellst-v1-ec95df7f7c95",
            "replay_semantics": row.get("semantic_status"),
            "strict_opm_chdd_m": row.get("strict_opm_chdd_m"),
            "strict_opm_delta_m": row.get("strict_opm_delta_vs_baseline_m"),
            "evidence_level": row.get("fidelity"),
            "used_in_train": False,
            "independent_evaluation": False,
            "semantic_validity": row.get("parseback", {}).get("supported_subset_match") is True,
            "strict_opm_replayed": row.get("strict_opm_replayed") is True,
            "schedule_path": str(schedule_path),
            "schedule_available": schedule_path.is_file(),
        }
        all_rows.append(item)
        if item["strict_opm_replayed"] and item["schedule_available"] and item["semantic_validity"]:
            compatible.append(item)
    return compatible, {
        "schema_version": "aios.track2.phase12.historical-corpus.v1",
        "source": str(HISTORICAL_CANDIDATES.relative_to(REPO_ROOT)).replace("\\", "/"),
        "all_item_count": len(all_rows),
        "compatible_physical_item_count": len(compatible),
        "independent_evaluation": False,
        "train_usage": "not claimed",
        "items": all_rows,
    }


def _rank(values: list[float]) -> list[float]:
    ordered = sorted((value, index) for index, value in enumerate(values))
    ranks = [0.0] * len(values)
    index = 0
    while index < len(ordered):
        end = index + 1
        while end < len(ordered) and ordered[end][0] == ordered[index][0]:
            end += 1
        average = (index + 1 + end) / 2.0
        for _, original in ordered[index:end]:
            ranks[original] = average
        index = end
    return ranks


def _pearson(left: list[float], right: list[float]) -> float | None:
    if len(left) < 2:
        return None
    left_mean = sum(left) / len(left)
    right_mean = sum(right) / len(right)
    left_centered = [value - left_mean for value in left]
    right_centered = [value - right_mean for value in right]
    denominator = (sum(value * value for value in left_centered) * sum(value * value for value in right_centered)) ** 0.5
    return sum(a * b for a, b in zip(left_centered, right_centered, strict=True)) / denominator if denominator else 0.0


def _ranking_metrics(predicted: list[float], truth: list[float], disagreements: list[float] | None = None) -> dict[str, Any]:
    count = len(predicted)
    pairs = [(i, j) for i in range(count) for j in range(i + 1, count) if truth[i] != truth[j] and predicted[i] != predicted[j]]
    concordant = sum((predicted[i] - predicted[j]) * (truth[i] - truth[j]) > 0 for i, j in pairs)
    positives = [index for index, value in enumerate(truth) if value > 0]
    negatives = [index for index, value in enumerate(truth) if value <= 0]
    ordered = sorted(range(count), key=lambda index: (-predicted[index], index))
    result: dict[str, Any] = {
        "sample_count": count,
        "sign_accuracy": sum((pred > 0) == (actual > 0) for pred, actual in zip(predicted, truth, strict=True)) / count if count else None,
        "false_positive_rate": sum(predicted[index] > 0 for index in negatives) / len(negatives) if negatives else None,
        "false_negative_rate": sum(predicted[index] <= 0 for index in positives) / len(positives) if positives else None,
        "pairwise_ranking_accuracy": concordant / len(pairs) if pairs else None,
        "spearman_rank_correlation": _pearson(_rank(predicted), _rank(truth)),
        "kendall_rank_correlation": None,
    }
    concordant_kendall = sum((predicted[i] - predicted[j]) * (truth[i] - truth[j]) > 0 for i in range(count) for j in range(i + 1, count))
    discordant_kendall = sum((predicted[i] - predicted[j]) * (truth[i] - truth[j]) < 0 for i in range(count) for j in range(i + 1, count))
    denominator = concordant_kendall + discordant_kendall
    result["kendall_rank_correlation"] = (concordant_kendall - discordant_kendall) / denominator if denominator else None
    best_truth = max(truth, default=0.0)
    for k in (1, 3, 5):
        selected = ordered[: min(k, count)]
        hits = sum(truth[index] > 0 for index in selected)
        result[f"precision_at_{k}"] = hits / len(selected) if selected else None
        result[f"hitrate_at_{k}"] = bool(any(truth[index] > 0 for index in selected)) if selected else False
        result[f"regret_at_{k}"] = best_truth - max((truth[index] for index in selected), default=0.0)
        result[f"top_{k}_physical_confirmation_rate"] = sum(truth[index] > 0 for index in selected) / len(selected) if selected else None
    if disagreements is not None and len(disagreements) == count:
        errors = [abs(predicted[index] - truth[index]) for index in range(count)]
        result["disagreement_error_correlation"] = _pearson(disagreements, errors)
        median = sorted(disagreements)[len(disagreements) // 2] if disagreements else 0.0
        result["high_disagreement_threshold"] = median
        result["high_disagreement_mean_absolute_error"] = sum(error for error, spread in zip(errors, disagreements, strict=True) if spread >= median) / max(sum(spread >= median for spread in disagreements), 1)
        result["low_disagreement_mean_absolute_error"] = sum(error for error, spread in zip(errors, disagreements, strict=True) if spread < median) / max(sum(spread < median for spread in disagreements), 1)
    return result


def score_historical(scenario: Any, compatible: list[dict[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for model_id, provider_config in _provider_configs().items():
        provider = build_trajectory_provider(provider_config)
        chdd = OfficialChddAdapter(runtime_config=scenario.economic)
        evaluator = CandidateEvaluator(
            provider,
            ConstraintEngine(scenario.constraints),
            chdd,
            risk_config=scenario.risk,
            evaluation_start=scenario.evaluation_horizon.start,
            evaluation_end=scenario.evaluation_horizon.end,
        )
        baseline = evaluator.evaluate(Candidate(f"historical-baseline-{model_id}", scenario.baseline_schedule), scenario.initial_state)
        rows = []
        for item in compatible:
            parsed = ModelZScheduleParser().parse(item["schedule_path"])
            evaluation = evaluator.evaluate(Candidate(str(item["candidate_id"]), parsed.schedule), scenario.initial_state)
            prediction = evaluation.predicted_chdd_m
            baseline_value = baseline.predicted_chdd_m
            rows.append(
                {
                    "candidate_id": item["candidate_id"],
                    "strict_opm_delta_m": item["strict_opm_delta_m"],
                    "predicted_delta_m": prediction - baseline_value if prediction is not None and baseline_value is not None else None,
                    "disagreement": evaluation.trajectory.metadata.get("ensemble_disagreement", 0.0) if evaluation.trajectory else None,
                    "trajectory_validated": evaluation.trajectory_validated,
                    "status": evaluation.status.value,
                }
            )
        valid = [row for row in rows if isinstance(row["predicted_delta_m"], (int, float)) and isinstance(row["strict_opm_delta_m"], (int, float))]
        predicted = [float(row["predicted_delta_m"]) for row in valid]
        truth = [float(row["strict_opm_delta_m"]) for row in valid]
        disagreement = [float(row["disagreement"] or 0.0) for row in valid]
        result[model_id] = {
            "model_id": model_id,
            "sample_count": len(valid),
            "baseline_predicted_chdd_m": baseline.predicted_chdd_m,
            "rows": rows,
            "metrics": _ranking_metrics(predicted, truth, disagreement if model_id == "aggressive_vnext_ensemble" else None),
            "provider_calls": getattr(provider, "invocation_count", None),
            "physical_truth_source": "historical strict-OPM replay records; not independent test data",
        }
    return result


def build_opm_topk(frozen: Mapping[str, Any], output_path: Path) -> dict[str, Any]:
    ensemble = frozen["aggressive_vnext_ensemble"]
    conservative = frozen["6d232"]
    aggressive_by_id = {row["candidate_id"]: row for row in ensemble["candidates"]}
    conservative_by_id = {row["candidate_id"]: row for row in conservative["candidates"]}
    selected = []
    for row in ensemble["ranked_candidates"][:5]:
        conservative_row = conservative_by_id.get(row["candidate_id"], {})
        selected.append(
            {
                "candidate_id": row["candidate_id"],
                "schedule_sha256": row["schedule_sha256"],
                "changed_wells": row["changed_wells"],
                "selection_reason": "bounded predicted Top-K; physical confirmation pending",
                "aggressive_ensemble_delta_m": row["predicted_delta_m"],
                "conservative_delta_m": conservative_row.get("predicted_delta_m"),
                "ensemble_disagreement": row.get("disagreement"),
                "risk_class": "disagreement_signal_only",
                "expected_information_gain": "screening_only",
                "strict_opm_executed": False,
            }
        )
    manifest = {
        "schema_version": "aios.track2.phase12.opm-topk-manifest.v1",
        "status": "prepared_not_executed",
        "candidate_set_id": frozen.get("candidate_set_id"),
        "candidate_count": len(selected),
        "candidates": selected,
        "economic_authority": "OfficialChddAdapter/Official CHDD",
        "strict_opm_new_runs": 0,
        "physical_uplift_confirmed": False,
        "note": "This manifest is a bounded proposal. Predicted CHDD is not physical confirmation.",
    }
    _write(output_path, manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=REPO_ROOT / "outputs" / "phase12" / "research")
    parser.add_argument("--skip-historical", action="store_true")
    args = parser.parse_args()
    output_dir = args.output_dir if args.output_dir.is_absolute() else REPO_ROOT / args.output_dir
    scenario = load_optimization_scenario(CANONICAL_SCENARIO)
    wide, candidate_set, frozen_manifest = build_frozen_candidate_set(scenario)
    candidate_path = output_dir / "frozen_candidate_set.json"
    candidate_set.save(candidate_path)
    _write(output_dir / "frozen_candidate_set_manifest.json", frozen_manifest)
    frozen = score_candidate_set(wide, candidate_set)
    frozen_payload = {"schema_version": "aios.track2.phase12.same-schedule-wide16.v1", "candidate_set_id": candidate_set.candidate_set_id, **frozen}
    _write(output_dir / "same_schedule_wide16.json", frozen_payload)
    topk = build_opm_topk({**frozen, "candidate_set_id": candidate_set.candidate_set_id}, output_dir / "opm_topk_manifest.json")
    compatible, corpus = _historical_rows()
    _write(REPO_ROOT / "experiments" / "phase12" / "historical_corpus.json", corpus)
    historical = None if args.skip_historical else score_historical(scenario, compatible)
    _write(output_dir / "same_schedule_historical.json", {"corpus": corpus, "models": historical})
    print(_json({"candidate_set": candidate_path.as_posix(), "candidate_count": len(candidate_set.candidates), "models": list(frozen), "historical_sample_count": len(compatible), "opm_topk": topk["candidate_count"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
