from datetime import date

import numpy as np

from aios_track2.domain import (
    ControlSchedule,
    FieldState,
    Provenance,
    ScheduleStep,
    WellControl,
    WellMode,
    WellState,
)
from aios_track2.surrogate import EnsembleTrajectoryProvider, TrajectoryDataset, TrajectorySurrogateConfig


def test_fitted_provider_returns_predicted_trajectory_and_risk_metadata() -> None:
    rates = np.linspace(10, 100, 40)
    features = np.column_stack((rates, np.ones_like(rates), np.zeros_like(rates)))
    targets = np.column_stack((rates, rates * 0.3, rates * 30, rates * 9))
    dataset = TrajectoryDataset(
        features,
        targets,
        ("target_rate", "is_producer", "is_injector"),
        ("wlpr", "womr", "monthly_liquid", "monthly_oil"),
        np.arange(len(rates), dtype=np.float64),
        "SYNTHETIC/MOCK",
    )
    provider = EnsembleTrajectoryProvider(
        TrajectorySurrogateConfig(members=4, alpha=1e-6, seed=3, ood_quantile=0.95)
    ).fit(dataset)
    schedule = ControlSchedule(
        (ScheduleStep(date(2025, 1, 1), (WellControl("1", WellMode.PRODUCER, 50),)),),
        provenance=Provenance.PREDICTED,
    )
    trajectory = provider.predict(
        FieldState(date(2025, 1, 1), (WellState("1", WellMode.PRODUCER, wlpr=45),)), schedule
    )
    assert trajectory.provenance is Provenance.PREDICTED
    assert trajectory.provider == "compact-ridge-trajectory-ensemble"
    assert abs(trajectory.points[0].wlpr - 50) < 0.01
    assert "ensemble_disagreement" in trajectory.metadata
    assert "ood_score" in trajectory.metadata


def test_neighbor_features_require_graph() -> None:
    dataset = TrajectoryDataset(
        np.ones((6, 1)),
        np.ones((6, 1)),
        ("neighbor_wlpr",),
        ("wlpr",),
        np.arange(6, dtype=np.float64),
        "SYNTHETIC/MOCK",
    )
    with np.testing.assert_raises_regex(ValueError, "require a graph"):
        EnsembleTrajectoryProvider().fit(dataset)
