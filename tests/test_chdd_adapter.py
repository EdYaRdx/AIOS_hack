from datetime import date
from pathlib import Path

import pytest

from aios_track2.domain import Provenance, Trajectory, TrajectoryPoint, WellMode
from aios_track2.economics import OfficialChddAdapter


REPO_ROOT = Path(__file__).resolve().parents[1]
CHDD_INPUT_DIR = (
    REPO_ROOT
    / "external"
    / "organizer"
    / "chdd"
    / "original"
    / "extracted"
    / "CHDD_PYTHON"
    / "input"
)


def _has_packaged_chdd_workbooks() -> bool:
    sizes = {path.stat().st_size for path in CHDD_INPUT_DIR.glob("*.xlsx")}
    return {8559, 8673}.issubset(sizes)


def _trajectory() -> Trajectory:
    return Trajectory(
        (
            TrajectoryPoint(
                date(2025, 1, 1),
                "1",
                WellMode.PRODUCER,
                wlpr=100,
                womr=10,
                monthly_liquid=1000,
                monthly_oil=400,
            ),
            TrajectoryPoint(
                date(2025, 2, 1),
                "1",
                WellMode.PRODUCER,
                wlpr=90,
                womr=9,
                monthly_liquid=900,
                monthly_oil=350,
            ),
        ),
        provider="test",
        provenance=Provenance.SYNTHETIC_MOCK,
    )


def test_adapter_uses_official_version_and_explicit_monthly_values() -> None:
    adapter = OfficialChddAdapter()
    records = adapter.records_from_trajectory(_trajectory())
    assert records[1]["WLPT"] == 1900
    assert records[1]["WOMT"] == 750
    result = adapter.evaluate(records, start_date="2025-01-01")
    assert result.official_version == "7.0.2-negative-row-filter"
    assert result.provenance == "official-organizer-python"
    assert result.total_chdd_m == result.summary["totalChddM"]
    assert result.total_chdd_m > 0


@pytest.mark.skipif(
    not _has_packaged_chdd_workbooks(),
    reason="optional organizer CHDD example workbooks are not bootstrapped in this checkout",
)
def test_official_loader_and_norms_work_on_packaged_example() -> None:
    adapter = OfficialChddAdapter()
    input_dir = CHDD_INPUT_DIR
    workbooks = list(input_dir.glob("*.xlsx"))
    example = next(path for path in workbooks if path.stat().st_size == 8559)
    norms = next(path for path in workbooks if path.stat().st_size == 8673)
    headers, records = adapter.load_source_records(example)
    assumptions, pumps = adapter.load_norms(norms)
    assert headers == list(adapter.required_columns)
    assert len(records) == 50
    result = adapter.evaluate(records, assumptions=assumptions, pumps=pumps)
    assert result.total_chdd_m > 0
