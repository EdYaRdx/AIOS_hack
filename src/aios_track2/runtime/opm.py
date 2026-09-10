from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
import os
import shlex
import shutil
import subprocess
import tempfile
from time import perf_counter
from typing import Any, Mapping, Sequence

from .upstream_opm import UPSTREAM_COMMIT, UPSTREAM_FILE_SHA256, UPSTREAM_REPOSITORY
from .campaign import OpmReplayRecord
from aios_track2.paths import discover_repo_root


OPM_IMAGE = (
    "openporousmedia/opmreleases@"
    "sha256:18c497f6a918c160cd290081d4163abf6e2c349797e18e3b5669c9095044adff"
)
OPM_VERSION = "2026.04"
OPM_IMAGE_DIGEST = OPM_IMAGE.split("@", 1)[1]
MODEL_Z_ROOT_RELATIVE = Path("external/organizer/model_z/original/extracted/Model_Z")


class StrictOpmReplayUnavailable(RuntimeError):
    """Raised only when a strict OPM runner is not configured or usable."""


class StrictOpmPipelineError(RuntimeError):
    """Typed failure from the built-in pinned upstream strict-OPM pipeline."""

    def __init__(self, code: str, stage: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.stage = stage


@dataclass(frozen=True, slots=True)
class StrictOpmCapability:
    """Bounded, side-effect-free capability result for the strict OPM lane."""

    schema_version: str
    native_available: bool
    docker_available: bool
    docker_opm_available: bool
    project_runner_available: bool
    inputs_available: bool
    executable: bool
    native_commands: Mapping[str, bool]
    docker_version: str | None
    docker_image: str
    docker_image_pinned: bool
    docker_image_present: bool | None
    project_runner_configured: bool
    project_runner_valid: bool
    required_inputs: Mapping[str, bool]
    reasons: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "STRICT_OPM_NATIVE_AVAILABLE": self.native_available,
            "STRICT_OPM_DOCKER_AVAILABLE": self.docker_opm_available,
            "STRICT_OPM_PROJECT_RUNNER_AVAILABLE": self.project_runner_available,
            "STRICT_OPM_INPUTS_AVAILABLE": self.inputs_available,
            "STRICT_OPM_EXECUTABLE": self.executable,
            "native_available": self.native_available,
            "docker_available": self.docker_available,
            "docker_opm_available": self.docker_opm_available,
            "project_runner_available": self.project_runner_available,
            "inputs_available": self.inputs_available,
            "executable": self.executable,
            "native_commands": dict(self.native_commands),
            "docker_version": self.docker_version,
            "docker_image": self.docker_image,
            "docker_image_pinned": self.docker_image_pinned,
            "docker_image_present": self.docker_image_present,
            "project_runner_configured": self.project_runner_configured,
            "project_runner_valid": self.project_runner_valid,
            "required_inputs": dict(self.required_inputs),
            "reasons": list(self.reasons),
        }


