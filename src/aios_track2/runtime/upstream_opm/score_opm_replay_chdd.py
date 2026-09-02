"""Score an OPM replay label export through the official CHDD adapter.

The first management interval is reconstructed from the explicit
``pre_start_cumulative.npz`` anchor. This keeps replay scoring aligned with the
training/data contract and avoids treating accumulated pre-2007 quantities as
zero-origin data.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

import numpy as np

from aios_track2.economics import OfficialChddAdapter


_CUMULATIVE_FIELDS = ("WLPT", "WOMT", "WWIT")


def build_records(label_dir: str | Path, *, months: int = 12) -> tuple[list[dict[str, Any]], list[str], dict[str, Any]]:
    """Build official-CHDD records from an exported OPM label directory."""
    label_dir = Path(label_dir)
    spec = json.loads((label_dir / "scenario.json").read_text(encoding="utf-8"))
    wells = tuple(str(value) for value in spec["well_ids"])
    dates = list(spec["dates"][:months])
    if len(dates) != months:
        raise ValueError(f"scenario contains {len(dates)} dates, expected at least {months}")

    controls = np.load(label_dir / "controls.npy")
    if controls.ndim != 3 or controls.shape[0] < months or controls.shape[1] != len(wells):
        raise ValueError("controls shape does not match requested dates and ordered well inventory")
    control_names = tuple(spec["feature_names"]["controls"])
    if "is_shut" not in control_names:
        raise ValueError("runtime control schema is missing is_shut")
    shut_index = control_names.index("is_shut")

    with np.load(label_dir / "pre_start_cumulative.npz") as anchors:
        missing = [field for field in _CUMULATIVE_FIELDS if field not in anchors]
        if missing:
            raise ValueError(f"pre-start anchor is missing {missing}")
        anchor = np.stack([np.asarray(anchors[field], dtype=np.float64) for field in _CUMULATIVE_FIELDS], axis=1)
    if anchor.shape != (len(wells), len(_CUMULATIVE_FIELDS)):
        raise ValueError("pre-start cumulative anchor does not match ordered well inventory")

    grouped: dict[str, dict[str, dict[str, str]]] = {}
    with (label_dir / "raw.csv").open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            grouped.setdefault(row["date"], {})[str(row["well_id"])] = row

    records: list[dict[str, Any]] = []
    previous = anchor
    well_index = {well: index for index, well in enumerate(wells)}
    for time_index, day in enumerate(dates):
        rows = grouped.get(day)
        if rows is None or set(rows) != set(wells):
            raise ValueError(f"raw OPM rows do not exactly cover ordered wells on {day}")
        current = np.asarray(
            [[float(rows[well][field]) for field in _CUMULATIVE_FIELDS] for well in wells],
            dtype=np.float64,
        )
        increments = current - previous
        for well in wells:
            index = well_index[well]
            row = rows[well]
            records.append(
                {
                    "DATA": day,
                    "well": well,
                    "WLPT": current[index, 0],
                    "WLPR": float(row["WLPR"]),
                    "WOMT": current[index, 1],
                    "WOMR": float(row["WOMR"]),
                    "WWIR": float(row["WWIR"]),
                    "WWIT": current[index, 2],
                    "THP": float(row["THP"]),
                    "BHP": float(row["BHP"]),
                    "WEFF": 0.0 if controls[time_index, index, shut_index] > 0.5 else 1.0,
                    "WLPT_Diff": increments[index, 0],
                    "WOMT_Diff": increments[index, 1],
                    "WWIT_Diff": increments[index, 2],
                }
            )
        previous = current
    return records, dates, spec


def score(label_dir: str | Path, *, months: int = 12) -> dict[str, Any]:
    records, dates, spec = build_records(label_dir, months=months)
    result = OfficialChddAdapter().evaluate(
        records,
        start_date=dates[0],
        name=str(spec["scenario_id"]),
    )
    return {
        "scenario_id": spec["scenario_id"],
        "total_chdd_m": result.total_chdd_m,
        "diagnostics": dict(result.diagnostics),
        "official_version": result.official_version,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-labels", type=Path, required=True)
    parser.add_argument("--replay-labels", type=Path, action="append", required=True)
    parser.add_argument("--months", type=int, default=12)
    args = parser.parse_args()
    if args.months <= 0:
        raise ValueError("--months must be positive")

    baseline = score(args.baseline_labels, months=args.months)
    payloads = []
    for replay_dir in args.replay_labels:
        replay = score(replay_dir, months=args.months)
        delta = replay["total_chdd_m"] - baseline["total_chdd_m"]
        payloads.append(
            {
                "baseline": baseline,
                "replay": replay,
                "delta_chdd_m": delta,
                "uplift_pct": delta / baseline["total_chdd_m"] * 100.0,
            }
        )
    print(json.dumps(payloads[0] if len(payloads) == 1 else payloads, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
