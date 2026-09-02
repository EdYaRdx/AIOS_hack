from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

import aios_track2.runtime.opm as opm
from aios_track2.runtime import OPM_IMAGE, OpmReplayRecord, StrictOpmPipelineError, run_upstream_strict_opm_replay


def test_pinned_flow_command_uses_read_only_case_and_writable_output(tmp_path: Path) -> None:
    command = opm._build_docker_command(tmp_path / "case", tmp_path / "out")

    assert command[0:3] == ["docker", "run", "--rm"]
    assert "type=bind,source=" in command[4]
    assert ",target=/case,readonly" in command[4]
    assert ",target=/out" in command[6]
    assert command[9] == OPM_IMAGE
    assert command[-2:] == ["--output-dir=/out", "/case/Model_Z.data"]


def test_pinned_flow_rejects_unexpected_image_digest(tmp_path: Path) -> None:
    with pytest.raises(StrictOpmPipelineError, match="digest"):
        opm._build_docker_command(tmp_path / "case", tmp_path / "out", "openporousmedia/opmreleases:latest")

    with pytest.raises(StrictOpmPipelineError, match="audited digest"):
        opm._build_docker_command(
            tmp_path / "case",
            tmp_path / "out",
            "openporousmedia/opmreleases@sha256:" + "0" * 64,
        )


def test_find_singleton_requires_exactly_one_output(tmp_path: Path) -> None:
    with pytest.raises(StrictOpmPipelineError, match="exactly one"):
        opm._find_singleton(tmp_path, ".SMSPEC")

    (tmp_path / "MODEL_Z.SMSPEC").write_text("summary", encoding="utf-8")
    assert opm._find_singleton(tmp_path, ".SMSPEC").name == "MODEL_Z.SMSPEC"

    (tmp_path / "other.SMSPEC").write_text("duplicate", encoding="utf-8")
    with pytest.raises(StrictOpmPipelineError, match="exactly one"):
        opm._find_singleton(tmp_path, ".SMSPEC")


def test_pinned_upstream_sources_are_hash_checked() -> None:
    opm._validate_upstream_sources()