def check_strict_opm_capability(repo_root: str | Path | None = None) -> StrictOpmCapability:
    """Inspect strict OPM prerequisites without running Flow or changing files.

    Docker checks are limited to the client/daemon version and local presence
    of the audited digest-pinned image.  A working Docker daemon alone is not
    reported as an executable strict OPM path.
    """

    root = Path(repo_root).resolve() if repo_root is not None else discover_repo_root()
    source = root / MODEL_Z_ROOT_RELATIVE
    archive = source.parent.parent / "archive" / "Model_Z_final_OPM.zip"
    required_inputs = {
        "model_z_root": source.is_dir(),
        "model_z_data": (source / "Model_Z.data").is_file(),
        "model_z_schedule": (source / "Model_Z_sch.inc").is_file(),
        "model_z_grid": (source / "Model_Z_grid.inc").is_file(),
        "model_z_summary": (source / "Model_Z_summary.inc").is_file(),
        "model_z_archive": archive.is_file(),
        "pinned_upstream_sources": True,
        "replay_scripts": all(
            (Path(__file__).resolve().parent / "upstream_opm" / name).is_file()
            for name in (
                "prepare_opm_compat_experiment.py",
                "prepare_opm_product_replay.py",
                "export_opm_summary.py",
                "score_opm_replay_chdd.py",
            )
        ),
        "pinned_docker_config": "@sha256:" in OPM_IMAGE and bool(OPM_IMAGE_DIGEST),
    }
    try:
        _validate_upstream_sources()
    except StrictOpmPipelineError:
        required_inputs["pinned_upstream_sources"] = False
    inputs_available = all(required_inputs.values())

    native_commands = {name: shutil.which(name) is not None for name in ("flow", "opm", "mpirun")}
    native_available = native_commands["flow"] or native_commands["opm"]

    docker_version: str | None = None
    docker_daemon_available = False
    docker_image_present: bool | None = None
    if shutil.which("docker") is None:
        docker_image_present = False
    else:
        try:
            version = subprocess.run(
                ["docker", "version", "--format", "{{.Server.Version}}"],
                capture_output=True,
                text=True,
                check=False,
                timeout=3.0,
            )
            docker_daemon_available = version.returncode == 0
            docker_version = (version.stdout or "").strip() or None
        except (OSError, subprocess.SubprocessError):
            docker_daemon_available = False
        if docker_daemon_available:
            try:
                image = subprocess.run(
                    ["docker", "image", "inspect", OPM_IMAGE],
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=3.0,
                )
                docker_image_present = image.returncode == 0
            except (OSError, subprocess.SubprocessError):
                docker_image_present = False
        else:
            docker_image_present = False
    docker_image_pinned = "@sha256:" in OPM_IMAGE
    docker_opm_available = bool(docker_daemon_available and docker_image_pinned and docker_image_present and inputs_available)

    command_value = os.environ.get("AIOS_STRICT_OPM_COMMAND")
    project_runner_configured = bool(command_value)
    project_runner_valid = False
    if command_value:
        try:
            argv = _command_argv(command_value)
            placeholders = " ".join(argv)
            executable = bool(argv) and (
                Path(argv[0]).is_file() if (Path(argv[0]).is_absolute() or "/" in argv[0] or "\\" in argv[0])
                else shutil.which(argv[0]) is not None
            )
            project_runner_valid = (
                executable and "{schedule}" in placeholders and "{result}" in placeholders
            )
        except (TypeError, ValueError):
            project_runner_valid = False
    project_runner_available = project_runner_configured and project_runner_valid and inputs_available

    reasons: list[str] = []
    if not native_available:
        reasons.append("native_flow_or_opm_missing")
    if not docker_daemon_available:
        reasons.append("docker_daemon_unavailable")
    elif not docker_image_present:
        reasons.append("pinned_opm_image_not_present")
    if not project_runner_configured:
        reasons.append("project_runner_not_configured")
    elif not project_runner_valid:
        reasons.append("project_runner_command_invalid")
    missing_inputs = [name for name, available in required_inputs.items() if not available]
    if missing_inputs:
        reasons.append("required_inputs_missing:" + ",".join(sorted(missing_inputs)))
    executable = bool(inputs_available and (native_available or docker_opm_available or project_runner_available))
    if not executable:
        reasons.append("no_executable_strict_opm_path")
    return StrictOpmCapability(
        schema_version="aios.track2.strict-opm-capability.v1",
        native_available=native_available,
        docker_available=docker_daemon_available,
        docker_opm_available=docker_opm_available,
        project_runner_available=project_runner_available,
        inputs_available=inputs_available,
        executable=executable,
        native_commands=native_commands,
        docker_version=docker_version,
        docker_image=OPM_IMAGE,
        docker_image_pinned=docker_image_pinned,
        docker_image_present=docker_image_present,
        project_runner_configured=project_runner_configured,
        project_runner_valid=project_runner_valid,
        required_inputs=required_inputs,
        reasons=tuple(reasons),
    )


