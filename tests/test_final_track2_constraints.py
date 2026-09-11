from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from aios_track2.api.server import create_app
from aios_track2.constraints import (
    FINAL_TRACK2_CONSTRAINT_PROFILE,
    ConstraintEngine,
    TrajectoryConstraintEngine,
    audit_chdd_records,
    audit_final_schedule,
    constraint_config_from_payload,
)
from aios_track2.data import ModelZScheduleParser, ModelZScheduleWriter
from aios_track2.domain import ControlSchedule, Provenance, ScheduleStep, Trajectory, TrajectoryPoint, WellControl, WellMode
from aios_track2.runtime import load_final_submission_manifest, load_reference_candidate


ROOT = Path(__file__).resolve().parents[1]
PROFILE = FINAL_TRACK2_CONSTRAINT_PROFILE
CONFIG = constraint_config_from_payload({"constraint_profile_id": PROFILE.profile_id})


def _schedule() -> ControlSchedule:
    controls = {
        repair.well_id: WellControl(repair.well_id, repair.well_mode, 10.0)
        for repair in PROFILE.repairs
    }
    steps = []
    for value in PROFILE.management_dates:
        steps.append(ScheduleStep(value, tuple(sorted(controls.values(), key=lambda item: item.well_id))))
    return ControlSchedule(tuple(steps))


def _trajectory(*, liquid: float = 600.0, injection: float = 600.0, producer_bhp: float = 50.0, injector_bhp: float = 300.0, reservoir_pressure: float | None = 108.0) -> Trajectory:
    points = (
        TrajectoryPoint(date(2007, 1, 1), "1", WellMode.PRODUCER, wlpr=liquid, bhp=producer_bhp, monthly_liquid=liquid * 31),
        TrajectoryPoint(date(2007, 1, 1), "2", WellMode.INJECTOR, wwir=injection, bhp=injector_bhp, monthly_injection=injection * 31),
    )
    metadata = {"available_fields": ["wlpr", "wwir", "bhp", "monthly_liquid", "monthly_injection"]}
    if reservoir_pressure is not None:
        metadata["average_reservoir_pressure_atm"] = {"2007-01-01": reservoir_pressure}
    return Trajectory(points, "test", Provenance.PREDICTED, metadata)


def test_final_profile_and_all_repairs_are_unbypassable() -> None:
    assert PROFILE.management_months == 224
    assert len(PROFILE.repairs) == 16
    report = ConstraintEngine(CONFIG).evaluate_and_repair(_schedule())
    audit = audit_final_schedule(report.schedule)
    assert report.feasible
    assert audit["AIOS_period_only"] is True
    assert audit["repair_calendar_pass"] is True
    assert audit["mandatory_repairs_count"] == 16
    for repair in PROFILE.repairs:
        inside = next(step for step in report.schedule.steps if step.date == repair.start)
        assert next(item for item in inside.controls if item.well_id == repair.well_id).mode is WellMode.SHUT
        end = next((step for step in report.schedule.steps if step.date == repair.end), None)
        if end is not None:
            assert next(item for item in end.controls if item.well_id == repair.well_id).mode is not WellMode.SHUT
    well6 = next(step for step in report.schedule.steps if step.date == date(2009, 12, 1))
    assert next(item for item in well6.controls if item.well_id == "6").mode is WellMode.SHUT


def test_schedule_period_and_roundtrip() -> None:
    report = ConstraintEngine(CONFIG).evaluate_and_repair(_schedule())
    rendered = ModelZScheduleWriter().render(report.schedule)
    parsed = ModelZScheduleParser().parse_text(rendered).schedule
    audit = audit_final_schedule(parsed)
    assert audit["min_date"] == "2007-01-01"
    assert audit["max_date"] == "2025-08-01"
    assert audit["months"] == 224
    assert audit["historical_control_rows"] == 0
    assert audit["AIOS_period_only"] and audit["repair_calendar_pass"]


