from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import date
import calendar
import json
from pathlib import Path
from statistics import mean
from typing import Iterable

import numpy as np

from aios_track2.data import ModelZScheduleParser
from aios_track2.domain import Provenance, Trajectory, TrajectoryPoint, WellMode
from aios_track2.economics import OfficialChddAdapter
from aios_track2.graph import build_knn_graph
from aios_track2.paths import discover_repo_root


def _quantiles(values: Iterable[float]) -> dict[str, float | None]:
    items = np.asarray(list(values), dtype=np.float64)
    if items.size == 0:
        return {"min": None, "p10": None, "p50": None, "p90": None, "p95": None, "max": None, "mean": None}
    return {
        "min": float(np.min(items)),
        "p10": float(np.quantile(items, 0.10)),
        "p50": float(np.quantile(items, 0.50)),
        "p90": float(np.quantile(items, 0.90)),
        "p95": float(np.quantile(items, 0.95)),
        "max": float(np.max(items)),
        "mean": float(np.mean(items)),
    }


def _top(counter: Counter[str], n: int = 10) -> list[dict[str, int | str]]:
    return [{"key": key, "count": count} for key, count in counter.most_common(n)]


def analyze_model_z() -> dict[str, object]:
    repo = discover_repo_root()
    schedule_path = (
        repo
        / "external"
        / "organizer"
        / "model_z"
        / "original"
        / "extracted"
        / "Model_Z"
        / "Model_Z_sch.inc"
    )
    parsed = ModelZScheduleParser().parse(schedule_path)
    raw_text = schedule_path.read_text(encoding="utf-8", errors="replace")
    schedule = parsed.schedule
    graph = build_knn_graph(parsed.locations, k=4, region_size=20)

    mode_counts: Counter[str] = Counter()
    rates_by_mode: dict[str, list[float]] = defaultdict(list)
    nonzero_rates_by_mode: dict[str, list[float]] = defaultdict(list)
    controls_per_step: list[int] = []
    active_controls_per_step: list[int] = []
    year_counts: Counter[str] = Counter()
    well_event_counts: Counter[str] = Counter()
    well_modes: dict[str, set[str]] = defaultdict(set)
    explicit_dates_by_well: dict[str, list[date]] = defaultdict(list)
    explicit_controls_by_well: dict[str, list[tuple[date, str, float]]] = defaultdict(list)

    for step in schedule.steps:
        controls_per_step.append(len(step.controls))
        active_controls_per_step.append(sum(control.mode is not WellMode.SHUT for control in step.controls))
        year_counts[str(step.date.year)] += len(step.controls)
        for control in step.controls:
            mode = control.mode.value
            mode_counts[mode] += 1
            rates_by_mode[mode].append(control.target_rate)
            if control.target_rate > 0:
                nonzero_rates_by_mode[mode].append(control.target_rate)
            well_event_counts[control.well_id] += 1
            well_modes[control.well_id].add(mode)
            explicit_dates_by_well[control.well_id].append(step.date)
            explicit_controls_by_well[control.well_id].append((step.date, mode, control.target_rate))

    date_gaps = [
        (right.date - left.date).days
        for left, right in zip(schedule.steps, schedule.steps[1:])
    ]
    same_mode_deltas: dict[str, list[float]] = defaultdict(list)
    all_mode_transitions: Counter[str] = Counter()
    active_mode_transitions: Counter[str] = Counter()
    days_between_controls: list[int] = []
    zero_delta_count = 0
    delta_count = 0
    changed_delta_count = 0

    for well_id, controls in explicit_controls_by_well.items():
        del well_id
        for (prev_date, prev_mode, prev_rate), (next_date, next_mode, next_rate) in zip(controls, controls[1:]):
            days_between_controls.append((next_date - prev_date).days)
            transition = f"{prev_mode}->{next_mode}"
            all_mode_transitions[transition] += 1
            if prev_mode != "shut" or next_mode != "shut":
                active_mode_transitions[transition] += 1
            if prev_mode == next_mode and prev_mode != "shut":
                delta = abs(next_rate - prev_rate)
                same_mode_deltas[prev_mode].append(delta)
                delta_count += 1
                if delta == 0:
                    zero_delta_count += 1
                else:
                    changed_delta_count += 1

    role_classes = Counter(
        "both_producer_and_injector"
        if {"producer", "injector"}.issubset(modes)
        else "producer_only"
        if "producer" in modes
        else "injector_only"
        if "injector" in modes
        else "shut_only"
        for modes in well_modes.values()
    )
    shut_wells = sorted(well for well, modes in well_modes.items() if "shut" in modes)
    region_counts = Counter(graph.regions.values())
    edge_distances = [edge.distance for edge in graph.edges]
    coordinate_i = [location.i for location in parsed.locations]
    coordinate_j = [location.j for location in parsed.locations]
    wells_by_coordinate: dict[tuple[int, int], list[str]] = defaultdict(list)
    for location in parsed.locations:
        wells_by_coordinate[(location.i, location.j)].append(location.well_id)
    duplicate_coordinates = {
        f"{coord[0]},{coord[1]}": sorted(wells)
        for coord, wells in sorted(wells_by_coordinate.items())
        if len(wells) > 1
    }

    return {
        "evidence_label": "DATA OBSERVATION from supported parsed schedule controls, not physics validation",
        "schedule_path": str(schedule_path),
        "wells_declared": len(parsed.locations),
        "schedule_steps_with_supported_controls": len(schedule.steps),
        "first_date": schedule.steps[0].date.isoformat(),
        "last_date": schedule.steps[-1].date.isoformat(),
        "step_date_gap_days": _quantiles(date_gaps),
        "controls_per_step": _quantiles(controls_per_step),
        "active_controls_per_step": _quantiles(active_controls_per_step),
        "mode_control_counts": dict(mode_counts),
        "raw_schedule_shut_line_count": raw_text.count("'SHUT'"),
        "raw_schedule_welopen_keyword_count": raw_text.upper().count("WELOPEN"),
        "parser_semantics_note": (
            "Parsed schedule stores at most one control per well/date; raw SHUT rows can be overwritten "
            "when another supported control for the same well/date appears later in the same date block."
        ),
        "nonzero_rate_quantiles_by_mode": {
            mode: _quantiles(values) for mode, values in sorted(nonzero_rates_by_mode.items())
        },
        "all_rate_quantiles_by_mode": {
            mode: _quantiles(values) for mode, values in sorted(rates_by_mode.items())
        },
        "wells_by_observed_role_class": dict(role_classes),
        "wells_with_explicit_shut_events": len(shut_wells),
        "example_shut_wells": shut_wells[:20],
        "explicit_control_events_per_well": _quantiles(well_event_counts.values()),
        "top_wells_by_explicit_control_events": _top(well_event_counts),
        "days_between_explicit_controls_per_well": _quantiles(days_between_controls),
        "mode_transitions_all": dict(all_mode_transitions),
        "mode_transitions_active": dict(active_mode_transitions),
        "same_mode_rate_delta_quantiles": {
            mode: _quantiles(values) for mode, values in sorted(same_mode_deltas.items())
        },
        "same_mode_delta_counts": {
            "total": delta_count,
            "zero": zero_delta_count,
            "changed": changed_delta_count,
            "zero_fraction": zero_delta_count / delta_count if delta_count else None,
        },
        "control_rows_by_year_top": _top(year_counts, 12),
        "coordinate_extent": {
            "i_min": min(coordinate_i),
            "i_max": max(coordinate_i),
            "j_min": min(coordinate_j),
            "j_max": max(coordinate_j),
        },
        "duplicate_well_coordinates": duplicate_coordinates,
        "region_size_20_cell_count": len(region_counts),
        "region_size_20_occupancy": _quantiles(region_counts.values()),
        "top_region_size_20_occupancy": _top(region_counts, 10),
        "knn_k4_edge_count": len(graph.edges),
        "knn_k4_edge_distance": _quantiles(edge_distances),
    }