def _build_docker_command(case_root: Path, opm_output: Path, image: str = OPM_IMAGE) -> list[str]:
    """Build the isolated read-only-deck / writable-results Flow invocation."""

    if "@sha256:" not in image:
        raise StrictOpmPipelineError(
            "OPM_IMAGE_NOT_DIGEST_PINNED", "validate", "strict OPM requires a digest-pinned image"
        )
    if image.rsplit("@", 1)[1].lower() != OPM_IMAGE_DIGEST.lower():
        raise StrictOpmPipelineError(
            "OPM_IMAGE_DIGEST_UNEXPECTED", "validate", "strict OPM image digest is not the audited digest"
        )
    return [
        "docker",
        "run",
        "--rm",
        "--mount",
        f"type=bind,source={case_root.resolve()},target=/case,readonly",
        "--mount",
        f"type=bind,source={opm_output.resolve()},target=/out",
        "--entrypoint",
        "flow",
        image,
        "--output-dir=/out",
        "/case/Model_Z.data",
    ]


def _find_singleton(output_dir: Path, suffix: str) -> Path:
    matches = sorted(
        path for path in output_dir.iterdir()
        if path.is_file() and path.name.upper().endswith(suffix.upper())
    )
    if len(matches) != 1:
        raise StrictOpmPipelineError(
            "OPM_OUTPUT_IDENTITY_INVALID",
            "flow_output",
            f"expected exactly one {suffix} in isolated OPM output",
        )
    return matches[0]


def _run_pinned_flow(
    case_root: Path,
    opm_output: Path,
    *,
    image: str,
    timeout_seconds: int,
) -> float:
    argv = _build_docker_command(case_root, opm_output, image)
    started = perf_counter()
    try:
        completed = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout_seconds,
            cwd=opm_output,
        )
    except subprocess.TimeoutExpired as exc:
        (opm_output / "flow.stdout.log").write_text(str(exc.stdout or ""), encoding="utf-8")
        (opm_output / "flow.stderr.log").write_text(str(exc.stderr or ""), encoding="utf-8")
        raise StrictOpmPipelineError("OPM_FLOW_TIMEOUT", "flow", "pinned OPM Flow timed out") from exc
    except OSError as exc:
        raise StrictOpmPipelineError("OPM_FLOW_EXECUTION_FAILED", "flow", "could not execute Docker Flow") from exc
    runtime_s = perf_counter() - started
    (opm_output / "flow.stdout.log").write_text(completed.stdout or "", encoding="utf-8")
    (opm_output / "flow.stderr.log").write_text(completed.stderr or "", encoding="utf-8")
    if completed.returncode != 0:
        raise StrictOpmPipelineError(
            "OPM_FLOW_FAILED", "flow", "pinned OPM Flow returned a non-zero exit status"
        )
    return runtime_s


def _copy_export_context(case_root: Path, opm_output: Path) -> None:
    """Place only the audited metadata needed by the upstream exporter by the summary."""

    for name in (
        "opm_compatibility_manifest.json",
        "Model_Z_grid.inc",
        "Model_Z_summary_opm_overlay.inc",
    ):
        source = case_root / name
        if not source.is_file():
            raise StrictOpmPipelineError(
                "OPM_EXPORT_CONTEXT_MISSING", "export_context", f"missing audited export context: {name}"
            )
        shutil.copy2(source, opm_output / name)


def _validate_upstream_sources() -> None:
    package_root = Path(__file__).resolve().parent / "upstream_opm"
    for name, expected in UPSTREAM_FILE_SHA256.items():
        path = package_root / name
        if not path.is_file() or _sha256_canonical_text(path).upper() != expected.upper():
            raise StrictOpmPipelineError(
                "UPSTREAM_SOURCE_HASH_MISMATCH",
                "validate",
                f"pinned upstream source hash mismatch: {name}",
            )


