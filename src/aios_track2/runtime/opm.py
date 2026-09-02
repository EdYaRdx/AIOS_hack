from __future__ import annotations

import hashlib
import json
from pathlib import Path
import os
import shlex
import subprocess
import tempfile
from time import perf_counter
from typing import Any, Sequence

from .campaign import OpmReplayRecord


class StrictOpmReplayUnavailable(RuntimeError):
    """Raised only when a strict OPM runner is not configured or usable."""


def run_strict_opm_replay(
    schedule_path: str | Path,
    record_path: str | Path,
    *,
    runner_command: str | Sequence[str] | None = None,
    simulator_name: str = "strict-opm-flow",
    simulator_version: str = "2026.04",
) -> OpmReplayRecord:
    """Run an explicitly configured external OPM adapter, fail-closed.

    The command must write a JSON ``OpmReplayRecord`` to ``{result}``. This
    project owns the boundary and record format, not simulator physics or the
    external runner. No CHDD value is inferred when the runner is unavailable.
    """

    schedule = Path(schedule_path)
    record = Path(record_path)
    if not schedule.is_file():
        result = _blocked_record(schedule, simulator_name, simulator_version, "SCHEDULE_NOT_FOUND")
        _write_record(record, result)
        return result

    schedule_hash = _sha256(schedule)
    command_value = runner_command
    if command_value is None:
        command_value = os.environ.get("AIOS_STRICT_OPM_COMMAND")
    if not command_value:
        result = _blocked_record(schedule, simulator_name, simulator_version, "STRICT_OPM_RUNNER_NOT_CONFIGURED")
        _write_record(record, result)
        return result

    argv = _command_argv(command_value)
    if "{schedule}" not in argv and "{schedule}" not in " ".join(argv):
        result = _blocked_record(schedule, simulator_name, simulator_version, "RUNNER_COMMAND_MISSING_SCHEDULE_PLACEHOLDER")
        _write_record(record, result)
        return result
    runner_result = record.with_suffix(record.suffix + ".runner.json")
    rendered = [item.replace("{schedule}", str(schedule.resolve())).replace("{result}", str(runner_result.resolve())) for item in argv]
    if "{result}" not in " ".join(argv):
        result = _blocked_record(schedule, simulator_name, simulator_version, "RUNNER_COMMAND_MISSING_RESULT_PLACEHOLDER")
        _write_record(record, result)
        return result
    started = perf_counter()
    try:
        completed = subprocess.run(
            rendered,
            capture_output=True,
            text=True,
            check=False,
            timeout=60 * 60,
            cwd=schedule.parent,
        )
    except (OSError, subprocess.SubprocessError):
        result = _blocked_record(schedule, simulator_name, simulator_version, "STRICT_OPM_RUNNER_EXECUTION_FAILED")
        _write_record(record, result)
        return result
    runtime_s = perf_counter() - started
    if completed.returncode != 0 or not runner_result.is_file():
        result = _blocked_record(
            schedule,
            simulator_name,
            simulator_version,
            "STRICT_OPM_RUNNER_FAILED" if completed.returncode else "STRICT_OPM_RESULT_NOT_FOUND",
            runtime_s=runtime_s,
        )
        _write_record(record, result)
        return result
    try:
        payload = json.loads(runner_result.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("runner result must be a JSON object")
        payload.setdefault("schema_version", "aios.track2.opm-replay-record.v1")
        payload.setdefault("schedule_hash", schedule_hash)
        payload.setdefault("input_identity", {"schedule_sha256": schedule_hash})
        payload.setdefault("simulator_name", simulator_name)
        payload.setdefault("simulator_version", simulator_version)
        payload.setdefault("runtime_s", runtime_s)
        payload.setdefault("success", True)
        payload.setdefault("candidate_id", schedule.stem)
        result = OpmReplayRecord.from_dict(payload)
        if result.schedule_hash.lower() != schedule_hash.lower():
            raise ValueError("runner result schedule hash does not match input")
    except (OSError, json.JSONDecodeError, TypeError, ValueError, KeyError) as exc:
        result = _blocked_record(schedule, simulator_name, simulator_version, "INVALID_STRICT_OPM_RESULT", runtime_s=runtime_s)
        _write_record(record, result)
        return result
    _write_record(record, result)
    return result


def _command_argv(command: str | Sequence[str]) -> list[str]:
    if isinstance(command, str):
        return shlex.split(command)
    return [str(item) for item in command]


def _blocked_record(
    schedule: Path,
    simulator_name: str,
    simulator_version: str,
    code: str,
    *,
    runtime_s: float | None = None,
) -> OpmReplayRecord:
    return OpmReplayRecord(
        candidate_id=schedule.stem,
        schedule_hash=_sha256(schedule) if schedule.is_file() else "unavailable",
        simulator_name=simulator_name,
        simulator_version=simulator_version,
        input_identity={"schedule_path": str(schedule), "schedule_sha256": _sha256(schedule) if schedule.is_file() else None},
        runtime_s=runtime_s,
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
        failure_code=code,
    )


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError:
        return "unavailable"
    return digest.hexdigest()


def _write_record(path: Path, record: OpmReplayRecord) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    os.close(fd)
    temporary = Path(temporary_name)
    try:
        temporary.write_text(json.dumps(record.to_dict(), ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()
