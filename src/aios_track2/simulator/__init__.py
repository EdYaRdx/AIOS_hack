"""High-fidelity interfaces and explicitly labeled fallback providers."""

from .base import HighFidelityUnavailableError, SimulatorStatus, TrajectoryProvider
from .model_z import UnavailableModelZTruthEngine
from .synthetic import SyntheticDeclineProvider, SyntheticProviderConfig

__all__ = [
    "HighFidelityUnavailableError",
    "SimulatorStatus",
    "TrajectoryProvider",
    "UnavailableModelZTruthEngine",
    "SyntheticDeclineProvider",
    "SyntheticProviderConfig",
]
