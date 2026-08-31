from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from aios_track2.domain import ControlSchedule, FieldState, Provenance, Trajectory


REQUIRED_TRAJECTORY_POINT_FIELDS = (
    "date",
    "well_id",
    "mode",
    "wlpr",
    "womr",
    "wwir",
    "bhp",
    "thp",
    "monthly_liquid",
    "monthly_oil",
    "monthly_injection",
    "weff",
)

REQUIRED_TRAJECTORY_METADATA_KEYS = (
    "provider_version",
    "model_version",
    "dataset_version",
)

OPTIONAL_TRAJECTORY_METADATA_KEYS = (
    "feature_schema_version",
    "ensemble_disagreement",
    "ood_score",
    "ood_threshold",
    "trust_region_distance",
    "is_ood",
    "warnings",
)

TRAJECTORY_UNITS = {
    "wlpr": "m3/day",
    "wwir": "m3/day",
    "womr": "organizer-compatible oil-rate unit",
    "bhp": "provider-declared pressure unit",
    "thp": "provider-declared pressure unit",
    "monthly_liquid": "m3/month",
    "monthly_oil": "organizer-compatible oil-volume unit/month",
    "monthly_injection": "m3/month",
    "weff": "fraction",
}


class TrajectoryProviderError(RuntimeError):
    pass


class ProviderUnavailableError(TrajectoryProviderError):
    pass


class SurrogateArtifactUnavailableError(ProviderUnavailableError):
    code = "SURROGATE_ARTIFACT_UNAVAILABLE"


class SurrogateRuntimeUnavailableError(ProviderUnavailableError):
    code = "SURROGATE_RUNTIME_UNAVAILABLE"


class ProviderSchemaError(TrajectoryProviderError):
    pass


class SurrogateArtifactSchemaError(ProviderSchemaError):
    code = "SURROGATE_ARTIFACT_SCHEMA_INVALID"


class ProviderUnsupportedHorizonError(TrajectoryProviderError):
    pass


class ProviderOodRefusalError(TrajectoryProviderError):
    pass


class ProviderPredictionError(TrajectoryProviderError):
    pass


class TrajectoryValidationError(TrajectoryProviderError):
    code = "TRAJECTORY_INVALID"

    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        if code is not None:
            self.code = code


class TrajectoryMissingPointError(TrajectoryValidationError):
    code = "TRAJECTORY_MISSING_POINT"


class TrajectoryDuplicatePointError(TrajectoryValidationError):
    code = "TRAJECTORY_DUPLICATE_POINT"


class TrajectoryInvalidNumberError(TrajectoryValidationError):
    code = "TRAJECTORY_INVALID_NUMBER"


class TrajectoryUnitMismatchError(TrajectoryValidationError):
    code = "TRAJECTORY_UNIT_MISMATCH"


class TrajectoryHorizonMismatchError(TrajectoryValidationError):
    code = "TRAJECTORY_HORIZON_MISMATCH"


class TrajectoryMetadataMissingError(TrajectoryValidationError):
    code = "TRAJECTORY_METADATA_MISSING"


class HighFidelityUnavailableError(ProviderUnavailableError):
    pass


@dataclass(frozen=True, slots=True)
class SimulatorStatus:
    available: bool
    authoritative: bool
    provenance: Provenance
    detail: str
    blocker_id: str | None = None


class TrajectoryProvider(Protocol):
    """Stable model-free integration boundary for trajectory prediction.

    Implementations accept project domain objects and return a project
    ``Trajectory``. They must not expose ML-framework tensors, modules, optimizer
    state, or training-loop objects through this protocol.

    Required trajectory point units:
    - rates: cubic meters per day for ``wlpr`` and ``wwir``; tonnes/day or the
      organizer-compatible oil-rate unit for ``womr`` as documented by the
      provider;
    - monthly quantities: explicit monthly totals compatible with official CHDD
      columns ``WLPT_Diff``, ``WOMT_Diff``, and ``WWIT_Diff``;
    - pressure fields: provider-declared pressure units, carried for diagnostics
      and future constraints.

    The ``units`` metadata mapping may carry provider-verified units using the
    field names in ``TRAJECTORY_UNITS``. Required metadata keys are listed in
    ``REQUIRED_TRAJECTORY_METADATA_KEYS``. Uncertainty/OOD metadata is optional
    but should use ``OPTIONAL_TRAJECTORY_METADATA_KEYS`` when present.
    """

    name: str
    provenance: Provenance

    def predict(self, state: FieldState, schedule: ControlSchedule) -> Trajectory:
        ...

    def status(self) -> SimulatorStatus:
        ...
