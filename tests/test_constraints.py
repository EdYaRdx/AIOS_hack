from datetime import date

from aios_track2.constraints import ConstraintConfig, ConstraintEngine, ConstraintKind
from aios_track2.domain import ControlSchedule, ScheduleStep, WellControl, WellMode


def test_rate_repairs_are_visible_and_unknown_limits_are_not_satisfied() -> None:
    schedule = ControlSchedule(
        (
            ScheduleStep(
                date(2025, 1, 1),
                (WellControl("1", WellMode.PRODUCER, 600), WellControl("2", WellMode.INJECTOR, 20)),
            ),
        )
    )
    report = ConstraintEngine().evaluate_and_repair(schedule)
    assert report.feasible
    assert not report.validation_ready
    assert report.schedule.steps[0].controls[0].target_rate == 500
    assert len(report.repairs) == 1
    assert any(item.kind is ConstraintKind.UNKNOWN_UNCONFIGURED for item in report.violations)


def test_disabled_conversion_is_hard_reject() -> None:
    schedule = ControlSchedule(
        (
            ScheduleStep(date(2025, 1, 1), (WellControl("1", WellMode.PRODUCER, 10),)),
            ScheduleStep(date(2025, 2, 1), (WellControl("1", WellMode.INJECTOR, 10),)),
        )
    )
    report = ConstraintEngine(
        ConstraintConfig(max_injection_rate=100, allow_producer_to_injector_conversion=False)
    ).evaluate_and_repair(schedule)
    assert not report.feasible
    assert report.hard_violations[0].constraint == "producer_to_injector_conversion"
