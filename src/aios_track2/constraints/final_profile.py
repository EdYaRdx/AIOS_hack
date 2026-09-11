"""Published AIOS 2026 Track 2 final constraint profile.

This module is the single project-owned representation of the final organizer
case.  It does not replace organizer originals; it turns their operational
limits and repair calendar into typed, hashable runtime data.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import hashlib
import json
from typing import Any, Iterable, Mapping

from aios_track2.domain import ControlSchedule, WellMode


FINAL_TRACK2_PROFILE_ID = "aios-2026-track2-final-v1"


def _add_months(value: date, months: int) -> date:
    index = value.year * 12 + value.month - 1 + months
    return date(index // 12, index % 12 + 1, 1)


@dataclass(frozen=True, slots=True)
class RepairWindow:
    well_id: str
    well_mode: WellMode
    start: date
    end: date

    def __post_init__(self) -> None:
        if self.start >= self.end:
            raise ValueError("repair window start must be before end")

    def contains(self, value: date) -> bool:
        """Return true for the organizer-defined half-open interval [start, end)."""

        return self.start <= value < self.end

    def to_dict(self) -> dict[str, str]:
        return {
            "well_id": self.well_id,
            "well_mode": self.well_mode.value,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
        }


@dataclass(frozen=True, slots=True)
class FinalConstraintProfile:
    profile_id: str
    management_start: date
    management_end_exclusive: date
    total_injection_cap_m3_day: float
    total_liquid_cap_m3_day: float
    compensation_lower: float
    compensation_upper: float
    compensation_window_months: int
    reservoir_pressure_min_atm: float
    producer_bhp_min_atm: float
    injector_bhp_max_atm: float
    repairs: tuple[RepairWindow, ...]

    @property
    def management_months(self) -> int:
        return (
            (self.management_end_exclusive.year - self.management_start.year) * 12
            + self.management_end_exclusive.month
            - self.management_start.month
        )

    @property
    def management_dates(self) -> tuple[date, ...]:
        return tuple(_add_months(self.management_start, index) for index in range(self.management_months))

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "aios.track2.final-constraint-profile.v1",
            "profile_id": self.profile_id,
            "management_start": self.management_start.isoformat(),
            "management_end_exclusive": self.management_end_exclusive.isoformat(),
            "management_months": self.management_months,
            "total_injection_cap_m3_day": self.total_injection_cap_m3_day,
            "total_liquid_cap_m3_day": self.total_liquid_cap_m3_day,
            "compensation": {
                "formula": "field_monthly_water_injection / field_monthly_liquid_production",
                "lower": self.compensation_lower,
                "upper": self.compensation_upper,
                "window_months": self.compensation_window_months,
                "initial_window_semantics": "trailing_expanding_1_then_2_then_3_month_arithmetic_mean",
                "enforcement": "preference_warning_not_hard_reject",
            },
            "reservoir_pressure_min_atm": self.reservoir_pressure_min_atm,
            "producer_bhp_min_atm": self.producer_bhp_min_atm,
            "injector_bhp_max_atm": self.injector_bhp_max_atm,
            "repair_interval_semantics": "[start,end)",
            "repairs": [item.to_dict() for item in self.repairs],
        }

    @property
    def sha256(self) -> str:
        payload = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def constraint_config_kwargs(self) -> dict[str, Any]:
        """Return only deterministic engine settings; no duplicated profile data."""

        return {
            "constraint_profile_id": self.profile_id,
            "max_producer_liquid_rate": None,
            "max_injection_rate": None,
            "field_production_cap": self.total_liquid_cap_m3_day,
            "field_injection_cap": self.total_injection_cap_m3_day,
            "producer_bhp_min": self.producer_bhp_min_atm,
            "injector_bhp_max": self.injector_bhp_max_atm,
            "reservoir_pressure_min": self.reservoir_pressure_min_atm,
            "compensation_lower": self.compensation_lower,
            "compensation_upper": self.compensation_upper,
            "compensation_window_months": self.compensation_window_months,
            "required_unknown_constraints": (),
        }


FINAL_TRACK2_CONSTRAINT_PROFILE = FinalConstraintProfile(
    profile_id=FINAL_TRACK2_PROFILE_ID,
    management_start=date(2007, 1, 1),
    management_end_exclusive=date(2025, 9, 1),
    total_injection_cap_m3_day=600.0,
    total_liquid_cap_m3_day=600.0,
    compensation_lower=0.85,
    compensation_upper=1.15,
    compensation_window_months=3,
    reservoir_pressure_min_atm=108.0,
    producer_bhp_min_atm=50.0,
    injector_bhp_max_atm=300.0,
    repairs=(
        RepairWindow("90", WellMode.PRODUCER, date(2007, 4, 1), date(2007, 6, 1)),
        RepairWindow("27", WellMode.INJECTOR, date(2007, 12, 1), date(2008, 4, 1)),
        RepairWindow("54", WellMode.PRODUCER, date(2008, 3, 1), date(2008, 8, 1)),
        RepairWindow("59", WellMode.INJECTOR, date(2008, 10, 1), date(2009, 3, 1)),
        RepairWindow("75", WellMode.PRODUCER, date(2009, 5, 1), date(2009, 8, 1)),
        RepairWindow("6", WellMode.INJECTOR, date(2009, 12, 1), date(2010, 4, 1)),
        RepairWindow("3", WellMode.PRODUCER, date(2020, 4, 1), date(2020, 8, 1)),
        RepairWindow("26", WellMode.INJECTOR, date(2020, 11, 1), date(2021, 3, 1)),
        RepairWindow("30", WellMode.PRODUCER, date(2021, 5, 1), date(2021, 9, 1)),
        RepairWindow("24", WellMode.INJECTOR, date(2021, 12, 1), date(2022, 4, 1)),
        RepairWindow("47", WellMode.PRODUCER, date(2022, 6, 1), date(2022, 10, 1)),
        RepairWindow("13", WellMode.INJECTOR, date(2023, 2, 1), date(2023, 6, 1)),
        RepairWindow("54", WellMode.PRODUCER, date(2023, 9, 1), date(2024, 1, 1)),
        RepairWindow("42", WellMode.INJECTOR, date(2024, 4, 1), date(2024, 8, 1)),
        RepairWindow("55", WellMode.PRODUCER, date(2024, 11, 1), date(2025, 3, 1)),
        RepairWindow("7", WellMode.INJECTOR, date(2025, 5, 1), date(2025, 9, 1)),
    ),
)


def get_final_constraint_profile(profile_id: str | None) -> FinalConstraintProfile | None:
    if profile_id is None:
        return None
    if profile_id != FINAL_TRACK2_PROFILE_ID:
        raise ValueError(f"unsupported final constraint profile: {profile_id}")
    return FINAL_TRACK2_CONSTRAINT_PROFILE


def audit_final_schedule(
    schedule: ControlSchedule,
    profile: FinalConstraintProfile = FINAL_TRACK2_CONSTRAINT_PROFILE,
) -> dict[str, Any]:
    """Audit, but never mutate, an emitted or parsed schedule."""

    dates = tuple(step.date for step in schedule.steps)
    expected_dates = profile.management_dates
    historical_rows = sum(
        1 for step in schedule.steps if step.date < profile.management_start for _ in step.controls
    )
    out_of_period_rows = sum(
        1
        for step in schedule.steps
        if not (profile.management_start <= step.date < profile.management_end_exclusive)
        for _ in step.controls
    )
    repair_violations: list[dict[str, str]] = []
    by_date = {step.date: {control.well_id: control for control in step.controls} for step in schedule.steps}
    for repair in profile.repairs:
        for repair_date in expected_dates:
            if not repair.contains(repair_date):
                continue
            control = by_date.get(repair_date, {}).get(repair.well_id)
            if control is None or control.mode is not WellMode.SHUT or control.target_rate != 0.0:
                repair_violations.append(
                    {
                        "well_id": repair.well_id,
                        "date": repair_date.isoformat(),
                        "expected": "SHUT@0",
                        "observed": "MISSING" if control is None else f"{control.mode.value}@{control.target_rate}",
                    }
                )
    period_pass = dates == expected_dates and out_of_period_rows == 0
    return {
        "constraint_profile_id": profile.profile_id,
        "constraint_profile_sha256": profile.sha256,
        "min_date": min(dates).isoformat() if dates else None,
        "max_date": max(dates).isoformat() if dates else None,
        "end_boundary_exclusive": profile.management_end_exclusive.isoformat(),
        "months": len(dates),
        "expected_months": profile.management_months,
        "historical_control_rows": historical_rows,
        "out_of_period_control_rows": out_of_period_rows,
        "AIOS_period_only": period_pass,
        "mandatory_repairs_count": len(profile.repairs),
        "repair_violation_count": len(repair_violations),
        "repair_calendar_pass": not repair_violations,
        "repair_violations": repair_violations,
    }


def audit_chdd_records(
    records: Iterable[Mapping[str, Any]],
    profile: FinalConstraintProfile = FINAL_TRACK2_CONSTRAINT_PROFILE,
) -> dict[str, Any]:
    normalized = tuple(dict(item) for item in records)
    dates = tuple(date.fromisoformat(str(item["DATA"])[:10]) for item in normalized)
    history_count = sum(value < profile.management_start for value in dates)
    outside_count = sum(
        not (profile.management_start <= value < profile.management_end_exclusive) for value in dates
    )
    management_dates = tuple(sorted(set(dates)))
    period_pass = management_dates == profile.management_dates and outside_count == 0
    return {
        "record_count": len(normalized),
        "min_date": min(dates).isoformat() if dates else None,
        "max_date": max(dates).isoformat() if dates else None,
        "history_count_before_2007": history_count,
        "management_count": sum(
            profile.management_start <= value < profile.management_end_exclusive for value in dates
        ),
        "management_month_count": len(management_dates),
        "excluded_history_count": 0,
        "period_start": profile.management_start.isoformat(),
        "period_end_exclusive": profile.management_end_exclusive.isoformat(),
        "AIOS_period_only": period_pass,
    }


__all__ = [
    "FINAL_TRACK2_CONSTRAINT_PROFILE",
    "FINAL_TRACK2_PROFILE_ID",
    "FinalConstraintProfile",
    "RepairWindow",
    "audit_chdd_records",
    "audit_final_schedule",
    "get_final_constraint_profile",
]
