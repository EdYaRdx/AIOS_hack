"""Trajectory surrogate baselines, metrics, and replaceable runtime providers."""

from .contract import REQUIRED_TARGETS
from .dataset import ChronologicalSplit, TrajectoryDataset, chronological_split
from .ensemble import EnsemblePrediction, RidgeEnsemble
from .metrics import RegressionMetrics, regression_metrics
from .ood import OodAssessment, StandardizedDistanceOod
from .provider import EnsembleTrajectoryProvider, TrajectorySurrogateConfig
from .team_provider import EnsembleTeamSurrogateTrajectoryProvider, TeamSurrogateTrajectoryProvider

__all__ = [
    "ChronologicalSplit",
    "TrajectoryDataset",
    "chronological_split",
    "EnsemblePrediction",
    "RidgeEnsemble",
    "RegressionMetrics",
    "regression_metrics",
    "OodAssessment",
    "StandardizedDistanceOod",
    "EnsembleTrajectoryProvider",
    "TrajectorySurrogateConfig",
    "REQUIRED_TARGETS",
    "TeamSurrogateTrajectoryProvider",
    "EnsembleTeamSurrogateTrajectoryProvider",
]
