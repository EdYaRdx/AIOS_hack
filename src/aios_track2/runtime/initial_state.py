from __future__ import annotations

import csv
from datetime import date
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from aios_track2.domain import FieldState, WellMode, WellState


INITIAL_STATE_COLUMNS = (
    "date",
    "well_id",
    "is_producer",
    "is_injector",
    "is_shut",
    "wlpr",
    "womr",
    "wwir",
    "bhp",
    "thp",
)
INITIAL_FEATURE_ORDER = (
    "is_producer",
    "is_injector",
    "is_shut",
    "wlpr",
    "womr",
    "wwir",
    "bhp",
    "thp",
)


class InitialStateValidationError(ValueError):
    """Raised when a supplied dynamic initial-state package is not usable."""


def load_initial_state_csv(
    path: str | Path,
    *,
    metadata_path: str | Path | None = None,
    expected_well_ids: Iterable[str] | None = None,
) -> FieldState:
    """Load and validate the project-owned initial-state CSV contract.

    The loader accepts only the reconciled package's ten-column format. It
    deliberately does not infer missing values or reorder rows: the row order
    and all provenance hashes are part of the experiment identity.
    """

    csv_path = Path(path)
    if not csv_path.is_file():
        raise InitialStateValidationError(f"initial-state CSV does not exist: {csv_path}")
    # CSV line endings are transport-level representation.  Hash the canonical
    # LF form so the metadata identity is stable across Windows and Linux
    # checkouts without accepting changes to values, columns, or row order.
    raw = csv_path.read_bytes()
    canonical_raw = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    csv_sha256 = hashlib.sha256(canonical_raw).hexdigest()
    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if tuple(reader.fieldnames or ()) != INITIAL_STATE_COLUMNS:
                raise InitialStateValidationError(
                    "initial-state CSV columns must be exactly "
                    + ",".join(INITIAL_STATE_COLUMNS)
                )
            rows = list(reader)
    except UnicodeDecodeError as exc:
        raise InitialStateValidationError("initial-state CSV must be UTF-8") from exc

    if not rows:
        raise InitialStateValidationError("initial-state CSV must contain at least one row")
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise InitialStateValidationError("initial-state CSV contains an extra or missing field")

    metadata = _load_metadata(metadata_path)
    _validate_metadata(metadata, csv_path, csv_sha256)

    parsed_wells: list[WellState] = []
    row_date: date | None = None
    seen_ids: set[str] = set()
    for row_number, row in enumerate(rows, start=2):
        try:
            current_date = date.fromisoformat(str(row["date"]))
        except (TypeError, ValueError) as exc:
            raise InitialStateValidationError(f"invalid date at CSV row {row_number}") from exc
        if row_date is None:
            row_date = current_date
        elif current_date != row_date:
            raise InitialStateValidationError("all initial-state rows must have the same date")

        well_id = str(row["well_id"]).strip()
        if not well_id:
            raise InitialStateValidationError(f"blank well_id at CSV row {row_number}")
        if well_id in seen_ids:
            raise InitialStateValidationError(f"duplicate well_id at CSV row {row_number}")
        seen_ids.add(well_id)

        flags = {
            name: _parse_binary(row[name], name, row_number)
            for name in ("is_producer", "is_injector", "is_shut")
        }
        if sum(flags.values()) != 1:
            raise InitialStateValidationError(
                f"well {well_id} must have exactly one active mode flag at CSV row {row_number}"
            )
        mode = (
            WellMode.SHUT
            if flags["is_shut"]
            else WellMode.INJECTOR
            if flags["is_injector"]
            else WellMode.PRODUCER
        )
        values = {
            name: _parse_nonnegative(row[name], name, row_number)
            for name in ("wlpr", "womr", "wwir", "bhp", "thp")
        }
        parsed_wells.append(WellState(well_id, mode, **values))

    assert row_date is not None
    actual_ids = tuple(seen_id for seen_id in (well.well_id for well in parsed_wells))
    _validate_order(actual_ids, metadata.get("well_ids_order"), "metadata well_ids_order")
    if expected_well_ids is not None:
        _validate_order(actual_ids, tuple(str(item) for item in expected_well_ids), "baseline schedule well_ids")
    if metadata.get("row_count") is not None and int(metadata["row_count"]) != len(parsed_wells):
        raise InitialStateValidationError("initial-state metadata row_count does not match CSV")
    if metadata.get("date") is not None and str(metadata["date"]) != row_date.isoformat():
        raise InitialStateValidationError("initial-state metadata date does not match CSV")

    values = [
        {
            "well_id": well.well_id,
            "mode": well.mode.value,
            "wlpr": well.wlpr,
            "womr": well.womr,
            "wwir": well.wwir,
            "bhp": well.bhp,
            "thp": well.thp,
        }
        for well in parsed_wells
    ]
    state_hash = hashlib.sha256(
        json.dumps(values, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    ordering_hash = hashlib.sha256(",".join(actual_ids).encode("utf-8")).hexdigest()
    source = metadata.get("source", {})
    if not isinstance(source, Mapping):
        raise InitialStateValidationError("initial-state metadata source must be an object")
    return FieldState(
        row_date,
        tuple(parsed_wells),
        {
            "state_contract_version": "aios.track2.initial-state.v1",
            "initial_state_id": str(metadata.get("initial_state_id", "initial-state-" + csv_sha256[:12])),
            "date": row_date.isoformat(),
            "source": "strict-opm-full-history-pre-start-snapshot",
            "source_type": source.get("source_type", "strict OPM output package"),
            "provenance": str(source.get("provenance", "provisional_strict_opm")),
            "fidelity": "provisional_strict_opm",
            "dynamic_values_available": True,
            "feature_schema_version": "model-z-runtime-features-with-physical-v1",
            "initial_feature_order": list(metadata.get("model_initial_feature_order", INITIAL_FEATURE_ORDER)),
            "well_ordering": "source_csv_order",
            "well_ordering_hash": ordering_hash,
            "state_hash": state_hash,
            "csv_sha256": csv_sha256,
            "row_count": len(parsed_wells),
            "units": dict(metadata.get("units", {})),
            "artifact_id": metadata.get("artifact_id"),
            "artifact_checkpoint_sha256": metadata.get("artifact_checkpoint_sha256"),
            "dataset_version": metadata.get("dataset_version"),
            "simulator_name": source.get("simulator_name"),
            "simulator_version": source.get("simulator_version"),
            "pre_start_anchor_date": source.get("pre_start_anchor_date"),
            "management_start_date": source.get("management_start_date"),
            "source_package_manifest_sha256": source.get("source_package_manifest_sha256"),
            "source_package_arrays_sha256": source.get("source_package_arrays_sha256"),
            "source_initial_dynamic_state_sha256": source.get("source_initial_dynamic_state_sha256"),
            "source_native_summary_full_sha256": source.get("source_native_summary_full_sha256"),
            "dataset_manifest_sha256": source.get("dataset_manifest_sha256"),
            "model_z_hash": source.get("model_z_hash"),
            "blind_touched": False,
            "high_fidelity_verified": False,
        },
    )


def _load_metadata(path: str | Path | None) -> dict[str, Any]:
    if path is None:
        return {}
    metadata_path = Path(path)
    if not metadata_path.is_file():
        raise InitialStateValidationError(f"initial-state metadata does not exist: {metadata_path}")
    try:
        payload = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InitialStateValidationError("initial-state metadata is not valid JSON") from exc
    if not isinstance(payload, dict):
        raise InitialStateValidationError("initial-state metadata must be a JSON object")
    if payload.get("schema_version") != "aios.track2.champion-companion.initial-state.v1":
        raise InitialStateValidationError("unsupported initial-state metadata schema")
    return payload


def _validate_metadata(metadata: Mapping[str, Any], csv_path: Path, csv_sha256: str) -> None:
    expected_hash = metadata.get("csv_sha256")
    if expected_hash is not None and str(expected_hash).lower() != csv_sha256.lower():
        raise InitialStateValidationError(f"initial-state CSV hash mismatch: {csv_path.name}")
    columns = metadata.get("columns")
    if columns is not None and tuple(columns) != INITIAL_STATE_COLUMNS:
        raise InitialStateValidationError("initial-state metadata columns do not match CSV contract")
    feature_order = metadata.get("model_initial_feature_order")
    if feature_order is not None and tuple(feature_order) != INITIAL_FEATURE_ORDER:
        raise InitialStateValidationError("unsupported initial-state feature order")
    if metadata.get("blind_touched", False):
        raise InitialStateValidationError("protected blind data cannot be used as initial state")


def _validate_order(actual: Sequence[str], expected: Any, label: str) -> None:
    if expected is None:
        return
    try:
        normalized = tuple(str(item) for item in expected)
    except TypeError as exc:
        raise InitialStateValidationError(f"{label} must be an ordered list") from exc
    if actual != normalized:
        raise InitialStateValidationError(f"{label} does not match initial-state CSV order")


def _parse_binary(value: Any, name: str, row_number: int) -> int:
    try:
        parsed = float(str(value))
    except (TypeError, ValueError) as exc:
        raise InitialStateValidationError(f"{name} must be 0 or 1 at CSV row {row_number}") from exc
    if not math.isfinite(parsed) or parsed not in (0.0, 1.0):
        raise InitialStateValidationError(f"{name} must be 0 or 1 at CSV row {row_number}")
    return int(parsed)


def _parse_nonnegative(value: Any, name: str, row_number: int) -> float:
    try:
        parsed = float(str(value))
    except (TypeError, ValueError) as exc:
        raise InitialStateValidationError(f"{name} must be numeric at CSV row {row_number}") from exc
    if not math.isfinite(parsed) or parsed < 0:
        raise InitialStateValidationError(f"{name} must be finite and non-negative at CSV row {row_number}")
    return parsed