def _label_identity(labels_root: Path) -> dict[str, Any]:
    required = (
        "scenario.json",
        "raw.csv",
        "native_summary.csv",
        "native_summary_full.csv",
        "native_completion_summary.csv",
        "pre_start_cumulative.npz",
        "controls.npy",
        "static_well_features.npy",
        "initial_dynamic_state.npy",
    )
    files: dict[str, str] = {}
    for name in required:
        path = labels_root / name
        if not path.is_file():
            raise StrictOpmPipelineError(
                "OPM_EXPORT_OUTPUT_INCOMPLETE", "export", f"missing required trajectory output: {name}"
            )
        files[name] = _sha256(path)
    return {"path": str(labels_root), "files_sha256": files}


def _pipeline_blocked_record(
    schedule: Path,
    simulator_name: str,
    simulator_version: str,
    error: StrictOpmPipelineError,
    *,
    runtime_s: float | None,
    input_identity: dict[str, Any] | None = None,
) -> OpmReplayRecord:
    identity = dict(input_identity or {})
    identity.setdefault("schedule_path", str(schedule))
    identity.setdefault("schedule_sha256", _sha256(schedule) if schedule.is_file() else None)
    return _blocked_record(
        schedule,
        simulator_name,
        simulator_version,
        error.code,
        runtime_s=runtime_s,
        input_identity=identity,
        failure_stage=error.stage,
    )


