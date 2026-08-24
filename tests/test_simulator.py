from datetime import date

import pytest

from aios_track2.domain import (
    ControlSchedule,
    FieldState,
    Provenance,
    ScheduleStep,
    WellControl,
    WellMode,
)
from aios_track2.simulator import (
    HighFidelityUnavailableError,
    SyntheticDeclineProvider,
    UnavailableModelZTruthEngine,
)


def _state() -> FieldState:
    return FieldState(date(2025, 1, 1), ())


def _schedule() -> ControlSchedule:
    return ControlSchedule(
        (
            ScheduleStep(
                date(2025, 1, 1),
                (WellControl("P1", WellMode.PRODUCER, 100), WellControl("I1", WellMode.INJECTOR, 50)),
            ),
        ),
        provenance=Provenance.SYNTHETIC_MOCK,
    )


def test_model_z_truth_engine_fails_closed() -> None:
    engine = UnavailableModelZTruthEngine()
    assert not engine.status().available
    assert engine.status().blocker_id == "BLK-001"
    with pytest.raises(HighFidelityUnavailableError):
        engine.predict(_state(), _schedule())


def test_synthetic_provider_is_explicit_and_deterministic() -> None:
    provider = SyntheticDeclineProvider()
    first = provider.predict(_state(), _schedule())
    second = provider.predict(_state(), _schedule())
    assert first == second
    assert first.provenance is Provenance.SYNTHETIC_MOCK
    assert first.provider == "synthetic-decline-mock"
    producer = next(point for point in first.points if point.well_id == "P1")
    assert producer.monthly_liquid == 3100
    assert producer.monthly_oil == 1085
