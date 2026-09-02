"""Export an OPM Flow summary into the repository's provisional data contract.

OPM Flow does not expose the organizer's WOMR/WOMT well-summary keywords.  A
well can cross multiple PVT regions, so aggregate WOPR/WOPT cannot be
converted to mass with one guessed density.  This exporter requires the
OPM-supported completion-level COPR/COPT vectors and uses absolute COPR flow
weights to estimate the well's effective PVT density.  WOMR is derived from
COPR/WOPR, while WOMT can be either the established WOPT-volume path or an
explicit COPT-completion experiment.  The resulting data is always
``provisional_strict_opm`` and cannot be used as verified HF evidence.
"""

from __future__ import annotations

import argparse
import csv
from datetime import date, datetime
import hashlib
import json
from pathlib import Path
import re
import shlex
from typing import Any, Mapping, Sequence

import numpy as np
from resdata.summary import Summary

from aios_track2.data.model_z import ModelZScheduleParser
from aios_track2.domain import WellMode


IMAGE_DIGEST = "sha256:18c497f6a918c160cd290081d4163abf6e2c349797e18e3b5669c9095044adff"
START_DATE = date(2007, 1, 1)
RAW_FIELDS = ("WLPT", "WLPR", "WOMT", "WOMR", "WWIR", "WWIT", "THP", "BHP")
NATIVE_FIELDS = ("WLPT", "WLPR", "WOPR", "WOPT", "WWIR", "WWIT", "WBP9", "WBHP")
FEATURE_NAMES = {
    "static_well": ["i", "j"],
    "initial_state": ["is_producer", "is_injector", "is_shut", "wlpr", "womr", "wwir", "bhp", "thp"],
    "controls": ["target_rate", "is_producer", "is_injector", "is_shut", "delta_target_rate", "mode_changed", "time_since_change_months"],
    "scenario": [],
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def _simulator_config_hash(
    *,
    canonical_dates: Sequence[date],
    density_kg_m3_by_region: Mapping[int, float],
    start_date: date,
) -> str:
    """Hash the physical/output contract, independent of summary filename."""
    config_payload = {
        "image_digest": IMAGE_DIGEST,
        "start_date": start_date.isoformat(),
        "canonical_dates": [value.isoformat() for value in canonical_dates],
        "density_kg_m3_by_region": density_kg_m3_by_region,
        "completion_surface": "WOPR/WOPT/COPR/COPT",
        "physics_config": "Model Z deck with audited inactive PINCHREG compatibility transform",
    }
    return hashlib.sha256(
        json.dumps(config_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest().upper()


def _scenario_identity(schedule_variant: Mapping[str, Any] | None, fallback: str) -> str:
    """Use the immutable schedule identity when exporting a label directory."""
    if isinstance(schedule_variant, Mapping) and isinstance(schedule_variant.get("scenario_id"), str):
        return str(schedule_variant["scenario_id"])
    return fallback


def _section(text: str, keyword: str) -> str:
    lines = text.splitlines()
    for index, raw_line in enumerate(lines):
        if raw_line.split("--", 1)[0].strip().upper() != keyword.upper():
            continue
        values: list[str] = []
        for body_line in lines[index + 1 :]:
            body = body_line.split("--", 1)[0].strip()
            if body == "/":
                return "\n".join(values)
            if "/" in body:
                values.append(body.split("/", 1)[0])
                return "\n".join(values)
            values.append(body_line)
        break
    raise ValueError(f"could not find terminated {keyword} section")


def _expanded_numbers(section: str) -> list[float]:
    values: list[float] = []
    for raw_line in section.splitlines():
        line = raw_line.split("--", 1)[0]
        for token in line.split():
            if token.endswith("*"):
                continue
            repeat = re.fullmatch(r"(\d+)\*(.+)", token)
            if repeat:
                values.extend([float(repeat.group(2))] * int(repeat.group(1)))
            else:
                values.append(float(token))
    return values


def _oil_density_by_pvt_region(props_text: str) -> list[float]:
    """Read the oil column from the row-wise ``DENSITY`` table.

    ECLIPSE/OPM ``DENSITY`` rows are ordered as oil, water, gas.  Flattening
    the table and indexing it by PVTNUM silently maps region 2 to the first
    region's water density, which corrupts the oil-mass proxy.  Keep the row
    boundary explicit and require the complete three-phase row shape.
    """
    lines = props_text.splitlines()
    start = next(
        (index for index, raw_line in enumerate(lines)
         if raw_line.split("--", 1)[0].strip().upper() == "DENSITY"),
        None,
    )
    if start is None:
        raise ValueError("could not find DENSITY section")

    densities: list[float] = []
    for raw_line in lines[start + 1 :]:
        line = raw_line.split("--", 1)[0].strip()
        if not line:
            continue
        if re.fullmatch(r"[A-Z][A-Z0-9_]*", line):
            break
        values = _expanded_numbers(line.split("/", 1)[0])
        if not values:
            continue
        if len(values) != 3:
            raise ValueError(
                "DENSITY row must contain oil, water and gas values; "
                f"got {len(values)} values in {raw_line!r}"
            )
        densities.append(values[0])
    if not densities:
        raise ValueError("DENSITY table is empty")
    return densities


def _pvt_inventory(
    schedule_path: Path, data_path: Path, props_path: Path, regions_path: Path
) -> tuple[tuple[int, int, int], list[int], dict[int, float], set[tuple[str, int, int, int]]]:
    density = _oil_density_by_pvt_region(props_path.read_text(encoding="utf-8"))
    pvt_numbers = _expanded_numbers(_section(regions_path.read_text(encoding="utf-8"), "PVTNUM"))
    dimensions = tuple(int(value) for value in _expanded_numbers(_section(data_path.read_text(encoding="utf-8"), "DIMENS")))
    if len(dimensions) != 3 or len(pvt_numbers) != dimensions[0] * dimensions[1] * dimensions[2]:
        raise ValueError("PVTNUM length does not match Model Z DIMENS")
    active = tuple(sorted({int(value) for value in pvt_numbers if value != 0}))
    if not active:
        raise ValueError("PVTNUM has no active regions")
    if any(index < 1 or index > len(density) for index in active):
        raise ValueError(f"active PVTNUM values {active} exceed DENSITY rows {len(density)}")

    connections: set[tuple[str, int, int, int]] = set()
    block: str | None = None
    for raw_line in schedule_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.split("--", 1)[0].strip()
        if not line:
            continue
        upper = line.upper()
        if upper in {"COMPDAT", "WELSPECS", "WCONPROD", "WCONINJE", "WELOPEN", "DATES"}:
            block = upper
            continue
        if line == "/":
            block = None
            continue
        if block != "COMPDAT":
            continue
        values = shlex.split(line.rstrip("/"))
        if len(values) < 5:
            continue
        try:
            well_id, i, j, k1, k2 = values[0], int(values[1]), int(values[2]), int(values[3]), int(values[4])
        except (TypeError, ValueError):
            continue
        for k in range(k1, k2 + 1):
            index = (k - 1) * dimensions[0] * dimensions[1] + (j - 1) * dimensions[0] + (i - 1)
            if 0 <= index < len(pvt_numbers):
                connections.add((well_id, i, j, k))
    return dimensions, [int(value) for value in pvt_numbers], {
        index: density[index - 1] for index in active
    }, connections


def _as_date(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.fromisoformat(str(value)).date()


def _summary_key(summary: Summary, mnemonic: str, well_id: str) -> str:
    wanted = f"{mnemonic}:{well_id}".upper()
    for key in summary.keys():
        if str(key).upper() == wanted:
            return str(key)
    raise ValueError(f"OPM summary is missing {mnemonic} for well {well_id}")


def _summary_vector(summary: Summary, key: str, expected_length: int) -> np.ndarray:
    values = np.asarray(summary.numpy_vector(key), dtype=np.float64)
    if values.shape != (expected_length,) or not np.isfinite(values).all():
        raise ValueError(f"invalid OPM summary vector {key}")
    return values


def _assert_non_decreasing(values: np.ndarray, label: str) -> None:
    if np.min(np.diff(values)) < -1e-6:
        raise ValueError(f"OPM cumulative vector is not non-decreasing: {label}")


def _completion_mass_total(
    copt_values: np.ndarray,
    densities: np.ndarray,
    label: str,
    check_indices: Sequence[int] | None = None,
) -> np.ndarray:
    values = np.asarray(copt_values, dtype=np.float64)
    density_values = np.asarray(densities, dtype=np.float64)
    if values.ndim != 2 or density_values.shape != (values.shape[0],):
        raise ValueError("COPT values and densities have incompatible shapes")
    total = (values * density_values[:, None]).sum(axis=0) / 1000.0
    checked = total if check_indices is None else total[np.asarray(list(check_indices), dtype=np.int64)]
    _assert_non_decreasing(checked, label)
    return total


def _canonical_indices(
    all_dates: Sequence[date], schedule_dates: set[date], start_date: date
) -> list[int]:
    """Select exact simulator rows on the common schedule-defined output grid."""
    if not all_dates or list(all_dates) != sorted(all_dates):
        raise ValueError("OPM summary dates must be non-empty and ordered")
    available = set(all_dates)
    missing = sorted(value for value in schedule_dates if value >= start_date and value not in available)
    if missing:
        raise ValueError(
            "OPM summary is missing schedule-defined report dates: "
            + ", ".join(value.isoformat() for value in missing[:8])
        )
    selected = [index for index, value in enumerate(all_dates) if value >= start_date and value in schedule_dates]
    terminal_index = len(all_dates) - 1
    if terminal_index not in selected:
        selected.append(terminal_index)
    if not selected or all_dates[selected[0]] != start_date:
        raise ValueError("canonical OPM output grid does not start at management start")
    return selected


def _vectors(summary: Summary, well_ids: tuple[str, ...]) -> tuple[list[date], dict[str, np.ndarray], dict[str, str]]:
    dates = [_as_date(value) for value in summary.dates]
    if len(dates) != summary.length:
        raise ValueError("OPM summary date/vector length mismatch")
    data: dict[str, np.ndarray] = {}
    units: dict[str, str] = {}
    for mnemonic in NATIVE_FIELDS:
        for well_id in well_ids:
            key = _summary_key(summary, mnemonic, well_id)
            values = _summary_vector(summary, key, len(dates))
            data[f"{mnemonic}:{well_id}"] = values
            units.setdefault(mnemonic, str(summary.unit(key)))
    return dates, data, units


def _completion_key(key: str, dimensions: tuple[int, int, int] | None = None) -> tuple[str, str, tuple[int, int, int]]:
    parts = key.split(":")
    if len(parts) != 3 or parts[0].upper() not in {"COPR", "COPT"}:
        raise ValueError(f"unsupported OPM completion summary key format: {key}")
    location = parts[2]
    if "," in location:
        values = location.split(",")
        if len(values) != 3:
            raise ValueError(f"non-integer completion location in summary key: {key}")
        try:
            coordinates = tuple(int(value) for value in values)
        except ValueError as error:
            raise ValueError(f"non-integer completion location in summary key: {key}") from error
    else:
        if dimensions is None or not location.isdigit():
            raise ValueError(f"global completion index requires Model Z dimensions: {key}")
        global_index = int(location) - 1
        cell_count = dimensions[0] * dimensions[1] * dimensions[2]
        if not 0 <= global_index < cell_count:
            raise ValueError(f"global completion index is outside Model Z grid: {key}")
        i = global_index % dimensions[0] + 1
        j = (global_index // dimensions[0]) % dimensions[1] + 1
        k = global_index // (dimensions[0] * dimensions[1]) + 1
        coordinates = (i, j, k)
    return parts[0].upper(), parts[1], coordinates


def _deduplicated_vector(summary: Summary, keys: list[str], expected_length: int) -> np.ndarray:
    vectors = [_summary_vector(summary, key, expected_length) for key in keys]
    reference = vectors[0]
    for candidate in vectors[1:]:
        if not np.allclose(candidate, reference, rtol=2e-7, atol=1e-8):
            raise ValueError(f"duplicate OPM completion summary keys disagree: {keys}")
    return reference


def _matching_aggregate(
    values: list[np.ndarray], target: np.ndarray, *, well_id: str, mnemonic: str
) -> tuple[np.ndarray, str, float]:
    if not values:
        raise ValueError(f"OPM summary has no completion vectors for {mnemonic}:{well_id}")
    stacked = np.stack(values, axis=0)
    candidates = (
        ("signed", stacked.sum(axis=0)),
        ("production_only", np.maximum(stacked, 0.0).sum(axis=0)),
    )
    for mode, candidate in candidates:
        gap = np.abs(candidate - target)
        scale = np.maximum(1.0, np.abs(target))
        if np.all(gap <= 2e-5 * scale + 1e-8):
            return candidate, mode, float(np.max(gap))
    signed_gap = float(np.max(np.abs(candidates[0][1] - target)))
    production_gap = float(np.max(np.abs(candidates[1][1] - target)))
    raise ValueError(
        f"completion {mnemonic} does not reproduce well aggregate {mnemonic.replace('C', 'W', 1)} for {well_id}: "
        f"signed_max_abs={signed_gap:.6g}, production_only_max_abs={production_gap:.6g}"
    )


def _aggregate_diagnostics(
    copr_values: np.ndarray,
    copt_values: np.ndarray,
    well_rate: np.ndarray,
    well_total: np.ndarray,
    indices: np.ndarray,
) -> dict[str, float | int]:
    """Summarize completion-to-well consistency on one explicit time horizon."""
    selected_copr = copr_values[:, indices]
    selected_copt = copt_values[:, indices]
    selected_rate = well_rate[indices]
    selected_total = well_total[indices]
    signed_rate = selected_copr.sum(axis=0)
    production_rate = np.maximum(selected_copr, 0.0).sum(axis=0)
    scale = np.maximum(1.0, np.abs(selected_rate))
    return {
        "signed_rate_max_abs_gap": float(np.max(np.abs(signed_rate - selected_rate))),
        "production_only_rate_max_abs_gap": float(np.max(np.abs(production_rate - selected_rate))),
        "signed_rate_max_relative_gap": float(np.max(np.abs(signed_rate - selected_rate) / scale)),
        "production_only_rate_max_relative_gap": float(np.max(np.abs(production_rate - selected_rate) / scale)),
        "rate_weight_fallback_points": int(
            (np.abs(selected_copr).sum(axis=0) <= 1e-10).sum()
        ),
        "copt_nonmonotonic_points": int(
            sum(np.min(np.diff(values)) < -1e-6 for values in selected_copt)
        ),
        "aggregate_copt_max_relative_gap": float(
            np.max(np.abs(selected_copt.sum(axis=0) - selected_total) / np.maximum(1.0, np.abs(selected_total)))
        ),
    }


def _completion_mass_vectors(
    summary: Summary,
    dates: list[date],
    well_ids: tuple[str, ...],
    well_vectors: Mapping[str, np.ndarray],
    dimensions: tuple[int, int, int],
    pvt_numbers: list[int],
    density_by_region: Mapping[int, float],
    schedule_connections: set[tuple[str, int, int, int]],
    audit_start_index: int = 0,
    audit_indices: Sequence[int] | None = None,
    womt_source: str = "well_volume",
) -> tuple[dict[str, np.ndarray], list[dict[str, Any]], dict[str, Any]]:
    if womt_source not in {"well_volume", "completion_volume"}:
        raise ValueError(f"unsupported WOMT source: {womt_source}")
    keys_by_mnemonic: dict[str, dict[tuple[str, tuple[int, int, int]], list[str]]] = {"COPR": {}, "COPT": {}}
    for raw_key in summary.keys():
        key = str(raw_key)
        prefix = key.split(":", 1)[0].upper()
        if prefix in keys_by_mnemonic:
            mnemonic, well_id, coordinates = _completion_key(key, dimensions)
            if well_id not in well_ids:
                raise ValueError(f"OPM completion summary contains unknown well {well_id}")
            connection = (well_id, *coordinates)
            if connection not in schedule_connections:
                raise ValueError(f"OPM completion summary contains unscheduled connection {key}")
            i, j, k = coordinates
            if not (1 <= i <= dimensions[0] and 1 <= j <= dimensions[1] and 1 <= k <= dimensions[2]):
                raise ValueError(f"OPM completion summary location is outside Model Z grid: {key}")
            region = int(pvt_numbers[(k - 1) * dimensions[0] * dimensions[1] + (j - 1) * dimensions[0] + (i - 1)])
            if region == 0 or region not in density_by_region:
                raise ValueError(f"OPM completion summary location has no active PVT density: {key}")
            keys_by_mnemonic[mnemonic].setdefault((well_id, coordinates), []).append(key)
    if not keys_by_mnemonic["COPR"] or not keys_by_mnemonic["COPT"]:
        raise ValueError("provisional OPM export requires completion-level COPR and COPT vectors")
    copr_connections = set(keys_by_mnemonic["COPR"])
    copt_connections = set(keys_by_mnemonic["COPT"])
    if copr_connections != copt_connections:
        raise ValueError("COPR and COPT completion inventories differ")

    records: list[dict[str, Any]] = []
    mass_vectors: dict[str, np.ndarray] = {}
    records_by_well: dict[str, list[dict[str, Any]]] = {well_id: [] for well_id in well_ids}
    for well_id, coordinates in sorted(copr_connections):
        copr_keys = keys_by_mnemonic["COPR"][(well_id, coordinates)]
        copt_keys = keys_by_mnemonic["COPT"][(well_id, coordinates)]
        i, j, k = coordinates
        region = int(pvt_numbers[(k - 1) * dimensions[0] * dimensions[1] + (j - 1) * dimensions[0] + (i - 1)])
        record = {
            "well_id": well_id,
            "i": i,
            "j": j,
            "k": k,
            "pvt_region": region,
            "density_kg_m3": float(density_by_region[region]),
            "copr": _deduplicated_vector(summary, copr_keys, len(dates)),
            "copt": _deduplicated_vector(summary, copt_keys, len(dates)),
        }
        records.append(record)
        records_by_well[well_id].append(record)

    aggregate_diagnostics: dict[str, dict[str, float | int]] = {}
    post_start_aggregate_diagnostics: dict[str, dict[str, float | int]] = {}
    fallback_wells: list[str] = []
    full_indices = np.arange(len(dates), dtype=np.int64)
    if not 0 <= audit_start_index < len(dates):
        raise ValueError("audit_start_index must select a date in the OPM summary")
    if audit_indices is None:
        post_start_indices = np.arange(audit_start_index, len(dates), dtype=np.int64)
    else:
        post_start_indices = np.asarray(list(audit_indices), dtype=np.int64)
        if post_start_indices.size == 0 or np.any(post_start_indices < audit_start_index):
            raise ValueError("audit_indices must contain non-empty post-start summary indices")
        if np.any(post_start_indices >= len(dates)):
            raise ValueError("audit_indices must be within the OPM summary")
    for well_id in well_ids:
        well_records = records_by_well[well_id]
        if not well_records:
            raise ValueError(f"OPM completion summary has no completions for well {well_id}")
        copr_values = np.stack([record["copr"] for record in well_records], axis=0)
        densities = np.asarray([record["density_kg_m3"] for record in well_records], dtype=np.float64)
        weights = np.abs(copr_values)
        weight_sum = weights.sum(axis=0)
        static_density = float(np.mean(densities))
        effective_density = np.full(len(dates), static_density, dtype=np.float64)
        weighted = (weights * densities[:, None]).sum(axis=0)
        has_flow = weight_sum > 1e-10
        effective_density[has_flow] = weighted[has_flow] / weight_sum[has_flow]
        if not np.all(has_flow):
            fallback_wells.append(well_id)

        well_rate = np.asarray(well_vectors[f"WOPR:{well_id}"], dtype=np.float64)
        well_total = np.asarray(well_vectors[f"WOPT:{well_id}"], dtype=np.float64)
        if np.min(well_rate) < -1e-6:
            raise ValueError(f"OPM WOPR is negative for well {well_id}")
        total_increment = np.diff(np.concatenate(([0.0], well_total)))
        if np.min(total_increment) < -1e-6:
            raise ValueError(f"OPM WOPT is not cumulative/non-decreasing for well {well_id}")
        copt_values = np.stack([record["copt"] for record in well_records], axis=0)
        completion_mass_total: np.ndarray | None = None
        mass_vectors[f"WOMR:{well_id}"] = np.maximum(well_rate, 0.0) * effective_density / 1000.0
        if womt_source == "well_volume":
            mass_vectors[f"WOMT:{well_id}"] = np.cumsum(np.maximum(total_increment, 0.0) * effective_density / 1000.0)
        else:
            completion_mass_total = _completion_mass_total(
                copt_values,
                densities,
                f"aggregate COPT mass:{well_id}",
                check_indices=audit_indices,
            )
            mass_vectors[f"WOMT:{well_id}"] = completion_mass_total

        aggregate_diagnostics[well_id] = {
            "completion_count": len(well_records),
            **_aggregate_diagnostics(copr_values, copt_values, well_rate, well_total, full_indices),
        }
        post_start_aggregate_diagnostics[well_id] = {
            "completion_count": len(well_records),
            **_aggregate_diagnostics(copr_values, copt_values, well_rate, well_total, post_start_indices),
        }
        if completion_mass_total is not None:
            aggregate_diagnostics[well_id]["completion_mass_nonmonotonic_points"] = int(
                np.sum(np.diff(completion_mass_total) < -1e-6)
            )
            post_start_mass = completion_mass_total[post_start_indices]
            post_start_aggregate_diagnostics[well_id]["completion_mass_nonmonotonic_points"] = int(
                np.sum(np.diff(post_start_mass) < -1e-6)
            )
    diagnostics = {
        "completion_count": len(records),
        "mass_conversion": (
            "WOPR/WOPT with absolute COPR completion-flow density weights"
            if womt_source == "well_volume"
            else "WOPR/COPT with absolute COPR rate weights and native COPT completion totals"
        ),
        "womt_source": womt_source,
        "rate_weight_fallback_wells": fallback_wells,
        "aggregate_diagnostics_by_well": aggregate_diagnostics,
        "post_start": {
            "start_index": audit_start_index,
            "start_date": dates[audit_start_index].isoformat(),
            "date_count": int(post_start_indices.size),
            "aggregate_diagnostics_by_well": post_start_aggregate_diagnostics,
            "rate_weight_fallback_wells": [
                well_id
                for well_id, values in post_start_aggregate_diagnostics.items()
                if values["rate_weight_fallback_points"] > 0
            ],
        },
    }
    return mass_vectors, records, diagnostics


def _current_controls(parsed: Any, dates: list[date], well_ids: tuple[str, ...]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    by_date = {step.date: {control.well_id: control for control in step.controls} for step in parsed.schedule.steps}
    state = {well_id: (WellMode.SHUT, 0.0) for well_id in well_ids}
    last_change = {well_id: -1 for well_id in well_ids}
    controls = np.zeros((len(dates), len(well_ids), 7), dtype=np.float64)
    modes = np.zeros((len(dates), len(well_ids), 3), dtype=np.float64)
    for time_index, point_date in enumerate(dates):
        previous = dict(state)
        for well_id, control in by_date.get(point_date, {}).items():
            state[well_id] = (control.mode, float(control.target_rate))
            last_change[well_id] = time_index
        for well_index, well_id in enumerate(well_ids):
            mode, target = state[well_id]
            previous_mode, previous_target = previous[well_id]
            producer = float(mode is WellMode.PRODUCER)
            injector = float(mode is WellMode.INJECTOR)
            shut = float(mode is WellMode.SHUT)
            changed = float(mode is not previous_mode or target != previous_target)
            controls[time_index, well_index] = (
                target,
                producer,
                injector,
                shut,
                target - previous_target,
                changed,
                float(0 if last_change[well_id] < 0 else time_index - last_change[well_id]),
            )
            modes[time_index, well_index] = (producer, injector, shut)
    return controls, modes, np.asarray([last_change[well_id] for well_id in well_ids], dtype=np.float64)


def _write_csv(path: Path, dates: list[date], well_ids: tuple[str, ...], vectors: Mapping[str, np.ndarray]) -> None:
    fields = ("date", "well_id", *RAW_FIELDS)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(fields)
        for time_index, point_date in enumerate(dates):
            for well_id in well_ids:
                def value(name: str) -> float:
                    return float(vectors[f"{name}:{well_id}"][time_index])

                writer.writerow(
                    (
                        point_date.isoformat(),
                        well_id,
                        value("WLPT"),
                        value("WLPR"),
                        value("WOMT"),
                        value("WOMR"),
                        value("WWIR"),
                        value("WWIT"),
                        value("WBP9"),
                        value("WBHP"),
                    )
                )


def _write_native_csv(path: Path, dates: list[date], well_ids: tuple[str, ...], vectors: Mapping[str, np.ndarray]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("date", "well_id", *NATIVE_FIELDS))
        for time_index, point_date in enumerate(dates):
            for well_id in well_ids:
                writer.writerow((point_date.isoformat(), well_id, *(float(vectors[f"{name}:{well_id}"][time_index]) for name in NATIVE_FIELDS)))


def _write_completion_csv(path: Path, dates: list[date], records: list[dict[str, Any]], indices: Sequence[int]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("date", "well_id", "i", "j", "k", "pvt_region", "density_kg_m3", "COPR", "COPT"))
        for time_index, point_date in enumerate(dates):
            source_index = indices[time_index]
            for record in records:
                writer.writerow(
                    (
                        point_date.isoformat(),
                        record["well_id"],
                        record["i"],
                        record["j"],
                        record["k"],
                        record["pvt_region"],
                        record["density_kg_m3"],
                        float(record["copr"][source_index]),
                        float(record["copt"][source_index]),
                    )
                )


def export(
    summary_path: Path,
    schedule_path: Path,
    data_path: Path,
    props_path: Path,
    regions_path: Path,
    output_dir: Path,
    *,
    start_date: date = START_DATE,
    womt_source: str = "well_volume",
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    compatibility_manifest_path = summary_path.parent / "opm_compatibility_manifest.json"
    compatibility_manifest = json.loads(compatibility_manifest_path.read_text(encoding="utf-8"))
    if compatibility_manifest.get("output_surface") != "provisional_opm_completion_volume":
        raise ValueError(
            "exporter requires a provisional_opm_completion_volume run with COPR/COPT; "
            f"got {compatibility_manifest.get('output_surface')!r}"
        )
    parsed = ModelZScheduleParser().parse(schedule_path)
    well_ids = tuple(location.well_id for location in parsed.locations)
    if len(well_ids) != 103:
        raise ValueError(f"expected 103 Model Z wells, found {len(well_ids)}")
    summary = Summary(str(summary_path))
    all_dates, vectors, units = _vectors(summary, well_ids)
    for mnemonic in ("WLPT", "WOPT", "WWIT"):
        for well_id in well_ids:
            _assert_non_decreasing(vectors[f"{mnemonic}:{well_id}"], f"{mnemonic}:{well_id}")
    if start_date not in all_dates:
        raise ValueError(f"OPM summary does not contain management start date {start_date.isoformat()}")
    start_index = all_dates.index(start_date)
    anchor_index = start_index - 1
    if anchor_index < 0:
        raise ValueError("OPM summary has no pre-start cumulative anchor")
    dimensions, pvt_numbers, density_kg_m3_by_region, schedule_connections = _pvt_inventory(
        schedule_path, data_path, props_path, regions_path
    )
    schedule_dates = {step.date for step in parsed.schedule.steps if step.date >= start_date}
    canonical_indices = _canonical_indices(all_dates, schedule_dates, start_date)
    dates = [all_dates[index] for index in canonical_indices]
    mass_vectors, completion_records, completion_diagnostics = _completion_mass_vectors(
        summary,
        all_dates,
        well_ids,
        vectors,
        dimensions,
        pvt_numbers,
        density_kg_m3_by_region,
        schedule_connections,
        audit_start_index=start_index,
        audit_indices=canonical_indices,
        womt_source=womt_source,
    )
    vectors = {**vectors, **mass_vectors}
    native_csv = output_dir / "native_summary.csv"
    raw_csv = output_dir / "raw.csv"
    post_vectors = {key: values[start_index:] for key, values in vectors.items()}
    canonical_vectors = {key: values[canonical_indices] for key, values in vectors.items()}
    _write_native_csv(output_dir / "native_summary_full.csv", all_dates[start_index:], well_ids, post_vectors)
    _write_native_csv(native_csv, dates, well_ids, canonical_vectors)
    _write_csv(raw_csv, dates, well_ids, canonical_vectors)
    _write_completion_csv(output_dir / "native_completion_summary.csv", dates, completion_records, canonical_indices)

    anchor = {
        "WLPT": np.asarray([vectors[f"WLPT:{well_id}"][anchor_index] for well_id in well_ids], dtype=np.float64),
        "WOMT": np.asarray([vectors[f"WOMT:{well_id}"][anchor_index] for well_id in well_ids], dtype=np.float64),
        "WWIT": np.asarray([vectors[f"WWIT:{well_id}"][anchor_index] for well_id in well_ids], dtype=np.float64),
    }
    anchor_path = output_dir / "pre_start_cumulative.npz"
    np.savez_compressed(anchor_path, **anchor)

    controls_all, modes_all, _ = _current_controls(parsed, all_dates, well_ids)
    controls = controls_all[canonical_indices]
    modes = modes_all[canonical_indices]
    first_date = dates[0]
    initial = np.column_stack(
        (
            modes[0],
            np.asarray([vectors[f"WLPR:{well_id}"][start_index] for well_id in well_ids]),
            np.asarray([vectors[f"WOMR:{well_id}"][start_index] for well_id in well_ids]),
            np.asarray([vectors[f"WWIR:{well_id}"][start_index] for well_id in well_ids]),
            np.asarray([vectors[f"WBHP:{well_id}"][start_index] for well_id in well_ids]),
            np.asarray([vectors[f"WBP9:{well_id}"][start_index] for well_id in well_ids]),
        )
    )
    static = np.asarray([[location.i, location.j] for location in parsed.locations], dtype=np.float64)
    np.save(output_dir / "static_well_features.npy", static)
    np.save(output_dir / "initial_dynamic_state.npy", initial)
    np.save(output_dir / "controls.npy", controls)

    transformed_grid = summary_path.parent / "Model_Z_grid.inc"
    overlay = summary_path.parent / "Model_Z_summary_opm_overlay.inc"
    schedule_hash = sha256_file(schedule_path)
    variant_path = summary_path.parent / "schedule_variant.json"
    schedule_variant = (
        json.loads(variant_path.read_text(encoding="utf-8")) if variant_path.is_file() else None
    )
    scenario_identity = _scenario_identity(schedule_variant, output_dir.parent.name)
    config_hash = _simulator_config_hash(
        canonical_dates=dates,
        density_kg_m3_by_region=density_kg_m3_by_region,
        start_date=start_date,
    )
    spec = {
        "schema_version": "aios.track2.scenario-source.v1",
        "scenario_id": f"opm-provisional-{scenario_identity}",
        "run_id": scenario_identity,
        "model_z_hash": compatibility_manifest["source_archive_sha256"],
        "simulator_name": "strict-opm-flow",
        "simulator_version": "2026.04",
        "simulator_config_hash": config_hash,
        "schedule_hash": schedule_hash,
        "initial_state_source": "full-history-through-pre-start-snapshot",
        "provenance": "provisional_strict_opm",
        "feature_schema_version": "model-z-runtime-features-v1",
        "well_ids": list(well_ids),
        "dates": [value.isoformat() for value in dates],
        "static_well_features": "static_well_features.npy",
        "initial_dynamic_state": "initial_dynamic_state.npy",
        "controls": "controls.npy",
        "scenario_features": None,
        "valid_mask": None,
        "pre_start_cumulative_npz": "pre_start_cumulative.npz",
        "feature_names": FEATURE_NAMES,
        "time_semantics": {
            "management_start_date": start_date.isoformat(),
            "control_effective_at": "period_start_from_schedule_DATES",
            "target_interval": "[date,next_date)",
            "first_interval_anchor": "pre_start_snapshot",
        },
        "units": {
            "WLPT": "m3",
            "WLPR": units["WLPR"],
            "WOMT": "t (derived from completion COPT and Model Z PVT density)",
            "WOMR": "t/day (derived from completion COPR and Model Z PVT density)",
            "WWIR": units["WWIR"],
            "WWIT": units["WWIT"],
            "THP": units["WBP9"],
            "BHP": units["WBHP"],
        },
        "source_mapping": {
            "WLPT": "WLPT",
            "WLPR": "WLPR",
            "WOMT": (
                "cumsum(diff(WOPT) * effective_density(abs(COPR), PVTNUM) / 1000 kg/t)"
                if womt_source == "well_volume"
                else "sum(COPT * DENSITY[PVTNUM]) / 1000 kg/t"
            ),
            "WOMR": "WOPR * effective_density(abs(COPR), PVTNUM) / 1000 kg/t",
            "WWIR": "WWIR",
            "WWIT": "WWIT",
            "THP": "WBP9",
            "BHP": "WBHP",
        },
        "convergence_status": "converged_with_timestep_chopping",
        "weff_policy": "constant_one_except_shut_zero",
        "metadata": {
            "compatibility_transform_sha256": sha256_file(transformed_grid),
            "summary_overlay_sha256": sha256_file(overlay),
            "simulator_image_digest": IMAGE_DIGEST,
            "native_source_sha256": sha256_file(native_csv),
            "native_source_path": native_csv.name,
            "native_full_source_sha256": sha256_file(output_dir / "native_summary_full.csv"),
            "native_full_source_path": "native_summary_full.csv",
            "native_source_fields": list(NATIVE_FIELDS),
            "native_report_dates_total": len(all_dates) - start_index,
            "canonical_output_dates_total": len(dates),
            "canonical_grid_source": "exact_schedule_DATES_plus_final_native_report_date",
            "schedule_variant": schedule_variant,
            "oil_mass_conversion": {
                "status": "provisional_flow_weighted_density_proxy",
                "equation_rate": "WOMR[t/day] = WOPR[m3/day] * sum(abs(COPR[c]) * density[c]) / sum(abs(COPR[c])) / 1000[kg/t]",
                "equation_total": (
                    "WOMT[t] = cumsum(diff(WOPT[m3]) * effective_density[t] / 1000[kg/t])"
                    if womt_source == "well_volume"
                    else "WOMT[t] = sum(COPT[c] * density[c] for c in completions) / 1000[kg/t]"
                ),
                "volume_authority": (
                    "OPM WOPR/WOPT well-level output"
                    if womt_source == "well_volume"
                    else "OPM COPT completion-level output for explicit provisional experiment"
                ),
                "completion_diagnostic": (
                    "OPM COPR/COPT retained; their well aggregate is not treated as a label gate"
                    if womt_source == "well_volume"
                    else "OPM COPT completion aggregate is used for WOMT and checked on canonical dates"
                ),
                "womt_source": womt_source,
                "density_kg_per_m3_by_region": density_kg_m3_by_region,
                "density_source": "Model_Z_props.inc DENSITY",
                "active_pvt_regions": sorted(density_kg_m3_by_region),
                "completion_count": completion_diagnostics["completion_count"],
                "aggregate_parity": completion_diagnostics,
                "parity_status": "not_available_without_authoritative_reference",
            },
            "opm_summary_dates_total": len(all_dates),
            "pre_start_anchor_date": all_dates[anchor_index].isoformat(),
            "first_target_date": first_date.isoformat(),
        },
    }
    spec_path = output_dir / "scenario.json"
    spec_path.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return spec_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--schedule", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--props", type=Path, required=True)
    parser.add_argument("--regions", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--womt-source",
        choices=("well_volume", "completion_volume"),
        default="well_volume",
        help="WOMT proxy source; completion_volume is an explicit provisional experiment",
    )
    args = parser.parse_args()
    print(
        export(
            args.summary,
            args.schedule,
            args.data,
            args.props,
            args.regions,
            args.output_dir,
            womt_source=args.womt_source,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
