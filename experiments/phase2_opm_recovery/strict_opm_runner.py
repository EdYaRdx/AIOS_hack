"""Isolated research contract for a real, digest-pinned Strict OPM replay.

This module intentionally lives outside ``src/``.  It delegates simulator
physics and CHDD scoring to the already audited upstream replay pipeline and
only adds a small, explicit contract around inputs, outputs, hashes, logs,
resume, and cleanup.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from aios_track2.runtime.campaign import OpmReplayRecord  # noqa: E402
from aios_track2.runtime.opm import (  # noqa: E402
    OPM_IMAGE,
    OPM_VERSION,
    run_upstream_strict_opm_replay,
)


SCHEMA_VERSION = "aios.track2.strict-opm-runner-contract.v1"
RUNNER_TYPE = "dedicated_research_container"


class RunnerContractError(RuntimeError):
    """An explicit input, resume, or safety failure in the research lane."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _resolve(value: str | Path) -> Path:
    path = Path(value)
    return path.resolve() if path.is_absolute() else (REPO_ROOT / path).resolve()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as exc:
        raise RunnerContractError("INPUT_READ_FAILED", f"cannot read {path}: {exc}") from exc
    return digest.hexdigest()


def _repo_path(path: Path) -> str:
    try:
        return path.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path)


