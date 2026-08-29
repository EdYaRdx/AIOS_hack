from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import math
from numbers import Real
from typing import Iterable, Mapping

from aios_track2.domain import Provenance, WellMode

from .base import (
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
)


@dataclass(frozen=True, slots=True)
class TrajectoryValidationReport:
    valid: bool
    expected_point_count: int
    actual_point_count: int
    provider: str
    provenance: str
    metadata_keys: tuple[str, ...]
    monthly_totals_policy: str = "explicit_provider_totals_not_rederived"


class TrajectoryValidator:
    """Validate the provider contract without validating reservoir physics."""

    def validate(
        self,
        trajectory: object,
        *,
        expected_well_ids: Iterable[str] | None = None,
        expected_dates: Iterable[date] | None = None,
        expected_points: Iterable[tuple[date, str]] | None = None,
        expected_provider: str | None = None,
        expected_provenance: Provenance | None = None,
        expected_units: Mapping[str, str] | None = None,
    ) -> TrajectoryValidationReport:
        if expected_points is None:
            if expected_well_ids is None or expected_dates is None:
                raise ValueError("expected_points or both expected_well_ids and expected_dates are required")
            well_ids = tuple(expected_well_ids)
            dates = tuple(expected_dates)
            expected = {
                (point_date, well_id)
                for point_date in dates
                for well_id in well_ids
            }
        else:
            expected = set(expected_points)

        points = getattr(trajectory, "points", None)
        if points is None or isinstance(points, (str, bytes)):
            raise TrajectoryValidationError(
                "trajectory.points is missing or not a point collection",
                code="TRAJECTORY_SCHEMA_INVALID",
            )
        point_list = list(points)
        keys: list[tuple[date, str]] = []
        for point in point_list:
            self._validate_point_shape(point)
            keys.append((point.date, point.well_id))

        duplicates = sorted({key for key in keys if keys.count(key) > 1}, key=str)
        if duplicates:
            raise TrajectoryDuplicatePointError(f"trajectory contains duplicate points: {duplicates!r}")
        if keys != sorted(keys):
            raise TrajectoryValidationError(
                "trajectory points are not ordered by date and well_id",
                code="TRAJECTORY_SCHEMA_INVALID",
            )
        actual = set(keys)
        unknown = actual - expected
        missing = expected - actual
        if any(point_date not in {item[0] for item in expected} for point_date, _ in unknown):
            raise TrajectoryHorizonMismatchError(
                f"trajectory contains points outside evaluation dates: {sorted(unknown, key=str)!r}"
            )
        if unknown:
            raise TrajectoryValidationError(
                f"trajectory contains unknown date/well points: {sorted(unknown, key=str)!r}",
                code="TRAJECTORY_UNKNOWN_POINT",
            )
        if missing:
            raise TrajectoryMissingPointError(f"trajectory is missing expected points: {sorted(missing, key=str)!r}")

        provider = getattr(trajectory, "provider", None)
        provenance = getattr(trajectory, "provenance", None)
        if not isinstance(provider, str) or not provider.strip() or not isinstance(provenance, Provenance):
            raise TrajectoryValidationError(
                "trajectory provider or provenance is invalid",
                code="TRAJECTORY_SCHEMA_INVALID",
            )
        if expected_provider is not None and provider != expected_provider:
            raise TrajectoryValidationError(
                f"trajectory provider {provider!r} does not match expected {expected_provider!r}",
                code="TRAJECTORY_PROVENANCE_MISMATCH",
            )
        if expected_provenance is not None and provenance is not expected_provenance:
            raise TrajectoryValidationError(
                f"trajectory provenance {provenance!r} does not match expected {expected_provenance.value!r}",
                code="TRAJECTORY_PROVENANCE_MISMATCH",
            )

        metadata = getattr(trajectory, "metadata", None)
        if not isinstance(metadata, Mapping):
            raise TrajectoryMetadataMissingError("trajectory.metadata must be a mapping")
        missing_metadata = [
            key for key in REQUIRED_TRAJECTORY_METADATA_KEYS
            if not isinstance(metadata.get(key), str) or not metadata[key].strip()
        ]
        if missing_metadata:
            raise TrajectoryMetadataMissingError(
                f"trajectory metadata is missing required values: {missing_metadata!r}"
            )
        units = metadata.get("units")
        if units is not None and not isinstance(units, Mapping):
            raise TrajectoryUnitMismatchError("trajectory metadata.units must be a mapping")
        if expected_units is not None:
            if not isinstance(units, Mapping):
                raise TrajectoryUnitMismatchError("provider declares expected units but trajectory has none")
            mismatches = {
                key: (units.get(key), value)
                for key, value in expected_units.items()
                if units.get(key) != value
            }
            if mismatches:
                raise TrajectoryUnitMismatchError(f"trajectory units do not match provider contract: {mismatches!r}")
        elif isinstance(units, Mapping):
            unknown_units = set(units) - set(TRAJECTORY_UNITS)
            if unknown_units:
                raise TrajectoryUnitMismatchError(f"trajectory declares unknown unit fields: {sorted(unknown_units)!r}")

        return TrajectoryValidationReport(
            valid=True,
            expected_point_count=len(expected),
            actual_point_count=len(point_list),
            provider=str(provider),
            provenance=provenance.value if isinstance(provenance, Provenance) else str(provenance),
            metadata_keys=tuple(sorted(str(key) for key in metadata)),
        )

    @staticmethod
    def _validate_point_shape(point: object) -> None:
        missing = [field for field in REQUIRED_TRAJECTORY_POINT_FIELDS if not hasattr(point, field)]
        if missing:
            raise TrajectoryValidationError(
                f"trajectory point is missing required fields: {missing!r}",
                code="TRAJECTORY_SCHEMA_INVALID",
            )
        if not isinstance(point.date, date) or not isinstance(point.well_id, str) or not point.well_id.strip():
            raise TrajectoryValidationError("trajectory point has invalid date or well_id", code="TRAJECTORY_SCHEMA_INVALID")
        if not isinstance(point.mode, WellMode):
            raise TrajectoryValidationError("trajectory point has invalid mode", code="TRAJECTORY_SCHEMA_INVALID")
        for field in REQUIRED_TRAJECTORY_POINT_FIELDS:
            if field in {"date", "well_id", "mode"}:
                continue
            value = getattr(point, field)
            if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(float(value)):
                raise TrajectoryInvalidNumberError(f"trajectory point field {field!r} is not finite numeric")
            if float(value) < 0:
                raise TrajectoryInvalidNumberError(f"trajectory point field {field!r} is negative")
