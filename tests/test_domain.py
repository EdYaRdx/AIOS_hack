from datetime import date

import pytest

from aios_track2.domain import ControlSchedule, Provenance, ScheduleStep, WellControl, WellMode


def test_schedule_rejects_duplicate_dates() -> None:
    step = ScheduleStep(date(2025, 1, 1), (WellControl("1", WellMode.PRODUCER, 20),))
    with pytest.raises(ValueError, match="unique"):
        ControlSchedule((step, step))


def test_shut_control_cannot_have_rate() -> None:
    with pytest.raises(ValueError, match="target_rate=0"):
        WellControl("1", WellMode.SHUT, 1)


def test_schedule_reports_stable_well_ids() -> None:
    schedule = ControlSchedule(
        (
            ScheduleStep(
                date(2025, 1, 1),
                (WellControl("10", WellMode.INJECTOR, 5), WellControl("2", WellMode.PRODUCER, 10)),
            ),
        ),
        provenance=Provenance.SYNTHETIC_MOCK,
    )
    assert schedule.well_ids == ("10", "2")
