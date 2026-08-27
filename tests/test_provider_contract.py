from datetime import date

from aios_track2.domain import (
    ControlSchedule,
    FieldState,
    Provenance,
    ScheduleStep,
    Trajectory,
    TrajectoryPoint,
    WellControl,
    WellMode,
)
from aios_track2.simulator import KnownStubTrajectoryProvider, KnownTrajectoryCase, SyntheticDeclineProvider

from provider_contract import assert_provider_conforms


def _state() -> FieldState:
    return FieldState(date(2025, 1, 1), ())


def _schedule(rate: float = 50) -> ControlSchedule:
    return ControlSchedule(
        (ScheduleStep(date(2025, 1, 1), (WellControl("P1", WellMode.PRODUCER, rate),)),),
        provenance=Provenance.SYNTHETIC_MOCK,
    )


def _stub_provider() -> KnownStubTrajectoryProvider:
    trajectory = Trajectory(
        (
            TrajectoryPoint(
                date(2025, 1, 1),
                "P1",
                WellMode.PRODUCER,
                wlpr=50,
                womr=20,
                monthly_liquid=1550,
                monthly_oil=620,
            ),
        ),
        provider="fixture",
        provenance=Provenance.SYNTHETIC_MOCK,
    )
    return KnownStubTrajectoryProvider(
        (KnownTrajectoryCase((WellControl("P1", WellMode.PRODUCER, 50),), trajectory),)
    )


def test_known_stub_provider_conforms_to_contract() -> None:
    assert_provider_conforms(
        _stub_provider(),
        _state(),
        _schedule(),
        expected_provenance=Provenance.SYNTHETIC_MOCK,
    )


def test_synthetic_provider_conforms_to_contract() -> None:
    assert_provider_conforms(
        SyntheticDeclineProvider(),
        _state(),
        _schedule(),
        expected_provenance=Provenance.SYNTHETIC_MOCK,
    )
