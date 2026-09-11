from __future__ import annotations

import json
import shutil
from uuid import uuid4
from pathlib import Path

import pytest

from aios_track2.runtime.campaign import OpmReplayRecord
from experiments.phase2_opm_recovery import strict_opm_runner as runner


def _fake_success(schedule: Path, record_path: Path, **kwargs) -> OpmReplayRecord:
    working_root = Path(kwargs["working_root"])
    working_root.mkdir(parents=True, exist_ok=True)
    (working_root / "flow.stdout.log").write_text("Flow completed\n", encoding="utf-8")
    (working_root / "flow.stderr.log").write_text("", encoding="utf-8")
    result = OpmReplayRecord(
        candidate_id=kwargs.get("candidate_id") or schedule.stem,
        schedule_hash="replay-schedule-sha256",
        simulator_name=kwargs["simulator_name"],
        simulator_version=kwargs["simulator_version"],
        input_identity={
            "product_schedule_sha256": runner._sha256(schedule),
            "compatibility_manifest_sha256": "compatibility-sha256",
            "flow_runtime_s": 1.25,
        },
        runtime_s=2.5,
        success=True,
        trajectory_output_identity={"native_summary.csv": "trajectory-sha256"},
        official_chdd_m=11919.928708790138,
        baseline_chdd_m=11773.948156824054,
        delta_chdd_m=145.98055196608402,
        uplift_percent=1.2398606654427577,
        constraint_result={"status": "unknown", "official_chdd_diagnostics": {"rows": 224}},
        fidelity="provisional_strict_opm",
        evidence_source="local_strict_opm",
        confirmed_improvement=True,
    )
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_text(json.dumps(result.to_dict()), encoding="utf-8")
    return result


def _fake_blocked(schedule: Path, record_path: Path, **kwargs) -> OpmReplayRecord:
    result = OpmReplayRecord(
        candidate_id=schedule.stem,
        schedule_hash=runner._sha256(schedule),
        simulator_name=kwargs["simulator_name"],
        simulator_version=kwargs["simulator_version"],
        input_identity={"product_schedule_sha256": runner._sha256(schedule)},
        runtime_s=0.01,
        success=False,
        trajectory_output_identity=None,
        official_chdd_m=None,
        baseline_chdd_m=None,
        delta_chdd_m=None,
        uplift_percent=None,
        constraint_result={"status": "unknown"},
        fidelity="unverified",
        evidence_source="project_strict_opm_boundary",
        confirmed_improvement=False,
        failure_code="OPM_IMAGE_NOT_PRESENT",
    )
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_text(json.dumps(result.to_dict()), encoding="utf-8")
    return result


@pytest.fixture
def phase2_tmp():
    path = runner.REPO_ROOT / "outputs" / "phase2_opm_recovery" / f"test-{uuid4().hex}"
    path.mkdir(parents=True, exist_ok=False)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def test_recorded_known_incumbent_gate_is_exact():
    gate_path = Path(__file__).parents[1] / "experiments" / "phase2_opm_recovery" / "baseline_gate.json"
    payload = json.loads(gate_path.read_text(encoding="utf-8"))
    replay = payload["known_incumbent_replay"]
    assert payload["baseline_gate"]["overall"] == "PASS"
    assert payload["candidate_id"] == "R1-W6-RATE195"
    assert replay["official_chdd_m"] == replay["expected_chdd_m"] == 11919.928708790138
    assert replay["absolute_diff_m"] == 0.0
    assert payload["rate190_run_in_phase2"] is False


def test_known_incumbent_contract_contains_physical_output(monkeypatch, phase2_tmp):
    schedule = phase2_tmp / "R1-W6-RATE195.inc"
    schedule.write_text("DATES\n 1 JAN 2007 /\n", encoding="utf-8")
    output = phase2_tmp / "known.json"
    working_root = phase2_tmp / "known.opm_case"
    monkeypatch.setattr(runner, "run_upstream_strict_opm_replay", _fake_success)

    assert runner.main(
        [
            "--schedule",
            str(schedule),
            "--output",
            str(output),
            "--working-root",
            str(working_root),
            "--candidate-id",
            "R1-W6-RATE195",
        ]
    ) == 0

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["status"] == "SUCCEEDED"
    assert payload["candidate_id"] == "R1-W6-RATE195"
    assert payload["official_chdd"]["status"] == "PASS"
    assert payload["physical_output"]["official_chdd_m"] == 11919.928708790138
    assert payload["hashes"]["input_schedule_sha256"] == runner._sha256(schedule)


def test_missing_opm_is_explicit_and_never_produces_physical_value(monkeypatch, phase2_tmp):
    schedule = phase2_tmp / "candidate.inc"
    schedule.write_text("candidate\n", encoding="utf-8")
    output = phase2_tmp / "missing-opm.json"
    monkeypatch.setattr(runner, "run_upstream_strict_opm_replay", _fake_blocked)

    assert runner.main(["--schedule", str(schedule), "--output", str(output)]) == 2

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["status"] == "BLOCKED"
    assert payload["failure_code"] == "OPM_IMAGE_NOT_PRESENT"
    assert payload["physical_output"]["official_chdd_m"] is None


def test_invalid_schedule_fails_closed(monkeypatch, phase2_tmp):
    output = phase2_tmp / "invalid.json"
    called = False

    def should_not_run(*args, **kwargs):
        nonlocal called
        called = True

    monkeypatch.setattr(runner, "run_upstream_strict_opm_replay", should_not_run)
    assert runner.main(["--schedule", str(phase2_tmp / "missing.inc"), "--output", str(output)]) == 2
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["failure_code"] == "SCHEDULE_NOT_FOUND"
    assert called is False


def test_resume_and_cleanup_are_scoped_to_one_case(monkeypatch, phase2_tmp):
    schedule = phase2_tmp / "candidate.inc"
    schedule.write_text("candidate\n", encoding="utf-8")
    output = phase2_tmp / "resume.json"
    working_root = phase2_tmp / "resume.opm_case"
    calls = []

    def fake_once(*args, **kwargs):
        calls.append(True)
        return _fake_success(*args, **kwargs)

    monkeypatch.setattr(runner, "run_upstream_strict_opm_replay", fake_once)
    assert runner.main(["--schedule", str(schedule), "--output", str(output), "--working-root", str(working_root)]) == 0
    assert runner.main(["--schedule", str(schedule), "--output", str(output), "--working-root", str(working_root), "--resume"]) == 0
    assert len(calls) == 1
    assert working_root.is_dir()
    assert runner.main(
        [
            "--schedule",
            str(schedule),
            "--output",
            str(output),
            "--working-root",
            str(working_root),
            "--resume",
            "--cleanup",
        ]
    ) == 0
    assert not working_root.exists()


def test_resume_rejects_schedule_hash_mismatch(monkeypatch, phase2_tmp):
    schedule = phase2_tmp / "candidate.inc"
    schedule.write_text("candidate\n", encoding="utf-8")
    output = phase2_tmp / "hash.json"
    working_root = phase2_tmp / "hash.opm_case"
    monkeypatch.setattr(runner, "run_upstream_strict_opm_replay", _fake_success)
    assert runner.main(["--schedule", str(schedule), "--output", str(output), "--working-root", str(working_root)]) == 0

    schedule.write_text("tampered candidate\n", encoding="utf-8")
    assert runner.main(["--schedule", str(schedule), "--output", str(output), "--working-root", str(working_root), "--resume"]) == 2
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["failure_code"] == "RESUME_SCHEDULE_HASH_MISMATCH"
