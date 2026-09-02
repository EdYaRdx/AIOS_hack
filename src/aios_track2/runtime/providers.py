from __future__ import annotations

import os
from importlib.util import find_spec
from pathlib import Path

from aios_track2.domain import Trajectory
from aios_track2.simulator import (
    KnownStubTrajectoryProvider,
    KnownTrajectoryCase,
    ProviderUnavailableError,
    SyntheticDeclineProvider,
    SyntheticProviderConfig,
    TrajectoryProvider,
    UnavailableModelZTruthEngine,
)
from aios_track2.surrogate import TeamSurrogateTrajectoryProvider
from aios_track2.simulator.stub import make_trajectory_point

from .scenario import ProviderConfig, _parse_control


DEFAULT_TEAM_SURROGATE_ARTIFACT = Path(
    "artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42"
)


def trajectory_provider_catalog(repo_root: str | Path | None = None) -> tuple[dict[str, object], ...]:
    """Registry metadata consumed by the API/UI without creating fake providers."""
    root = Path(repo_root).resolve() if repo_root is not None else Path.cwd().resolve()
    artifact_path = _artifact_path({}, root)
    artifact_available = artifact_path.is_dir() and (artifact_path / "manifest.json").is_file()
    runtime_available = find_spec("torch") is not None
    return (
        {"type": "known_stub", "available": True, "detail": "predefined trajectories; not Model Z physics"},
        {"type": "synthetic_mock", "available": True, "detail": "deterministic synthetic trajectories; not Model Z physics"},
        {
            "type": "team_surrogate",
            "available": artifact_available and runtime_available,
            "artifact_available": artifact_available,
            "detail": (
                "provisional WellST artifact is available"
                if artifact_available
                else "provisional WellST artifact is not installed under the local artifact path"
            )
            if runtime_available
            else (
                "provisional WellST artifact is available but optional torch runtime is not installed"
                if artifact_available
                else "provisional WellST artifact and optional torch runtime are not installed"
            ),
            "artifact_path": str(artifact_path) if artifact_available else None,
        },
        {"type": "model_z", "available": False, "detail": "high-fidelity Model Z path is fail-closed"},
    )


def build_trajectory_provider(config: ProviderConfig) -> TrajectoryProvider:
    provider_type = config.type
    settings = dict(config.settings)
    if provider_type == "known_stub":
        cases = []
        for item in settings.get("cases", []):
            controls = tuple(_parse_control(control) for control in item["match_controls"])
            trajectory = Trajectory(
                tuple(sorted((make_trajectory_point(point) for point in item["points"]), key=lambda p: (p.date, p.well_id))),
                provider="known-stub-config",
                provenance=KnownStubTrajectoryProvider.provenance,
                metadata=dict(item.get("metadata", {})),
            )
            cases.append(KnownTrajectoryCase(controls, trajectory))
        return KnownStubTrajectoryProvider(cases)
    if provider_type == "synthetic_mock":
        return SyntheticDeclineProvider(SyntheticProviderConfig(**settings.get("config", {})))
    if provider_type in {"team_surrogate", "surrogate"}:
        artifact_path = _artifact_path(settings)
        if provider_type == "surrogate" and "artifact_path" not in settings:
            raise ProviderUnavailableError(
                "provider.type=surrogate is a legacy alias; configure team_surrogate with artifact_path"
            )
        return TeamSurrogateTrajectoryProvider(
            artifact_path,
            device=str(settings.get("device", "auto")),
        )
    if provider_type == "model_z":
        return UnavailableModelZTruthEngine()
    raise ValueError(f"unsupported provider.type: {provider_type}")


def _artifact_path(settings: dict[str, object], repo_root: str | Path | None = None) -> Path:
    value = settings.get("artifact_path") or os.environ.get(
        "AIOS_TEAM_SURROGATE_ARTIFACT", str(DEFAULT_TEAM_SURROGATE_ARTIFACT)
    )
    path = Path(str(value)).expanduser()
    if path.is_absolute():
        return path.resolve()
    root = Path(repo_root).resolve() if repo_root is not None else Path.cwd().resolve()
    return (root / path).resolve()
