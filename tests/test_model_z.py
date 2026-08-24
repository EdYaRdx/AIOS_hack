from datetime import date
from pathlib import Path

from aios_track2.data import ModelZScheduleParser, ModelZScheduleWriter
from aios_track2.domain import ControlSchedule, Provenance, ScheduleStep, WellControl, WellMode


REPO_ROOT = Path(__file__).resolve().parents[1]
MODEL_Z_SCHEDULE = (
    REPO_ROOT
    / "external"
    / "organizer"
    / "model_z"
    / "original"
    / "extracted"
    / "Model_Z"
    / "Model_Z_sch.inc"
)


def test_parse_actual_model_z_schedule_without_mutation() -> None:
    parsed = ModelZScheduleParser().parse(MODEL_Z_SCHEDULE)
    assert len(parsed.locations) == 103
    assert len(parsed.schedule.steps) >= 300
    assert parsed.schedule.steps[0].date == date(1994, 11, 1)
    assert parsed.schedule.provenance is Provenance.ORGANIZER
    assert {location.well_id for location in parsed.locations} >= {"1", "111"}


def test_writer_round_trip_supported_controls() -> None:
    schedule = ControlSchedule(
        (
            ScheduleStep(
                date(2025, 1, 1),
                (
                    WellControl("1", WellMode.PRODUCER, 25),
                    WellControl("2", WellMode.INJECTOR, 30),
                    WellControl("3", WellMode.SHUT),
                ),
            ),
        ),
        name="roundtrip",
        provenance=Provenance.SYNTHETIC_MOCK,
    )
    rendered = ModelZScheduleWriter().render(schedule)
    parsed = ModelZScheduleParser().parse_text(rendered)
    controls = {control.well_id: control for control in parsed.schedule.steps[0].controls}
    assert controls["1"].mode is WellMode.PRODUCER
    assert controls["1"].target_rate == 25
    assert controls["2"].mode is WellMode.INJECTOR
    assert controls["2"].target_rate == 30
    assert controls["3"].mode is WellMode.SHUT