def _trajectory_case(case_name: str, monthly_rows: list[dict[str, object]]) -> Trajectory:
    points: list[TrajectoryPoint] = []
    for row in monthly_rows:
        dt = row["date"]
        assert isinstance(dt, date)
        days = calendar.monthrange(dt.year, dt.month)[1]
        liquid_rate = float(row.get("wlpr", 0.0))
        oil_rate = float(row.get("womr", 0.0))
        injection_rate = float(row.get("wwir", 0.0))
        mode = WellMode.PRODUCER if liquid_rate > 0 or oil_rate > 0 else WellMode.INJECTOR if injection_rate > 0 else WellMode.SHUT
        points.append(
            TrajectoryPoint(
                dt,
                str(row.get("well", "P_SYN")),
                mode,
                wlpr=liquid_rate,
                womr=oil_rate,
                wwir=injection_rate,
                bhp=float(row.get("bhp", 150.0 if injection_rate == 0 else 250.0)),
                thp=float(row.get("thp", 30.0)),
                monthly_liquid=liquid_rate * days,
                monthly_oil=oil_rate * days,
                monthly_injection=injection_rate * days,
                weff=1.0 if mode is not WellMode.SHUT else 0.0,
            )
        )
    return Trajectory(tuple(sorted(points, key=lambda item: (item.date, item.well_id))), case_name, Provenance.SYNTHETIC_MOCK)


