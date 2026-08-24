from datetime import date

from aios_track2.constraints import ConstraintConfig, ConstraintEngine
from aios_track2.domain import Candidate, ControlSchedule, FieldState, Provenance, ScheduleStep, WellControl, WellMode
from aios_track2.economics import OfficialChddAdapter
from aios_track2.optimization import CandidateEvaluator
from aios_track2.simulator import SyntheticDeclineProvider, UnavailableModelZTruthEngine
from aios_track2.simulator.active_learning import ActiveLearningLabeler, LabelStatus


def _candidate() -> Candidate:
    return Candidate(
        "c1",
        ControlSchedule(
            (ScheduleStep(date(2025, 1, 1), (WellControl("1", WellMode.PRODUCER, 20),)),),
            provenance=Provenance.SYNTHETIC_MOCK,
        ),
    )


def test_real_labeling_is_explicitly_blocked() -> None:
    outcomes = ActiveLearningLabeler(UnavailableModelZTruthEngine()).label(
        FieldState(date(2025, 1, 1), ()), [_candidate()]
    )
    assert outcomes[0].status is LabelStatus.BLOCKED
    assert outcomes[0].trajectory is None


def test_mock_labeling_requires_explicit_mock_mode() -> None:
    provider = SyntheticDeclineProvider()
    state = FieldState(date(2025, 1, 1), ())
    assert ActiveLearningLabeler(provider).label(state, [_candidate()])[0].status is LabelStatus.BLOCKED
    outcome = ActiveLearningLabeler(provider, mock_mode=True).label(state, [_candidate()])[0]
    assert outcome.status is LabelStatus.MOCK
    assert outcome.trajectory is not None
