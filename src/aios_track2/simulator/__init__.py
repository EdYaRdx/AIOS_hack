"""High-fidelity interfaces and explicitly labeled fallback providers."""

from .base import (
    HighFidelityUnavailableError,
    OPTIONAL_TRAJECTORY_METADATA_KEYS,
    REQUIRED_TRAJECTORY_METADATA_KEYS,
    REQUIRED_TRAJECTORY_POINT_FIELDS,
    TRAJECTORY_UNITS,
    TrajectoryDuplicatePointError,
    TrajectoryHorizonMismatchError,
    TrajectoryInvalidNumberError,
    TrajectoryMetadataMissingError,
    TrajectoryMissingPointError,
    TrajectoryUnitMismatchError,
    TrajectoryValidationError,
    ProviderOodRefusalError,
    ProviderPredictionError,
    ProviderSchemaError,
    ProviderUnavailableError,
    ProviderUnsupportedHorizonError,
    SimulatorStatus,
    TrajectoryProvider,
    TrajectoryProviderError,
)
from .model_z import UnavailableModelZTruthEngine
from .stub import KnownStubTrajectoryProvider, KnownTrajectoryCase, schedule_key
from .synthetic import SyntheticDeclineProvider, SyntheticProviderConfig
from .validator import TrajectoryValidationReport, TrajectoryValidator

__all__ = [
    "HighFidelityUnavailableError",
    "OPTIONAL_TRAJECTORY_METADATA_KEYS",
    "REQUIRED_TRAJECTORY_METADATA_KEYS",
    "REQUIRED_TRAJECTORY_POINT_FIELDS",
    "TRAJECTORY_UNITS",
    "TrajectoryDuplicatePointError",
    "TrajectoryHorizonMismatchError",
    "TrajectoryInvalidNumberError",
    "TrajectoryMetadataMissingError",
    "TrajectoryMissingPointError",
    "TrajectoryUnitMismatchError",
    "TrajectoryValidationError",
    "ProviderOodRefusalError",
    "ProviderPredictionError",
    "ProviderSchemaError",
    "ProviderUnavailableError",
    "ProviderUnsupportedHorizonError",
    "SimulatorStatus",
    "TrajectoryProvider",
    "TrajectoryProviderError",
    "UnavailableModelZTruthEngine",
    "KnownStubTrajectoryProvider",
    "KnownTrajectoryCase",
    "schedule_key",
    "SyntheticDeclineProvider",
    "SyntheticProviderConfig",
    "TrajectoryValidationReport",
    "TrajectoryValidator",
]
