from __future__ import annotations

import json
from pathlib import Path
import subprocess

from aios_track2.runtime.artifacts import check_artifacts
from aios_track2.runtime.providers import (
    DEFAULT_TEAM_SURROGATE_ARTIFACT,
    _artifact_path,
    build_trajectory_provider,
    trajectory_provider_catalog,
)
from aios_track2.runtime.scenario import ProviderConfig
from aios_track2.runtime import load_optimization_scenario


ROOT = Path(__file__).resolve().parents[1]
CANONICAL_CONFIG = ROOT / "experiments" / "campaign" / "configs" / "baseline_real_initial_state_v1.json"
CANONICAL_ARTIFACT = ROOT / DEFAULT_TEAM_SURROGATE_ARTIFACT


def test_canonical_artifact_is_repository_relative_and_verified_without_override(monkeypatch) -> None:
    monkeypatch.delenv("AIOS_TEAM_SURROGATE_ARTIFACT", raising=False)

    resolved = _artifact_path({}, ROOT)
    assert resolved == CANONICAL_ARTIFACT.resolve()
    assert not DEFAULT_TEAM_SURROGATE_ARTIFACT.is_absolute()

    delivery = check_artifacts(ROOT)
    assert delivery["required_ready"] is True
    assert delivery["checks"][0]["artifact_id"] == "wellst-v1-ec95df7f7c95"
    assert delivery["checks"][0]["status"] == "ready"

    catalog = {item["type"]: item for item in trajectory_provider_catalog(ROOT)}
    assert catalog["team_surrogate"]["available"] is True
    assert Path(catalog["team_surrogate"]["artifact_path"]) == CANONICAL_ARTIFACT.resolve()


def test_canonical_provider_loads_the_declared_artifact() -> None:
    provider = build_trajectory_provider(
        ProviderConfig(
            "team_surrogate",
            {"artifact_path": str(CANONICAL_ARTIFACT), "device": "cpu"},
        )
    )

    assert provider.artifact_path == CANONICAL_ARTIFACT.resolve()
    assert provider.artifact_info.artifact_id == "wellst-v1-ec95df7f7c95"
    assert provider.status().available is True


def test_canonical_config_keeps_all_project_paths_relative() -> None:
    payload = json.loads(CANONICAL_CONFIG.read_text(encoding="utf-8"))
    for key in ("baseline_schedule.path", "initial_state.path", "initial_state.metadata_path", "provider.settings.artifact_path"):
        value: object = payload
        for part in key.split("."):
            value = value[part]
        assert isinstance(value, str)
        assert not Path(value).is_absolute(), (key, value)
        assert not value.startswith(("C:\\", "C:/")), (key, value)

    scenario = load_optimization_scenario(CANONICAL_CONFIG)
    assert len(scenario.baseline_schedule.well_ids) == 103
    assert len(scenario.baseline_schedule.steps) == 224
    assert scenario.initial_state.date.isoformat() == "2007-01-01"
    assert scenario.provider.type == "team_surrogate"


def test_missing_canonical_artifact_is_reported_without_affecting_known_stub(tmp_path: Path) -> None:
    missing = trajectory_provider_catalog(tmp_path)
    providers = {item["type"]: item for item in missing}
    assert providers["known_stub"]["available"] is True
    assert providers["team_surrogate"]["available"] is False
    assert "missing" in str(providers["team_surrogate"]["detail"])


def test_artifact_override_remains_supported(monkeypatch, tmp_path: Path) -> None:
    override = tmp_path / "alternate-artifact"
    override.mkdir()
    monkeypatch.setenv("AIOS_TEAM_SURROGATE_ARTIFACT", str(override))

    assert _artifact_path({}, ROOT) == override.resolve()


def test_docker_allowlists_the_same_canonical_artifact() -> None:
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    dockerignore = (ROOT / ".dockerignore").read_text(encoding="utf-8")
    relative = DEFAULT_TEAM_SURROGATE_ARTIFACT.as_posix()

    for name in (
        "manifest.json",
        "metrics.json",
        "model_config.json",
        "model_state_dict.pt",
        "normalization.json",
        "runtime_context.json",
        "runtime_context.npz",
    ):
        assert f"COPY {relative}/{name}" in dockerfile
        assert f"!{relative}/{name}" in dockerignore


def test_secrets_remain_ignored() -> None:
    env_result = subprocess.run(["git", "check-ignore", "--quiet", ".env"], cwd=ROOT, check=False)
    example_result = subprocess.run(
        ["git", "check-ignore", "--quiet", ".env.example"], cwd=ROOT, check=False
    )
    assert env_result.returncode == 0
    assert example_result.returncode == 1
    assert ".env" in (ROOT / ".gitignore").read_text(encoding="utf-8")
