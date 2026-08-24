import numpy as np

from aios_track2.surrogate import (
    RidgeEnsemble,
    StandardizedDistanceOod,
    TrajectoryDataset,
    chronological_split,
    regression_metrics,
)


def _dataset() -> TrajectoryDataset:
    time = np.arange(100, dtype=np.float64)
    features = np.column_stack((time / 100, np.sin(time / 10)))
    targets = np.column_stack((2 * features[:, 0] + features[:, 1], 3 - features[:, 0]))
    return TrajectoryDataset(
        features,
        targets,
        ("control", "season"),
        ("wlpr", "womr"),
        time,
        "SYNTHETIC/MOCK",
    )


def test_chronological_split_prevents_future_rows_in_training() -> None:
    split = chronological_split(_dataset())
    assert split.train.time_index.max() < split.validation.time_index.min()
    assert split.validation.time_index.max() < split.test.time_index.min()


def test_ridge_ensemble_is_reproducible_and_accurate_on_synthetic_linear_data() -> None:
    split = chronological_split(_dataset())
    first = RidgeEnsemble(members=5, alpha=1e-6, seed=7).fit(split.train.features, split.train.targets)
    second = RidgeEnsemble(members=5, alpha=1e-6, seed=7).fit(split.train.features, split.train.targets)
    prediction = first.predict(split.test.features)
    assert np.allclose(prediction.mean, second.predict(split.test.features).mean)
    metrics = regression_metrics(split.test.targets, prediction.mean, split.test.target_names)
    assert max(metrics.rmse) < 1e-4
    assert prediction.disagreement.shape == (len(split.test.features),)


def test_ood_detector_flags_distant_features() -> None:
    features = np.array([[0.0, 0.0], [0.1, -0.1], [-0.1, 0.1], [0.05, 0.0]])
    detector = StandardizedDistanceOod(quantile=0.9).fit(features)
    assessment = detector.assess(np.array([[0.0, 0.0], [10.0, 10.0]]))
    assert not assessment.is_ood[0]
    assert assessment.is_ood[1]


def test_nan_training_data_is_rejected() -> None:
    with np.testing.assert_raises_regex(ValueError, "NaN"):
        RidgeEnsemble().fit(np.array([[np.nan], [1.0]]), np.array([[0.0], [1.0]]))
