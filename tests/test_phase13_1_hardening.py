from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

import aios_track2.runtime.opm as opm
import aios_track2.runtime.optimize as optimize_runtime
from aios_track2.api.server import _public_provider_item, create_app


ROOT = Path(__file__).resolve().parents[1]


def test_strict_opm_docker_daemon_is_not_reported_as_executable_without_image(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_which(name: str) -> str | None:
        return "docker.exe" if name == "docker" else None

    def fake_run(argv: list[str], **_: object) -> SimpleNamespace:
        if argv[1:3] == ["version", "--format"]:
            return SimpleNamespace(returncode=0, stdout="29.4.3")
        if argv[1:3] == ["image", "inspect"]:
            return SimpleNamespace(returncode=1, stdout="")
        raise AssertionError(argv)

    monkeypatch.setattr(opm.shutil, "which", fake_which)
    monkeypatch.setattr(opm.subprocess, "run", fake_run)

    capability = opm.check_strict_opm_capability(ROOT)

    assert capability.docker_available is True
    assert capability.docker_image_present is False
    assert capability.docker_opm_available is False
    assert capability.executable is False
    assert "pinned_opm_image_not_present" in capability.reasons


def test_strict_opm_capability_accepts_a_valid_configured_project_runner(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AIOS_STRICT_OPM_COMMAND", "python -m project_runner {schedule} {result}")
    monkeypatch.setattr(
        opm.shutil,
        "which",
        lambda name: "python.exe" if name == "python" else None,
    )

    capability = opm.check_strict_opm_capability(ROOT)

    assert capability.project_runner_configured is True
    assert capability.project_runner_valid is True
    assert capability.project_runner_available is True
    assert capability.executable is True


def test_repository_provenance_records_clean_and_relevant_dirty_states(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "new.py").write_text("value = 1\n", encoding="utf-8")
    status_text = " M src/changed.py\n?? src/new.py\n?? outputs/generated.json\n"

    def fake_run(argv: list[str], **_: object) -> SimpleNamespace:
        if "rev-parse" in argv:
            return SimpleNamespace(stdout="abc123\n")
        if "status" in argv:
            return SimpleNamespace(stdout=status_text)
        if "diff" in argv:
            return SimpleNamespace(stdout=b"tracked diff")
        raise AssertionError(argv)

    monkeypatch.setattr(optimize_runtime.subprocess, "run", fake_run)

    head, dirty, diff_hash = optimize_runtime._repository_provenance(tmp_path)

    assert head == "abc123"
    assert dirty is True
    assert diff_hash


def test_repository_provenance_records_clean_checkout(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def fake_run(argv: list[str], **_: object) -> SimpleNamespace:
        if "rev-parse" in argv:
            return SimpleNamespace(stdout="abc123\n")
        if "status" in argv:
            return SimpleNamespace(stdout="")
        if "diff" in argv:
            return SimpleNamespace(stdout=b"")
        raise AssertionError(argv)

    monkeypatch.setattr(optimize_runtime.subprocess, "run", fake_run)

    head, dirty, diff_hash = optimize_runtime._repository_provenance(tmp_path)

    assert head == "abc123"
    assert dirty is False
    assert diff_hash


def test_repository_provenance_degrades_when_git_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    def unavailable(*_: object, **__: object) -> object:
        raise OSError("git is unavailable")

    monkeypatch.setattr(optimize_runtime.subprocess, "run", unavailable)

    assert optimize_runtime._repository_provenance(tmp_path) == (None, None, None)


def test_public_ensemble_paths_redact_external_and_resolve_relative_members(tmp_path: Path) -> None:
    external = ROOT.parent / "external-private" / "model"
    payload = _public_provider_item(
        {
            "type": "team_surrogate_ensemble",
            "artifact_paths": ["artifacts/team_surrogate/member-a", str(external)],
        },
        ROOT,
    )

    assert payload["artifact_paths"] == [
        "artifacts/team_surrogate/member-a",
        "<external-artifact>",
    ]
    assert str(ROOT) not in str(payload)
    assert str(external) not in str(payload)


def test_unexpected_api_failure_is_logged_with_traceback_but_response_is_sanitized(
    caplog: pytest.LogCaptureFixture,
    tmp_path: Path,
) -> None:
    from fastapi.testclient import TestClient

    client = TestClient(create_app(repo_root=ROOT, output_root=tmp_path / "runs"))
    service = client.app.state.experiment_service

    def fail(**_: object) -> dict[str, object]:
        raise RuntimeError("local failure")

    service.run = fail
    with caplog.at_level("ERROR", logger="aios_track2.api.server"):
        response = client.post("/api/runs", json={"scenario": "phase1-known-stub"})

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "RUN_FAILED",
        "message": "run failed",
        "detail_type": "RuntimeError",
    }
    assert "experiment run failed" in caplog.text
    assert "local failure" in caplog.text
    assert "Traceback" in caplog.text
    assert sum(record.getMessage() == "experiment run failed" for record in caplog.records) == 1
