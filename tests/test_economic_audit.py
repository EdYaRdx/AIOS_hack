from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from aios_track2.economics import OfficialChddAdapter
from aios_track2.runtime.economic_audit import audit_report, build_submission_claim
from aios_track2.runtime.upstream_opm.prepare_opm_product_replay import prepare_replay


def _row(day: str, *, well: str = "1", wlpr: float = 100, womr: float = 10, wwir: float = 0,
         liquid: float = 1000, oil: float = 400, injection: float = 0) -> dict[str, object]:
    return {
        "DATA": day, "well": well, "WLPT": liquid, "WLPR": wlpr, "WOMT": oil,
        "WOMR": womr, "WWIR": wwir, "WWIT": injection, "THP": 10, "BHP": 20,
        "WEFF": 1, "WLPT_Diff": liquid, "WOMT_Diff": oil, "WWIT_Diff": injection,
    }


def test_official_chdd_exposes_basis_decomposition_and_event_semantics() -> None:
    adapter = OfficialChddAdapter()
    baseline = adapter.evaluate([_row("2025-01-01"), _row("2025-02-01")], start_date="2025-01-01")
    assert baseline.basis["authority"] == "OfficialChddAdapter/Official CHDD"
    assert baseline.basis["discounting"]["start_year_factor"] == 1.0
    assert baseline.decomposition["components"]["chdd_m"] == pytest.approx(baseline.total_chdd_m)
    assert baseline.decomposition["negative_rows_excluded"] == 0

    stop_restart = adapter.evaluate(
        [_row("2025-01-01"), _row("2025-02-01", wlpr=0, womr=0), _row("2025-03-01")],
        start_date="2025-01-01",
    )
    assert stop_restart.summary["startStopCount"] == 2
    assert stop_restart.decomposition["event_counts"]["start"] == 1
    assert stop_restart.decomposition["event_counts"]["stop"] == 1

    rate = adapter.evaluate(
        [_row("2025-01-01", wlpr=30, womr=3), _row("2025-02-01", wlpr=50, womr=5)],
        pumps=[{"nominal": 100, "min": 0, "max": 1000, "costM": 0}],
        start_date="2025-01-01",
    )
    assert rate.decomposition["event_counts"]["rate_up"] == 1

    conversion = adapter.evaluate(
        [_row("2025-01-01"), _row("2025-02-01", wlpr=0, womr=0, wwir=80, injection=800)],
        start_date="2025-01-01",
    )
    assert conversion.summary["conversionCount"] == 1
    assert conversion.decomposition["event_counts"]["conversion_to_injection"] == 1

    pump = adapter.evaluate(
        [_row("2025-01-01", wlpr=100), _row("2025-02-01", wlpr=150)],
        start_date="2025-01-01",
    )
    assert pump.summary["pumpChanges"] == 1
    assert pump.decomposition["event_counts"]["pump_up"] == 1


def test_official_chdd_preserves_negative_row_and_rate_limit_rules() -> None:
    adapter = OfficialChddAdapter()
    result = adapter.evaluate(
        [_row("2025-01-01"), _row("2025-02-01", liquid=-100, oil=-20, injection=-10)],
        start_date="2025-01-01",
    )
    assert result.diagnostics["excludedNegativeRows"] == 1
    assert result.decomposition["negative_rows_excluded"] == 1
    assert result.summary["totalChddM"] > 0
    with pytest.raises(ValueError, match="WLPR"):
        adapter.evaluate([_row("2025-01-01", wlpr=501)], start_date="2025-01-01")


def _schedule(*, duplicate_date: bool = False) -> str:
    segment = """DATES\n 1 JAN 2025 /\nWCONPROD\n  '1' OPEN ORAT 100 /\n/\nWCONINJE\n  '1' WATER OPEN RATE 0 /\n/\nWELOPEN\n  '1' OPEN /\n/\n"""
    return "RUNSPEC\n" + segment + (segment if duplicate_date else "")


def test_product_replay_fails_closed_on_ambiguous_same_date_segments(tmp_path: Path) -> None:
    base = tmp_path / "base.inc"
    product = tmp_path / "product.inc"
    output = tmp_path / "replay.inc"
    base.write_text(_schedule(), encoding="utf-8")
    product.write_text(_schedule(duplicate_date=True), encoding="utf-8")
    with pytest.raises(ValueError, match="ambiguous same-date"):
        prepare_replay(base, product, output)
    assert not output.exists()


def test_product_replay_manifest_declares_unique_date_semantics(tmp_path: Path) -> None:
    base = tmp_path / "base.inc"
    product = tmp_path / "product.inc"
    output = tmp_path / "replay.inc"
    base.write_text(_schedule(), encoding="utf-8")
    product.write_text(_schedule(), encoding="utf-8")
    manifest = prepare_replay(base, product, output)
    assert manifest["semantic_status"] == "validated_unique_date_segments"
    assert manifest["ambiguous_same_date_commands"] is False


def test_submission_claim_fails_closed_without_verified_physical_replay(tmp_path: Path) -> None:
    report = {
        "run_id": "audit-test",
        "optimized_chdd_m": 12.5,
        "economic_authority": "official-organizer-python",
        "scenario_config_hash": "scenario-hash",
        "schedule_hash": "schedule-hash",
        "economics": {"predicted": {"authority": "OfficialChddAdapter/Official CHDD"}, "physical": {"candidate": None}},
        "replay": {"semantic_status": "SUPPORTED_SUBSET_PARSED_NOT_PHYSICALLY_REPLAYED"},
    }
    claim = build_submission_claim(report)
    assert claim["physical_claim_allowed"] is False
    path = tmp_path / "run_report.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    audited = audit_report(path)
    assert audited["valid"] is True
    assert audited["claim"]["submission_claim_status"] == "BLOCKED"
