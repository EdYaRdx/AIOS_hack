"""Product-owned boundary for bounded physical verification.

The normal optimizer remains surrogate-backed.  This module exposes only the
approved H14-001 evidence lane and composes the existing strict-OPM runner.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import hashlib
import json
from pathlib import Path
import re
from threading import Lock
from typing import Any, Literal, Mapping
from uuid import uuid4

from aios_track2.data import ModelZScheduleParser
from aios_track2.paths import discover_repo_root

from .campaign import OpmReplayRecord
from .opm import (
    OPM_IMAGE,
    OPM_VERSION,
    check_strict_opm_capability,
    run_upstream_strict_opm_replay,
)


PHYSICAL_SCHEMA = "aios.track2.physical-verification.v1"
GOLDEN_MANIFEST_SCHEMA = "aios.track2.golden-physical-incumbent.v1"
GOLDEN_INCUMBENT_ID = "H14-001"
GOLDEN_MANIFEST_RELATIVE = Path("experiments/phase17/golden_physical_incumbent.json")
PHYSICAL_OUTPUT_RELATIVE = Path("outputs/physical_verifications")
BASELINE_REPLAY_RELATIVE = Path("experiments/campaign/replays/baseline_local_strict_opm.json")
MODEL_Z_ROOT_RELATIVE = Path("external/organizer/model_z/original/extracted/Model_Z")
PHYSICAL_CHDD_ABS_TOLERANCE = 1e-6
_SAFE_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")


class PhysicalVerificationError(RuntimeError):
    """Typed, safe failure at the physical-verification boundary."""

    def __init__(self, code: str, message: str, *, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


@dataclass(frozen=True, slots=True)
class PhysicalVerificationRequest:
    verification_id: str
    incumbent_id: str
    candidate_id: str
    scenario_id: str
    schedule_sha256: str
    verification_backend: Literal["strict_opm"] = "strict_opm"
    expected_economic_basis: str = "OfficialChddAdapter/Official CHDD"
    timeout_seconds: int = 3 * 60 * 60

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "aios.track2.physical-verification-request.v1",
            "verification_id": self.verification_id,
            "incumbent_id": self.incumbent_id,
            "candidate_id": self.candidate_id,
            "scenario_id": self.scenario_id,
            "schedule_sha256": self.schedule_sha256,
            "verification_backend": self.verification_backend,
            "expected_economic_basis": self.expected_economic_basis,
            "timeout_seconds": self.timeout_seconds,
        }


@dataclass(frozen=True, slots=True)
class PhysicalVerificationResult:
    verification_id: str
    status: str
    verification_level: str
    candidate_id: str
    scenario_id: str
    schedule_hash: str
    replay_hash: str | None
    official_chdd_m: float | None
    baseline_chdd_m: float | None
    delta_chdd_m: float | None
    uplift_percent: float | None
    runtime_s: float | None
    control_semantics: Mapping[str, Any]
    provenance: Mapping[str, Any]
    diagnostics: Mapping[str, Any]
    failure_code: str | None = None
    failure_reason: str | None = None
    warnings: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": PHYSICAL_SCHEMA,
            "verification_id": self.verification_id,
            "status": self.status,
            "verification_level": self.verification_level,
            "candidate_id": self.candidate_id,
            "scenario_id": self.scenario_id,
            "schedule_hash": self.schedule_hash,
            "replay_hash": self.replay_hash,
            "official_chdd_m": self.official_chdd_m,
            "baseline_chdd_m": self.baseline_chdd_m,
            "delta_chdd_m": self.delta_chdd_m,
            "uplift_percent": self.uplift_percent,
            "runtime_s": self.runtime_s,
            "control_semantics": dict(self.control_semantics),
            "provenance": dict(self.provenance),
            "diagnostics": dict(self.diagnostics),
            "failure_code": self.failure_code,
            "failure_reason": self.failure_reason,
            "warnings": list(self.warnings),
        }

    def public_dict(self, repo_root: str | Path | None = None) -> dict[str, Any]:
        return _redact_paths(self.to_dict(), Path(repo_root or discover_repo_root()).resolve())


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    if path.suffix.lower() in {".csv", ".inc", ".json"}:
        data = path.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        digest.update(data)
    else:
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    return digest.hexdigest()


def _inside(root: Path, relative: str, *, code: str) -> Path:
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        raise PhysicalVerificationError(code, "golden manifest contains an unsafe path")
    resolved = (root / path).resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise PhysicalVerificationError(code, "golden manifest path escapes the repository") from exc
    return resolved


def load_golden_physical_manifest(repo_root: str | Path | None = None) -> dict[str, Any]:
    root = Path(repo_root or discover_repo_root()).resolve()
    path = root / GOLDEN_MANIFEST_RELATIVE
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PhysicalVerificationError("GOLDEN_MANIFEST_INVALID", "golden physical manifest is unavailable") from exc
    if not isinstance(payload, dict) or payload.get("schema_version") != GOLDEN_MANIFEST_SCHEMA:
        raise PhysicalVerificationError("GOLDEN_MANIFEST_INVALID", "unsupported golden physical manifest")
    if payload.get("incumbent_id") != GOLDEN_INCUMBENT_ID:
        raise PhysicalVerificationError("GOLDEN_IDENTITY_INVALID", "golden incumbent identity is not approved")
    schedule = payload.get("schedule")
    if not isinstance(schedule, dict):
        raise PhysicalVerificationError("GOLDEN_MANIFEST_INVALID", "golden schedule identity is missing")
    schedule_path = _inside(root, str(schedule.get("relative_path", "")), code="GOLDEN_PATH_INVALID")
    expected_hash = str(schedule.get("sha256", "")).lower()
    if not schedule_path.is_file() or _sha256(schedule_path).lower() != expected_hash:
        raise PhysicalVerificationError("GOLDEN_SCHEDULE_HASH_MISMATCH", "golden schedule identity does not match")
    expected_size = schedule.get("size_bytes")
    if expected_size is not None and schedule_path.stat().st_size != int(expected_size):
        raise PhysicalVerificationError("GOLDEN_SCHEDULE_SIZE_MISMATCH", "golden schedule size does not match")
    for key in ("scenario_path", "baseline_schedule_relative_path", "initial_state_relative_path", "initial_state_metadata_relative_path"):
        value = payload.get(key) or schedule.get(key)
        if value:
            _inside(root, str(value), code="GOLDEN_PATH_INVALID")
    baseline_path = _inside(
        root,
        str(schedule.get("baseline_schedule_relative_path", "")),
        code="GOLDEN_PATH_INVALID",
    )
    baseline_hash = str(schedule.get("baseline_schedule_sha256", "")).lower()
    if not baseline_path.is_file() or _sha256(baseline_path).lower() != baseline_hash:
        raise PhysicalVerificationError("GOLDEN_BASELINE_HASH_MISMATCH", "immutable baseline schedule identity does not match")
    initial = payload.get("initial_state")
    if not isinstance(initial, dict):
        raise PhysicalVerificationError("GOLDEN_MANIFEST_INVALID", "initial state identity is missing")
    initial_path = _inside(root, str(payload["initial_state_relative_path"]), code="GOLDEN_PATH_INVALID")
    metadata_path = _inside(root, str(payload["initial_state_metadata_relative_path"]), code="GOLDEN_PATH_INVALID")
    if not initial_path.is_file() or _sha256(initial_path).lower() != str(initial.get("csv_sha256", "")).lower():
        raise PhysicalVerificationError("GOLDEN_INITIAL_STATE_HASH_MISMATCH", "initial state CSV identity does not match")
    if not metadata_path.is_file() or _sha256(metadata_path).lower() != str(initial.get("metadata_sha256", "")).lower():
        raise PhysicalVerificationError("GOLDEN_INITIAL_METADATA_HASH_MISMATCH", "initial state metadata identity does not match")
    return payload


def _control_dict(control: Any) -> dict[str, Any]:
    return {
        "well_id": control.well_id,
        "mode": control.mode.value,
        "target_rate": float(control.target_rate),
        "control_mode": control.control_mode,
    }


def audit_schedule_controls(
    base_schedule: str | Path,
    candidate_schedule: str | Path,
    *,
    start: str = "2007-01-01",
    end: str = "2025-08-01",
) -> dict[str, Any]:
    """Compare parsed effective controls in the candidate management window."""

    start_date = date.fromisoformat(start)
    end_date = date.fromisoformat(end)
    parser = ModelZScheduleParser()
    base = parser.parse(base_schedule)
    candidate = parser.parse(candidate_schedule)

    def indexed(parsed: Any) -> dict[tuple[date, str], Any]:
        return {
            (step.date, control.well_id): control
            for step in parsed.schedule.steps
            if start_date <= step.date <= end_date
            for control in step.controls
        }

    base_index = indexed(base)
    candidate_index = indexed(candidate)
    changes: list[dict[str, Any]] = []
    for key in sorted(set(base_index) | set(candidate_index)):
        before = base_index.get(key)
        after = candidate_index.get(key)
        if before is None or after is None or _control_dict(before) != _control_dict(after):
            changes.append({
                "date": key[0].isoformat(),
                "well_id": key[1],
                "before": _control_dict(before) if before else None,
                "after": _control_dict(after) if after else None,
            })
    changed_wells = sorted({item["well_id"] for item in changes})
    before_rates = sorted({item["before"]["target_rate"] for item in changes if item["before"] is not None})
    after_rates = sorted({item["after"]["target_rate"] for item in changes if item["after"] is not None})
    return {
        "window": {"start": start, "end": end},
        "candidate_date_count": sum(start_date <= step.date <= end_date for step in candidate.schedule.steps),
        "changed_control_count": len(changes),
        "changed_wells": changed_wells,
        "intended_controls": {
            "well_ids": ["6"],
            "mode": "injector",
            "control_mode": "RATE",
            "baseline_rates_observed": before_rates,
            "candidate_rates_observed": after_rates,
            "requested_candidate_rate": 200.0,
        },
        "parsed_controls": {
            "changed_control_count": len(changes),
            "first_change": changes[0] if changes else None,
            "last_change": changes[-1] if changes else None,
            "changed_wells": changed_wells,
        },
        "effective_controls": {
            "status": "strongest_available_replay_evidence",
            "source": "product_replay_manifest plus parser audit",
            "limitation": "strict OPM does not emit a per-command semantic trace; simulator outputs are validated by replay identity and trajectory hashes",
        },
        "same_date_overwritten_events": sum(
            event.overwritten_by_later_same_date_command
            and start_date <= event.date <= end_date
            for event in candidate.command_events
        ),
        "controls_changed": bool(changes),
        "changes": changes,
    }


def _redact_paths(value: Any, root: Path, key: str | None = None) -> Any:
    if isinstance(value, Mapping):
        return {str(k): _redact_paths(v, root, str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [_redact_paths(item, root, key) for item in value]
    if isinstance(value, tuple):
        return [_redact_paths(item, root, key) for item in value]
    if isinstance(value, str) and key and ("path" in key.lower() or key.lower() in {"source_root", "working_root"}):
        try:
            path = Path(value)
            if path.is_absolute():
                return path.resolve().relative_to(root).as_posix()
        except (OSError, RuntimeError, ValueError):
            return "<external-path>"
    return value


class PhysicalVerificationService:
    """Run only the approved, bounded H14-001 strict-OPM verification."""

    def __init__(self, repo_root: str | Path | None = None, output_root: str | Path | None = None) -> None:
        self.repo_root = Path(repo_root or discover_repo_root()).resolve()
        self.output_root = Path(output_root or self.repo_root / PHYSICAL_OUTPUT_RELATIVE).resolve()
        self.output_root.mkdir(parents=True, exist_ok=True)
        self._lock = Lock()

    def capability(self) -> dict[str, Any]:
        return check_strict_opm_capability(self.repo_root).to_dict()

    def get(self, verification_id: str) -> dict[str, Any]:
        self._validate_id(verification_id)
        path = self.output_root / verification_id / "verification_result.json"
        if not path.is_file():
            raise PhysicalVerificationError("PHYSICAL_VERIFICATION_NOT_FOUND", "physical verification not found", status_code=404)
        try:
            result = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise PhysicalVerificationError("PHYSICAL_VERIFICATION_CORRUPT", "physical verification result is unreadable", status_code=500) from exc
        return _redact_paths(result, self.repo_root)

    def verify_golden(self, *, timeout_seconds: int = 3 * 60 * 60) -> PhysicalVerificationResult:
        if not 1 <= timeout_seconds <= 3 * 60 * 60:
            raise PhysicalVerificationError("PHYSICAL_TIMEOUT_INVALID", "physical verification timeout is out of bounds")
        with self._lock:
            manifest = load_golden_physical_manifest(self.repo_root)
            verification_id = f"h14-001-{uuid4().hex[:10]}"
            run_dir = self.output_root / verification_id
            run_dir.mkdir(parents=True, exist_ok=False)
            schedule = _inside(self.repo_root, str(manifest["schedule"]["relative_path"]), code="GOLDEN_PATH_INVALID")
            schedule_hash = _sha256(schedule)
            request = PhysicalVerificationRequest(
                verification_id=verification_id,
                incumbent_id=GOLDEN_INCUMBENT_ID,
                candidate_id=str(manifest["candidate_id"]),
                scenario_id=str(manifest["scenario_id"]),
                schedule_sha256=schedule_hash,
                timeout_seconds=timeout_seconds,
            )
            self._write_json(run_dir / "verification_request.json", request.to_dict())
            capability = self.capability()
            if not capability.get("executable"):
                result = self._failure_result(
                    request,
                    capability,
                    "STRICT_OPM_UNAVAILABLE",
                    "; ".join(capability.get("reasons", [])) or "strict OPM is unavailable",
                    status="BLOCKED",
                )
                self._persist_result(run_dir, result)
                return result

            base_schedule = _inside(
                self.repo_root,
                str(manifest["schedule"]["baseline_schedule_relative_path"]),
                code="GOLDEN_PATH_INVALID",
            )
            source_root = self.repo_root / MODEL_Z_ROOT_RELATIVE
            replay_record_path = run_dir / "opm_replay.json"
            try:
                replay = run_upstream_strict_opm_replay(
                    schedule,
                    replay_record_path,
                    source_root=source_root,
                    base_schedule=base_schedule,
                    working_root=run_dir / "opm_case",
                    baseline_record_path=self.repo_root / BASELINE_REPLAY_RELATIVE,
                    candidate_id=request.candidate_id,
                    womt_source="well_volume",
                    months=224,
                    docker_image=OPM_IMAGE,
                    simulator_name="strict-opm-flow",
                    simulator_version=OPM_VERSION,
                    timeout_seconds=timeout_seconds,
                )
                controls = audit_schedule_controls(
                    base_schedule,
                    schedule,
                    start=str(manifest["control_semantics"]["window"]["start"]),
                    end=str(manifest["control_semantics"]["window"]["end"]),
                )
                checks = {
                    "candidate_identity": replay.candidate_id == request.candidate_id,
                    "schedule_identity": replay.input_identity.get("product_schedule_sha256", "").lower() == schedule_hash.lower(),
                    "control_semantics": controls["changed_control_count"] == int(manifest["control_semantics"]["changed_control_count"]),
                    "control_target_identity": controls["changed_wells"] == list(manifest["control_semantics"]["changed_wells"])
                    and all(
                        item["after"]["mode"] == "injector"
                        and item["after"]["control_mode"] == "RATE"
                        and item["after"]["target_rate"] == 200.0
                        for item in controls["changes"]
                    ),
                    "official_chdd_tolerance": replay.official_chdd_m is not None and abs(
                        replay.official_chdd_m - float(manifest["expected_result"]["official_chdd_m"])
                    ) <= PHYSICAL_CHDD_ABS_TOLERANCE,
                }
                success = replay.success and all(checks.values())
                result = PhysicalVerificationResult(
                    verification_id=verification_id,
                    status="SUCCEEDED" if success else "FAILED",
                    verification_level="PROVISIONAL_STRICT_OPM",
                    candidate_id=request.candidate_id,
                    scenario_id=request.scenario_id,
                    schedule_hash=schedule_hash,
                    replay_hash=replay.schedule_hash if replay.success else None,
                    official_chdd_m=replay.official_chdd_m,
                    baseline_chdd_m=replay.baseline_chdd_m,
                    delta_chdd_m=replay.delta_chdd_m,
                    uplift_percent=replay.uplift_percent,
                    runtime_s=replay.runtime_s,
                    control_semantics=controls,
                    provenance={
                        "source": "product_level_golden_replay",
                        "verification_backend": "strict_opm",
                        "simulator_name": replay.simulator_name,
                        "simulator_version": replay.simulator_version,
                        "opm_image": OPM_IMAGE,
                        "economic_authority": "OfficialChddAdapter/Official CHDD",
                    },
                    diagnostics={"checks": checks, "replay": replay.to_dict(), "capability": capability},
                    failure_code=None if success else (replay.failure_code or "PHYSICAL_VERIFICATION_CHECK_FAILED"),
                    failure_reason=None if success else "golden replay completed but one or more identity checks failed",
                    warnings=(
                        "Runtime constraints are not re-derived by the strict-OPM replay lane."
                        if replay.success
                        else "No physical result is accepted when strict OPM fails."
                    ,),
                )
            except Exception as exc:
                result = self._failure_result(
                    request,
                    capability,
                    "PHYSICAL_VERIFICATION_FAILED",
                    type(exc).__name__,
                    status="FAILED",
                )
            self._persist_result(run_dir, result)
            return result

    def _failure_result(
        self,
        request: PhysicalVerificationRequest,
        capability: Mapping[str, Any],
        code: str,
        reason: str,
        *,
        status: str,
    ) -> PhysicalVerificationResult:
        return PhysicalVerificationResult(
            verification_id=request.verification_id,
            status=status,
            verification_level="PROVISIONAL_STRICT_OPM",
            candidate_id=request.candidate_id,
            scenario_id=request.scenario_id,
            schedule_hash=request.schedule_sha256,
            replay_hash=None,
            official_chdd_m=None,
            baseline_chdd_m=None,
            delta_chdd_m=None,
            uplift_percent=None,
            runtime_s=None,
            control_semantics={},
            provenance={"source": "product_level_golden_replay", "verification_backend": "strict_opm"},
            diagnostics={"capability": dict(capability)},
            failure_code=code,
            failure_reason=reason,
        )

    def _persist_result(self, run_dir: Path, result: PhysicalVerificationResult) -> None:
        self._write_json(run_dir / "verification_result.json", result.to_dict())

    @staticmethod
    def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        temporary.replace(path)

    @staticmethod
    def _validate_id(value: str) -> None:
        if not _SAFE_ID.fullmatch(value):
            raise PhysicalVerificationError("PHYSICAL_VERIFICATION_ID_INVALID", "invalid physical verification id", status_code=404)


__all__ = [
    "GOLDEN_INCUMBENT_ID",
    "GOLDEN_MANIFEST_RELATIVE",
    "PHYSICAL_CHDD_ABS_TOLERANCE",
    "PhysicalVerificationError",
    "PhysicalVerificationRequest",
    "PhysicalVerificationResult",
    "PhysicalVerificationService",
    "audit_schedule_controls",
    "load_golden_physical_manifest",
]