def _months(start_year: int, start_month: int, count: int) -> list[date]:
    items: list[date] = []
    year = start_year
    month = start_month
    for _ in range(count):
        items.append(date(year, month, 1))
        month += 1
        if month == 13:
            year += 1
            month = 1
    return items


def analyze_chdd_sensitivity() -> dict[str, object]:
    chdd = OfficialChddAdapter()
    months = _months(2025, 1, 24)

    cases: dict[str, list[dict[str, object]]] = {}
    cases["base_oil30_liquid100"] = [{"date": dt, "wlpr": 100, "womr": 30} for dt in months]
    cases["higher_oil40_same_liquid100"] = [{"date": dt, "wlpr": 100, "womr": 40} for dt in months]
    cases["higher_liquid130_same_oil30"] = [{"date": dt, "wlpr": 130, "womr": 30} for dt in months]
    cases["base_plus_injection100_no_physics_benefit"] = [
        {"date": dt, "well": "P_SYN", "wlpr": 100, "womr": 30} for dt in months
    ] + [{"date": dt, "well": "I_SYN", "wwir": 100} for dt in months]
    cases["same_total_oil_delayed_to_year2"] = [
        {"date": dt, "wlpr": 0, "womr": 0} if index < 12 else {"date": dt, "wlpr": 200, "womr": 60}
        for index, dt in enumerate(months)
    ]
    cases["same_total_oil_front_loaded_year1"] = [
        {"date": dt, "wlpr": 200, "womr": 60} if index < 12 else {"date": dt, "wlpr": 0, "womr": 0}
        for index, dt in enumerate(months)
    ]

    results: dict[str, dict[str, object]] = {}
    for name, rows in cases.items():
        trajectory = _trajectory_case(name, rows)
        result = chdd.evaluate(chdd.records_from_trajectory(trajectory), name=name)
        results[name] = {
            "total_chdd_m": result.total_chdd_m,
            "summary": {
                "totalOilKt": result.summary.get("totalOilKt"),
                "totalLiquidKt": result.summary.get("totalLiquidKt"),
                "totalInjectionK": result.summary.get("totalInjectionK"),
                "totalInflowM": result.summary.get("totalInflowM"),
                "totalOutflowM": result.summary.get("totalOutflowM"),
            },
        }
    base = float(results["base_oil30_liquid100"]["total_chdd_m"])
    for payload in results.values():
        payload["delta_vs_base_m"] = float(payload["total_chdd_m"]) - base

    front = float(results["same_total_oil_front_loaded_year1"]["total_chdd_m"])
    delayed = float(results["same_total_oil_delayed_to_year2"]["total_chdd_m"])
    return {
        "evidence_label": "EXPERIMENTAL RESULT from synthetic economic trajectories through official CHDD; not reservoir physics",
        "official_chdd_version": chdd.official_version,
        "cases": results,
        "front_loaded_minus_delayed_same_total_oil_m": front - delayed,
        "interpretation_limits": [
            "These cases isolate CHDD economics only.",
            "They do not model reservoir response, pressure support, or feasible well behavior.",
        ],
    }


def main() -> int:
    repo = discover_repo_root()
    payload = {
        "generated_by": "experiments/research_model_z_analysis.py",
        "model_z": analyze_model_z(),
        "chdd_sensitivity": analyze_chdd_sensitivity(),
    }
    output = repo / "outputs" / "analysis" / "research_model_z_analysis.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "sections": list(payload)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