def test_field_caps_accept_600_and_reject_greater_than_600() -> None:
    engine = TrajectoryConstraintEngine(CONFIG)
    accepted = engine.evaluate(_trajectory())
    rejected = engine.evaluate(_trajectory(liquid=600.01, injection=600.01))
    assert accepted.feasible
    assert accepted.diagnostics["total_liquid"]["max"] == 600.0
    assert accepted.diagnostics["total_injection"]["max"] == 600.0
    assert not rejected.feasible
    assert rejected.diagnostics["total_liquid"]["violation_count"] == 1
    assert rejected.diagnostics["total_injection"]["violation_count"] == 1


@pytest.mark.parametrize(
    ("kwargs", "constraint"),
    [
        ({"reservoir_pressure": 107.99}, "reservoir_pressure"),
        ({"producer_bhp": 49.99}, "producer_bhp"),
        ({"injector_bhp": 300.01}, "injector_bhp"),
    ],
)
def test_pressure_and_role_specific_bhp_boundaries(kwargs: dict[str, float], constraint: str) -> None:
    report = TrajectoryConstraintEngine(CONFIG).evaluate(_trajectory(**kwargs))
    assert not report.feasible
    assert report.constraint_status[constraint].value == "violated"


def test_missing_reservoir_pressure_is_visible_and_not_final_verified() -> None:
    report = TrajectoryConstraintEngine(CONFIG).evaluate(_trajectory(reservoir_pressure=None))
    assert report.feasible
    assert report.constraint_status["reservoir_pressure"].value == "unknown"
    assert report.unknown_constraints == ("reservoir_pressure",)
    assert report.diagnostics["reservoir_pressure"]["status"] == "UNVALIDATED_AT_SURROGATE_FIDELITY"


def test_compensation_rolling_initial_window_semantics() -> None:
    points = []
    for value, ratio in zip(PROFILE.management_dates[:3], (0.9, 1.2, 0.9), strict=True):
        points.extend((
            TrajectoryPoint(value, "1", WellMode.PRODUCER, wlpr=100, bhp=50, monthly_liquid=100),
            TrajectoryPoint(value, "2", WellMode.INJECTOR, wwir=100 * ratio, bhp=300, monthly_injection=100 * ratio),
        ))
    trajectory = Trajectory(tuple(points), "test", Provenance.PREDICTED, {"available_fields": ["bhp"], "average_reservoir_pressure_atm": {value.isoformat(): 108 for value in PROFILE.management_dates[:3]}})
    metrics = TrajectoryConstraintEngine(CONFIG).evaluate(trajectory).diagnostics["compensation"]
    assert metrics["window_months"] == 3
    assert metrics["months_evaluated"] == 3
    assert metrics["inside_count"] == 3
    assert metrics["initial_window_semantics"].startswith("trailing_expanding")


def test_chdd_period_audit_excludes_history() -> None:
    records = [{"DATA": value.isoformat()} for value in PROFILE.management_dates]
    audit = audit_chdd_records(records)
    assert audit["period_start"] == "2007-01-01"
    assert audit["period_end_exclusive"] == "2025-09-01"
    assert audit["history_count_before_2007"] == 0
    assert audit["management_month_count"] == 224
    assert audit["AIOS_period_only"] is True


def test_historical_reference_is_not_auto_approved_and_final_download_is_closed() -> None:
    reference = load_reference_candidate(ROOT).to_dict()
    manifest = load_final_submission_manifest(ROOT)
    assert reference["candidate_state"] == "PRE_FINAL_CONSTRAINTS_PHYSICAL_REFERENCE"
    assert reference["challenger_budget_consumed"] is False
    assert reference["submission_eligible"] is False
    assert manifest["binding"]["schedule_sha256"] == manifest["schedule_sha256"]
    assert manifest["binding"]["CHDD_m_rub"] == manifest["CHDD_m_rub"]
    assert manifest["submission_ready"] is False
    client = TestClient(create_app(repo_root=ROOT))
    assert client.get("/api/physical-incumbent/schedule").status_code == 200
    assert client.get("/api/final-submission").status_code == 200
    assert client.get("/api/final-submission/schedule").status_code == 409
