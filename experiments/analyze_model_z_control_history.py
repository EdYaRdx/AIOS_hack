"""Reproduce the Model Z control-history evidence used by search priors."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path
from typing import Iterable

import numpy as np

from aios_track2.data import ModelZScheduleParser
from aios_track2.domain import WellMode
from aios_track2.paths import discover_repo_root


def _quantiles(values: Iterable[float]) -> dict[str, float | None]:
    items = np.asarray(tuple(values), dtype=np.float64)
    if items.size == 0:
        return {key: None for key in ("min", "p50", "p90", "p95", "max")}
    return {
        "min": float(np.min(items)),
        "p50": float(np.quantile(items, 0.50)),
        "p90": float(np.quantile(items, 0.90)),
        "p95": float(np.quantile(items, 0.95)),
        "max": float(np.max(items)),
    }


def default_source_path() -> Path:
    return (
        discover_repo_root()
        / "external"
        / "organizer"
        / "model_z"
        / "original"
        / "extracted"
        / "Model_Z"
        / "Model_Z_sch.inc"
    )


def analyze_control_history(source_path: str | Path, *, period_start: date = date(2007, 1, 1)) -> dict[str, object]:
    path = Path(source_path).resolve()
    parsed = ModelZScheduleParser().parse(path)
    by_well: dict[str, list[tuple[date, WellMode, float]]] = defaultdict(list)
    for step in parsed.schedule.steps:
        for control in step.controls:
            by_well[control.well_id].append((step.date, control.mode, control.target_rate))

    all_pairs = Counter()
    period_pairs = Counter()
    producer_deltas: Counter[float] = Counter()
    injector_deltas: Counter[float] = Counter()
    changed_wells_by_month: Counter[str] = Counter()
    changed_wells: dict[str, set[str]] = defaultdict(set)
    for well_id, controls in by_well.items():
        for (previous_date, previous_mode, previous_rate), (next_date, next_mode, next_rate) in zip(
            controls, controls[1:], strict=False
        ):
            del previous_date
            if previous_mode is not next_mode or previous_mode is WellMode.SHUT:
                continue
            all_pairs["pairs"] += 1
            delta = abs(next_rate - previous_rate)
            all_pairs["unchanged" if delta == 0 else "changed"] += 1
            if next_date < period_start:
                continue
            period_pairs["pairs"] += 1
            period_pairs["unchanged" if delta == 0 else "changed"] += 1
            if delta == 0:
                continue
            target = producer_deltas if next_mode is WellMode.PRODUCER else injector_deltas
            target[float(delta)] += 1
            month = next_date.isoformat()
            changed_wells_by_month[month] += 1
            changed_wells[month].add(well_id)

    period_steps = tuple(step for step in parsed.schedule.steps if step.date >= period_start)
    period_end = period_steps[-1].date if period_steps else period_start
    return {
        "evidence_label": "DATA OBSERVATION from ModelZScheduleParser; not reservoir physics validation",
        "source_path": str(path),
        "source_period": {"start": period_start.isoformat(), "end": period_end.isoformat()},
        "well_count": len(parsed.locations),
        "monthly_steps": len(period_steps),
        "same_mode_pairs": dict(all_pairs),
        "period_same_mode_pairs": dict(period_pairs),
        "sparsity": (
            all_pairs["unchanged"] / all_pairs["pairs"] if all_pairs["pairs"] else None
        ),
        "producer_delta_distribution": {str(key): value for key, value in sorted(producer_deltas.items())},
        "injector_delta_distribution": {str(key): value for key, value in sorted(injector_deltas.items())},
        "producer_delta_quantiles": _quantiles(
            key for key, count in producer_deltas.items() for _ in range(count)
        ),
        "injector_delta_quantiles": _quantiles(
            key for key, count in injector_deltas.items() for _ in range(count)
        ),
        "producer_changed_samples": sum(producer_deltas.values()),
        "injector_changed_samples": sum(injector_deltas.values()),
        "changed_wells_by_month": {
            month: {
                "changed_controls": changed_wells_by_month[month],
                "changed_wells": len(changed_wells[month]),
            }
            for month in sorted(changed_wells_by_month)
        },
        "parser_overwritten_same_date_commands": sum(
            event.overwritten_by_later_same_date_command for event in parsed.command_events
        ),
        "semantics_note": (
            "Same-date commands are preserved in command_events; the effective schedule uses the later "
            "supported command for each well/date."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", type=Path, default=None, help="Model Z schedule source")
    parser.add_argument("--start-date", type=date.fromisoformat, default=date(2007, 1, 1))
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    result = analyze_control_history(args.path or default_source_path(), period_start=args.start_date)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