def run_upstream_strict_opm_replay(
    product_schedule_path: str | Path,
    record_path: str | Path,
    *,
    source_root: str | Path | None = None,
    base_schedule: str | Path | None = None,
    working_root: str | Path | None = None,
    baseline_record_path: str | Path | None = None,
    baseline_labels_path: str | Path | None = None,
    candidate_id: str | None = None,
    womt_source: str = "well_volume",
    months: int = 12,
    docker_image: str = OPM_IMAGE,
    simulator_name: str = "strict-opm-flow",
    simulator_version: str = OPM_VERSION,
    timeout_seconds: int = 3 * 60 * 60,
) -> OpmReplayRecord:
    """Run the pinned upstream compatibility -> Flow -> export -> CHDD path.

    The organizer deck is copied into a fresh working case and never mounted
    writable.  The only supported fidelity label is ``provisional_strict_opm``.
    """

    schedule = Path(product_schedule_path).resolve()
    record = Path(record_path).resolve()
    total_started = perf_counter()
    stage = "validate"
    identity: dict[str, Any] = {
        "product_schedule_path": str(schedule),
        "product_schedule_sha256": _sha256(schedule) if schedule.is_file() else None,
        "opm_image": docker_image,
        "opm_image_digest": docker_image.split("@", 1)[1] if "@" in docker_image else None,
        "upstream_repository": UPSTREAM_REPOSITORY,
        "upstream_commit": UPSTREAM_COMMIT,
        "upstream_file_sha256": dict(UPSTREAM_FILE_SHA256),
        "fidelity": "provisional_strict_opm",
    }
    try:
        if not schedule.is_file():
            raise StrictOpmPipelineError("SCHEDULE_NOT_FOUND", stage, "product schedule was not found")
        if not 0 < months:
            raise StrictOpmPipelineError("OPM_MONTHS_INVALID", stage, "months must be positive")
        if timeout_seconds <= 0:
            raise StrictOpmPipelineError("OPM_TIMEOUT_INVALID", stage, "timeout_seconds must be positive")
        _build_docker_command(Path("."), Path("."), docker_image)
        _validate_upstream_sources()

        root = discover_repo_root()
        source = Path(source_root).resolve() if source_root is not None else root / MODEL_Z_ROOT_RELATIVE
        base = Path(base_schedule).resolve() if base_schedule is not None else source / "Model_Z_sch.inc"
        if not source.is_dir():
            raise StrictOpmPipelineError("OPM_SOURCE_NOT_FOUND", stage, "organizer Model Z source directory was not found")
        if not base.is_file():
            raise StrictOpmPipelineError("OPM_BASE_SCHEDULE_NOT_FOUND", stage, "base Model Z schedule was not found")
        identity.update({"source_root": str(source), "base_schedule": str(base)})
        case_root = (
            Path(working_root).resolve()
            if working_root is not None
            else record.parent / f"{record.stem}.opm_case"
        )
        if case_root.exists() and any(case_root.iterdir()):
            raise StrictOpmPipelineError("OPM_WORKING_ROOT_NOT_EMPTY", stage, "working root must be fresh")
        case_root.parent.mkdir(parents=True, exist_ok=True)
        opm_output = case_root / "opm_output"
        labels_root = case_root / "labels"

        from .upstream_opm import prepare_opm_compat_experiment as compatibility
        from .upstream_opm import prepare_opm_product_replay as product_replay
        from .upstream_opm import export_opm_summary as exporter
        from .upstream_opm import score_opm_replay_chdd as scorer

        stage = "compatibility"
        compatibility_manifest_path = compatibility.prepare(
            source,
            case_root,
            surface="provisional_opm_completion_volume",
        )
        compatibility_manifest = json.loads(compatibility_manifest_path.read_text(encoding="utf-8"))
        identity["compatibility_manifest_sha256"] = _sha256(compatibility_manifest_path)
        identity["compatibility_manifest"] = compatibility_manifest
        if compatibility_manifest.get("output_surface") != "provisional_opm_completion_volume":
            raise StrictOpmPipelineError(
                "OPM_COMPATIBILITY_SURFACE_INVALID", stage, "compatibility surface is not completion-volume"
            )

        stage = "product_replay"
        replay_schedule = case_root / "Model_Z_sch.inc"
        replay_manifest = product_replay.prepare_replay(base, schedule, replay_schedule)
        actual_replay_hash = _sha256(replay_schedule).upper()
        if str(replay_manifest.get("replay_schedule_sha256", "")).upper() != actual_replay_hash:
            raise StrictOpmPipelineError(
                "OPM_REPLAY_SCHEDULE_HASH_MISMATCH", stage, "product replay manifest does not match schedule bytes"
            )
        identity["product_replay_manifest"] = replay_manifest
        identity["replay_schedule_sha256"] = actual_replay_hash

        stage = "export_context"
        opm_output.mkdir(parents=True, exist_ok=True)
        _copy_export_context(case_root, opm_output)

        stage = "flow"
        flow_runtime_s = _run_pinned_flow(
            case_root,
            opm_output,
            image=docker_image,
            timeout_seconds=timeout_seconds,
        )
        summary_path = _find_singleton(opm_output, ".SMSPEC")
        _find_singleton(opm_output, ".UNSMRY")
        identity["flow_runtime_s"] = flow_runtime_s

        stage = "export"
        labels_root.mkdir(parents=True, exist_ok=True)
        scenario_path = exporter.export(
            summary_path,
            replay_schedule,
            case_root / "Model_Z.data",
            case_root / "Model_Z_props.inc",
            case_root / "Model_Z_regs.inc",
            labels_root,
            womt_source=womt_source,
        )
        label_identity = _label_identity(labels_root)
        scenario = json.loads(scenario_path.read_text(encoding="utf-8"))
        if str(scenario.get("schedule_hash", "")).upper() != actual_replay_hash:
            raise StrictOpmPipelineError(
                "OPM_EXPORT_SCHEDULE_HASH_MISMATCH", stage, "exported scenario schedule hash differs from replay"
            )
        metadata = scenario.get("metadata") if isinstance(scenario.get("metadata"), dict) else {}
        if metadata.get("simulator_image_digest") != OPM_IMAGE_DIGEST:
            raise StrictOpmPipelineError(
                "OPM_EXPORT_IMAGE_DIGEST_MISMATCH", stage, "exported trajectory does not carry the audited image digest"
            )
        identity["trajectory_output"] = label_identity
        identity["trajectory_scenario_sha256"] = _sha256(scenario_path)

        stage = "score"
        scored = scorer.score(labels_root, months=months)
        official_chdd = float(scored["total_chdd_m"])
        baseline_chdd: float | None = None
        if baseline_labels_path is not None:
            baseline_labels = Path(baseline_labels_path).resolve()
            baseline_scored = scorer.score(baseline_labels, months=months)
            baseline_chdd = float(baseline_scored["total_chdd_m"])
        if baseline_record_path is not None:
            baseline_record = OpmReplayRecord.from_dict(
                json.loads(Path(baseline_record_path).resolve().read_text(encoding="utf-8"))
            )
            if not baseline_record.success or baseline_record.official_chdd_m is None:
                raise StrictOpmPipelineError(
                    "OPM_BASELINE_RECORD_INVALID", stage, "baseline replay record is not a successful local replay"
                )
            if baseline_chdd is not None and abs(baseline_chdd - baseline_record.official_chdd_m) > 1e-8:
                raise StrictOpmPipelineError(
                    "OPM_BASELINE_CHDD_MISMATCH", stage, "baseline labels and record disagree"
                )
            baseline_chdd = baseline_record.official_chdd_m
        delta = official_chdd - baseline_chdd if baseline_chdd is not None else None
        uplift = delta / baseline_chdd * 100.0 if delta is not None and baseline_chdd else None
        result = OpmReplayRecord(
            candidate_id=candidate_id or schedule.stem,
            schedule_hash=actual_replay_hash,
            simulator_name=simulator_name,
            simulator_version=simulator_version,
            input_identity=identity,
            runtime_s=perf_counter() - total_started,
            success=True,
            trajectory_output_identity={
                **label_identity,
                "scenario_id": scenario.get("scenario_id"),
                "scenario_sha256": _sha256(scenario_path),
                "provenance": "provisional_strict_opm",
                "womt_source": womt_source,
            },
            official_chdd_m=official_chdd,
            baseline_chdd_m=baseline_chdd,
            delta_chdd_m=delta,
            uplift_percent=uplift,
            constraint_result={
                "status": "unknown",
                "reason": "strict OPM replay score is authoritative for economics; runtime constraints are not re-derived here",
                "official_chdd_diagnostics": scored.get("diagnostics", {}),
            },
            fidelity="provisional_strict_opm",
            evidence_source="local_strict_opm",
            confirmed_improvement=baseline_chdd is not None and delta is not None and delta > 0.0,
        )
    except StrictOpmPipelineError as exc:
        result = _pipeline_blocked_record(
            schedule,
            simulator_name,
            simulator_version,
            exc,
            runtime_s=perf_counter() - total_started,
            input_identity=identity,
        )
    except Exception as exc:
        error = StrictOpmPipelineError(
            f"OPM_{stage.upper()}_FAILED",
            stage,
            type(exc).__name__,
        )
        result = _pipeline_blocked_record(
            schedule,
            simulator_name,
            simulator_version,
            error,
            runtime_s=perf_counter() - total_started,
            input_identity=identity,
        )
    _write_record(record, result)
    return result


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
    input_identity: Mapping[str, Any] | None = None,
    failure_stage: str | None = None,
) -> OpmReplayRecord:
    identity = dict(input_identity or {})
    identity.setdefault("schedule_path", str(schedule))
    identity.setdefault("schedule_sha256", _sha256(schedule) if schedule.is_file() else None)
    return OpmReplayRecord(
        candidate_id=schedule.stem,
        schedule_hash=_sha256(schedule) if schedule.is_file() else "unavailable",
        simulator_name=simulator_name,
        simulator_version=simulator_version,
        input_identity=identity,
        runtime_s=runtime_s,
        success=False,
        trajectory_output_identity=None,
        official_chdd_m=None,
        baseline_chdd_m=None,
        delta_chdd_m=None,
        uplift_percent=None,
        constraint_result={
            "status": "unknown",
            **({"failure_stage": failure_stage} if failure_stage else {}),
        },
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


def _sha256_canonical_text(path: Path) -> str:
    """Hash a text source after normalizing transport-level line endings."""

    try:
        raw = path.read_bytes()
    except OSError:
        return "unavailable"
    canonical = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(canonical).hexdigest()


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