def test_upstream_pipeline_orchestrates_export_and_score(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    base_schedule = tmp_path / "base.inc"
    base_schedule.write_text("base", encoding="utf-8")
    product_schedule = tmp_path / "product.inc"
    product_schedule.write_text("product", encoding="utf-8")
    record_path = tmp_path / "record.json"
    case_root = tmp_path / "case"

    monkeypatch.setattr(opm, "discover_repo_root", lambda: tmp_path)

    def fake_prepare(source: Path, output: Path, *, surface: str) -> Path:
        output.mkdir(parents=True, exist_ok=True)
        for name, contents in {
            "Model_Z.data": "DATA",
            "Model_Z_props.inc": "PROPS",
            "Model_Z_regs.inc": "REGS",
            "Model_Z_grid.inc": "GRID",
            "Model_Z_summary_opm_overlay.inc": "OVERLAY",
        }.items():
            (output / name).write_text(contents, encoding="utf-8")
        manifest = {
            "output_surface": surface,
            "transform_id": "audited-transform",
            "source_archive_sha256": "archive-hash",
            "source_file_sha256": {"Model_Z.data": "source-hash"},
            "transformed_file_sha256": {"Model_Z.data": "data-hash", "Model_Z_grid.inc": "grid-hash"},
        }
        path = output / "opm_compatibility_manifest.json"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        return path

    def fake_replay(base: Path, product: Path, output: Path) -> dict[str, object]:
        output.write_text("replayed", encoding="utf-8")
        digest = hashlib.sha256(output.read_bytes()).hexdigest().upper()
        manifest = {"replay_schedule_sha256": digest, "product_schedule_sha256": "product-hash"}
        (output.parent / "replay_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return manifest

    def fake_flow(case: Path, output: Path, *, image: str, timeout_seconds: int) -> float:
        (output / "MODEL_Z.SMSPEC").write_text("summary", encoding="utf-8")
        (output / "MODEL_Z.UNSMRY").write_text("summary", encoding="utf-8")
        return 0.25

    def fake_export(
        summary: Path,
        schedule: Path,
        data: Path,
        props: Path,
        regions: Path,
        output: Path,
        *,
        womt_source: str,
    ) -> Path:
        output.mkdir(parents=True, exist_ok=True)
        required = (
            "raw.csv",
            "native_summary.csv",
            "native_summary_full.csv",
            "native_completion_summary.csv",
            "pre_start_cumulative.npz",
            "controls.npy",
            "static_well_features.npy",
            "initial_dynamic_state.npy",
        )
        for name in required:
            (output / name).write_bytes(b"labels")
        scenario = {
            "scenario_id": "opm-provisional-test",
            "schedule_hash": hashlib.sha256(schedule.read_bytes()).hexdigest().upper(),
            "metadata": {"simulator_image_digest": opm.OPM_IMAGE_DIGEST},
        }
        path = output / "scenario.json"
        path.write_text(json.dumps(scenario), encoding="utf-8")
        return path

    monkeypatch.setattr(
        "aios_track2.runtime.upstream_opm.prepare_opm_compat_experiment.prepare",
        fake_prepare,
    )
    monkeypatch.setattr(
        "aios_track2.runtime.upstream_opm.prepare_opm_product_replay.prepare_replay",
        fake_replay,
    )
    monkeypatch.setattr(opm, "_run_pinned_flow", fake_flow)
    monkeypatch.setattr("aios_track2.runtime.upstream_opm.export_opm_summary.export", fake_export)
    monkeypatch.setattr(
        "aios_track2.runtime.upstream_opm.score_opm_replay_chdd.score",
        lambda labels, *, months: {"total_chdd_m": 12.5, "diagnostics": {"months": months}},
    )

    result = run_upstream_strict_opm_replay(
        product_schedule,
        record_path,
        source_root=source_root,
        base_schedule=base_schedule,
        working_root=case_root,
        candidate_id="candidate-1",
    )

    assert result == OpmReplayRecord.from_dict(json.loads(record_path.read_text(encoding="utf-8")))
    assert result.success is True
    assert result.candidate_id == "candidate-1"
    assert result.schedule_hash == hashlib.sha256((case_root / "Model_Z_sch.inc").read_bytes()).hexdigest().upper()
    assert result.official_chdd_m == 12.5
    assert result.fidelity == "provisional_strict_opm"
    assert result.evidence_source == "local_strict_opm"
    assert result.input_identity["upstream_commit"] == "1221e3cdfc40e02d3d8e601e22ce8a9ecb5e4eab"
    assert result.trajectory_output_identity is not None
    assert result.trajectory_output_identity["provenance"] == "provisional_strict_opm"


def test_upstream_pipeline_records_flow_failure_without_claiming_score(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    product_schedule = tmp_path / "product.inc"
    product_schedule.write_text("product", encoding="utf-8")
    source_root = tmp_path / "source"
    source_root.mkdir()
    base_schedule = tmp_path / "base.inc"
    base_schedule.write_text("base", encoding="utf-8")

    def fake_prepare(source: Path, output: Path, *, surface: str) -> Path:
        output.mkdir(parents=True, exist_ok=True)
        for name in ("Model_Z.data", "Model_Z_props.inc", "Model_Z_regs.inc", "Model_Z_grid.inc", "Model_Z_summary_opm_overlay.inc"):
            (output / name).write_text(name, encoding="utf-8")
        path = output / "opm_compatibility_manifest.json"
        path.write_text(json.dumps({"output_surface": surface}), encoding="utf-8")
        return path

    def fake_replay(base: Path, product: Path, output: Path) -> dict[str, object]:
        output.write_text("replayed", encoding="utf-8")
        return {"replay_schedule_sha256": hashlib.sha256(output.read_bytes()).hexdigest().upper()}

    monkeypatch.setattr(opm, "discover_repo_root", lambda: tmp_path)
    monkeypatch.setattr(
        "aios_track2.runtime.upstream_opm.prepare_opm_compat_experiment.prepare",
        fake_prepare,
    )
    monkeypatch.setattr(
        "aios_track2.runtime.upstream_opm.prepare_opm_product_replay.prepare_replay",
        fake_replay,
    )
    monkeypatch.setattr(
        opm,
        "_run_pinned_flow",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            StrictOpmPipelineError("OPM_FLOW_FAILED", "flow", "failed")
        ),
    )

    result = run_upstream_strict_opm_replay(
        product_schedule,
        tmp_path / "record.json",
        source_root=source_root,
        base_schedule=base_schedule,
    )

    assert result.success is False
    assert result.failure_code == "OPM_FLOW_FAILED"
    assert result.official_chdd_m is None
    assert result.constraint_result["failure_stage"] == "flow"