def _json_read(path: Path) -> Mapping[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RunnerContractError("RECORD_INVALID_JSON", f"cannot read JSON record {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise RunnerContractError("RECORD_INVALID_JSON", f"JSON record {path} must be an object")
    return payload


def _load_replay_record(path: Path) -> OpmReplayRecord:
    if not path.is_file():
        raise RunnerContractError("RECORD_NOT_FOUND", f"replay record was not found: {path}")
    try:
        return OpmReplayRecord.from_dict(_json_read(path))
    except (KeyError, TypeError, ValueError) as exc:
        raise RunnerContractError("RECORD_INVALID", f"invalid OPM replay record {path}: {exc}") from exc


def _log_summary(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"path": _repo_path(path), "present": False}
    try:
        return {
            "path": _repo_path(path),
            "present": True,
            "bytes": path.stat().st_size,
        }
    except OSError as exc:
        return {"path": _repo_path(path), "present": False, "error": str(exc)}


def _ensure_fresh(output: Path, record_output: Path, working_root: Path) -> None:
    if output.exists():
        raise RunnerContractError("OUTPUT_EXISTS", f"output already exists; use --resume: {output}")
    if record_output.exists():
        raise RunnerContractError(
            "RECORD_EXISTS",
            f"replay record already exists; use --resume or choose a new output: {record_output}",
        )
    if working_root.exists() and any(working_root.iterdir()):
        raise RunnerContractError(
            "WORKING_ROOT_NOT_FRESH",
            f"working root must be fresh; use a new path: {working_root}",
        )


def _validate_cleanup_target(path: Path) -> None:
    if path == REPO_ROOT or path == Path(path.anchor):
        raise RunnerContractError("CLEANUP_TARGET_UNSAFE", f"refusing to remove broad path: {path}")
    if not path.name.endswith(".opm_case"):
        raise RunnerContractError(
            "CLEANUP_TARGET_UNSAFE",
            f"cleanup target must be an explicitly named .opm_case directory: {path}",
        )


def _cleanup(working_root: Path) -> dict[str, Any]:
    if not working_root.exists():
        return {"requested": True, "status": "not_present", "path": _repo_path(working_root)}
    _validate_cleanup_target(working_root)
    if not working_root.is_dir():
        raise RunnerContractError("CLEANUP_TARGET_INVALID", f"cleanup target is not a directory: {working_root}")
    shutil.rmtree(working_root)
    return {"requested": True, "status": "removed", "path": _repo_path(working_root)}


def _contract(
    record: OpmReplayRecord,
    *,
    input_schedule: Path,
    record_path: Path,
    working_root: Path,
    resumed: bool,
    cleanup: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    identity = dict(record.input_identity)
    trajectory = record.trajectory_output_identity or identity.get("trajectory_output")
    diagnostics: Mapping[str, Any] = {}
    if isinstance(record.constraint_result, Mapping):
        maybe_diagnostics = record.constraint_result.get("official_chdd_diagnostics")
        if isinstance(maybe_diagnostics, Mapping):
            diagnostics = dict(maybe_diagnostics)

    success = bool(record.success and record.official_chdd_m is not None)
    case_root = working_root
    opm_output_root = case_root / "opm_output"
    physical_output = {
        "status": "PASS" if success else "UNAVAILABLE",
        "official_chdd_m": record.official_chdd_m,
        "baseline_chdd_m": record.baseline_chdd_m,
        "delta_chdd_m": record.delta_chdd_m,
        "uplift_percent": record.uplift_percent,
        "fidelity": record.fidelity,
        "evidence_source": record.evidence_source,
    }
    contract = {
        "schema_version": SCHEMA_VERSION,
        "runner_type": RUNNER_TYPE,
        "status": "SUCCEEDED" if success else "BLOCKED",
        "resumed": resumed,
        "candidate_id": record.candidate_id,
        "simulation": {
            "status": "PASS" if success else "BLOCKED",
            "simulator_name": record.simulator_name,
            "simulator_version": record.simulator_version,
            "runtime_s": record.runtime_s,
            "flow_runtime_s": identity.get("flow_runtime_s"),
            "failure_code": record.failure_code,
        },
        "physical_output": physical_output,
        "official_chdd": {
            "status": "PASS" if success else "BLOCKED",
            "value_m": record.official_chdd_m,
            "diagnostics": diagnostics,
        },
        "hashes": {
            "input_schedule_sha256": _sha256(input_schedule),
            "replay_schedule_sha256": record.schedule_hash,
            "compatibility_manifest_sha256": identity.get("compatibility_manifest_sha256"),
            "trajectory_output": trajectory,
        },
        "logs": {
            "case_root": _repo_path(case_root),
            "stdout": _log_summary(opm_output_root / "flow.stdout.log"),
            "stderr": _log_summary(opm_output_root / "flow.stderr.log"),
        },
        "replay_record_path": _repo_path(record_path),
        "failure_code": record.failure_code,
    }
    if cleanup is not None:
        contract["cleanup"] = dict(cleanup)
    return contract


def _error_contract(
    code: str,
    message: str,
    *,
    output: Path,
    input_schedule: Path,
    record_path: Path,
    working_root: Path,
) -> dict[str, Any]:
    input_hash = _sha256(input_schedule) if input_schedule.is_file() else None
    return {
        "schema_version": SCHEMA_VERSION,
        "runner_type": RUNNER_TYPE,
        "status": "BLOCKED",
        "resumed": False,
        "simulation": {"status": "BLOCKED", "failure_code": code},
        "physical_output": {"status": "UNAVAILABLE", "official_chdd_m": None},
        "official_chdd": {"status": "BLOCKED", "value_m": None},
        "hashes": {"input_schedule_sha256": input_hash},
        "logs": {"case_root": _repo_path(working_root)},
        "replay_record_path": _repo_path(record_path),
        "output_path": _repo_path(output),
        "failure_code": code,
        "error": message,
    }


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schedule", required=True, help="candidate product schedule")
    parser.add_argument("--output", required=True, help="runner contract JSON output")
    parser.add_argument("--record-output", default=None, help="raw OpmReplayRecord JSON output")
    parser.add_argument("--working-root", default=None, help="fresh isolated OPM case directory")
    parser.add_argument("--source-root", default=None)
    parser.add_argument("--base-schedule", default=None)
    parser.add_argument("--baseline-record", default=None)
    parser.add_argument("--baseline-labels", default=None)
    parser.add_argument("--candidate-id", default=None)
    parser.add_argument("--womt-source", choices=("well_volume", "completion_volume"), default="well_volume")
    parser.add_argument("--months", type=int, default=224)
    parser.add_argument("--docker-image", default=OPM_IMAGE)
    parser.add_argument("--timeout-seconds", type=int, default=3 * 60 * 60)
    parser.add_argument("--simulator-name", default="strict-opm-flow")
    parser.add_argument("--simulator-version", default=OPM_VERSION)
    parser.add_argument("--resume", action="store_true", help="reuse and verify an existing raw replay record")
    parser.add_argument("--cleanup", action="store_true", help="remove this run's explicit .opm_case after recording")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    schedule = _resolve(args.schedule)
    output = _resolve(args.output)
    record_path = _resolve(args.record_output) if args.record_output else output.with_suffix(".opm-replay.json")
    working_root = (
        _resolve(args.working_root)
        if args.working_root
        else REPO_ROOT / "outputs" / "phase2_opm_recovery" / f"{schedule.stem}.opm_case"
    )

    try:
        if not schedule.is_file():
            raise RunnerContractError("SCHEDULE_NOT_FOUND", f"candidate schedule was not found: {schedule}")
        if args.resume:
            record = _load_replay_record(record_path)
            expected_input_hash = _sha256(schedule)
            actual_input_hash = str(record.input_identity.get("product_schedule_sha256", "")).lower()
            if actual_input_hash != expected_input_hash.lower():
                raise RunnerContractError(
                    "RESUME_SCHEDULE_HASH_MISMATCH",
                    "existing replay record does not belong to the supplied candidate schedule",
                )
        else:
            _ensure_fresh(output, record_path, working_root)
            record = run_upstream_strict_opm_replay(
                schedule,
                record_path,
                source_root=_resolve(args.source_root) if args.source_root else None,
                base_schedule=_resolve(args.base_schedule) if args.base_schedule else None,
                working_root=working_root,
                baseline_record_path=_resolve(args.baseline_record) if args.baseline_record else None,
                baseline_labels_path=_resolve(args.baseline_labels) if args.baseline_labels else None,
                candidate_id=args.candidate_id,
                womt_source=args.womt_source,
                months=args.months,
                docker_image=args.docker_image,
                simulator_name=args.simulator_name,
                simulator_version=args.simulator_version,
                timeout_seconds=args.timeout_seconds,
            )

        cleanup_result = _cleanup(working_root) if args.cleanup else None
        payload = _contract(
            record,
            input_schedule=schedule,
            record_path=record_path,
            working_root=working_root,
            resumed=args.resume,
            cleanup=cleanup_result,
        )
        _write_json(output, payload)
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
        return 0 if payload["status"] == "SUCCEEDED" else 2
    except RunnerContractError as exc:
        payload = _error_contract(
            exc.code,
            str(exc),
            output=output,
            input_schedule=schedule,
            record_path=record_path,
            working_root=working_root,
        )
        _write_json(output, payload)
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
