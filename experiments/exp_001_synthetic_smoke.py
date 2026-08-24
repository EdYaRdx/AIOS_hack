from __future__ import annotations

from datetime import date
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from aios_track2.constraints import ConstraintConfig, ConstraintEngine
from aios_track2.domain import Candidate, ControlSchedule, FieldState, Provenance, ScheduleStep, WellControl, WellMode
from aios_track2.economics import OfficialChddAdapter
from aios_track2.optimization import (
    BeamSearchConfig,
    BeamSearchOptimizer,
    CandidateEvaluator,
    HierarchicalCandidateGenerator,
)
from aios_track2.simulator import SyntheticDeclineProvider
from aios_track2.surrogate import (
    RidgeEnsemble,
    StandardizedDistanceOod,
    TrajectoryDataset,
    chronological_split,
    regression_metrics,
)


REPO_ROOT = Path(__file__).resolve().parents[1]


def make_dataset(rows: int, seed: int) -> tuple[TrajectoryDataset, TrajectoryDataset]:
    rng = np.random.default_rng(seed)
    time = np.arange(rows, dtype=np.float64)
    control = 40 + 15 * np.sin(time / 14) + rng.normal(0, 2, rows)
    previous = np.roll(control, 1)
    previous[0] = control[0]
    neighbor = 30 + 10 * np.cos(time / 11) + rng.normal(0, 1.5, rows)
    trend = time / rows
    noise = rng.normal(0, 0.25, (rows, 2))
    targets = np.column_stack(
        (
            0.72 * control + 0.15 * previous + 0.30 * neighbor - 2.0 * trend,
            0.25 * control + 0.08 * neighbor - 1.5 * trend,
        )
    ) + noise
    compact = TrajectoryDataset(
        np.column_stack((control, previous, trend)),
        targets,
        ("control", "previous", "trend"),
        ("wlpr", "womr"),
        time,
        "SYNTHETIC/MOCK",
    )
    graph = TrajectoryDataset(
        np.column_stack((control, previous, trend, neighbor)),
        targets,
        ("control", "previous", "trend", "neighbor_mean"),
        ("wlpr", "womr"),
        time,
        "SYNTHETIC/MOCK",
    )
    return compact, graph


def evaluate_model(dataset: TrajectoryDataset, config: dict[str, object]) -> dict[str, object]:
    split = chronological_split(dataset)
    model = RidgeEnsemble(
        members=int(config["ensemble_members"]),
        alpha=float(config["ridge_alpha"]),
        seed=int(config["seed"]),
    ).fit(split.train.features, split.train.targets)
    start = perf_counter()
    prediction = None
    for _ in range(100):
        prediction = model.predict(split.test.features)
    elapsed_ms = (perf_counter() - start) * 1000 / 100
    assert prediction is not None
    metrics = regression_metrics(split.test.targets, prediction.mean, split.test.target_names)
    ood = StandardizedDistanceOod(quantile=0.99).fit(split.train.features)
    in_distribution = ood.assess(split.test.features)
    shifted = ood.assess(split.test.features + split.train.features.std(axis=0) * 10)
    return {
        "metrics": metrics.as_dict(),
        "mean_inference_ms": elapsed_ms,
        "mean_ensemble_disagreement": float(np.mean(prediction.disagreement)),
        "test_ood_fraction": float(np.mean(in_distribution.is_ood)),
        "shifted_ood_fraction": float(np.mean(shifted.is_ood)),
        "split": {
            "train_rows": len(split.train.features),
            "validation_rows": len(split.validation.features),
            "test_rows": len(split.test.features),
            "train_max_time": float(split.train.time_index.max()),
            "test_min_time": float(split.test.time_index.min()),
        },
    }


def optimize_mock(config: dict[str, object]) -> dict[str, object]:
    schedule = ControlSchedule(
        (
            ScheduleStep(
                date(2025, 1, 1),
                (WellControl("P1", WellMode.PRODUCER, 50), WellControl("P2", WellMode.PRODUCER, 40)),
            ),
        ),
        name="EXP-001-mock",
        provenance=Provenance.SYNTHETIC_MOCK,
    )
    candidate = Candidate("exp001-seed", schedule)
    evaluator = CandidateEvaluator(
        SyntheticDeclineProvider(),
        ConstraintEngine(ConstraintConfig(max_injection_rate=300)),
        OfficialChddAdapter(),
    )
    generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(
            beam_width=int(config["beam_width"]),
            iterations=int(config["beam_iterations"]),
            rate_step=float(config["rate_step"]),
            regional_factors=(0.9, 1.1),
        )
    )
    best, history = BeamSearchOptimizer(generator).optimize(
        candidate, FieldState(date(2025, 1, 1), ()), evaluator
    )
    return {
        "evaluated_candidates": len(history),
        "best_candidate_id": best.candidate.candidate_id,
        "best_risk_adjusted_score": best.risk_adjusted_score,
        "best_predicted_chdd_m": best.predicted_chdd_m,
        "economic_value_status": best.economic_value_status,
        "trajectory_provider": best.trajectory.provider if best.trajectory else None,
        "validation_ready": best.constraint_report.validation_ready,
        "warning": "Synthetic/mock result; not verified against Model Z and not submission NPV.",
    }


def main() -> None:
    config_path = REPO_ROOT / "experiments" / "configs" / "exp_001.json"
    output_path = REPO_ROOT / "experiments" / "results" / "EXP-001" / "result.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    compact, graph = make_dataset(int(config["rows"]), int(config["seed"]))
    result = {
        "experiment_id": "EXP-001",
        "status": "COMPLETED",
        "provenance": "SYNTHETIC/MOCK",
        "claim_scope": "Interface and deterministic smoke validation only; no Model Z quality claim.",
        "config": config,
        "compact_baseline": evaluate_model(compact, config),
        "graph_conditioned": evaluate_model(graph, config),
        "optimization": optimize_mock(config),
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
