from __future__ import annotations

import os
import hashlib
import json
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
from aios_track2.surrogate import (
    EnsembleTeamSurrogateTrajectoryProvider,
    TeamSurrogateTrajectoryProvider,
)
from aios_track2.simulator.stub import make_trajectory_point

from .scenario import ProviderConfig, _parse_control
from .artifacts import check_artifacts


DEFAULT_TEAM_SURROGATE_ARTIFACT = Path(
    "artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42"
)
DEFAULT_TEAM_SURROGATE_CHALLENGER_ARTIFACT = Path(
    "artifacts/team_surrogate/wellst-v1-6d2320a08a0a"
)
DEFAULT_TEAM_SURROGATE_ENSEMBLE_ROOT = Path(
    "artifacts/team_surrogate/aggressive_vnext_ensemble_20260905"
)
_ENSEMBLE_MEMBER_NAMES = ("seed07", "seed17", "seed42")
_SURROGATE_REQUIRED_FILES = (
    "manifest.json",
    "metrics.json",
    "model_config.json",
    "model_state_dict.pt",
    "normalization.json",
    "runtime_context.json",
    "runtime_context.npz",
)


def trajectory_provider_catalog(repo_root: str | Path | None = None) -> tuple[dict[str, object], ...]:
    """Registry metadata consumed by the API/UI without creating fake providers."""
    root = Path(repo_root).resolve() if repo_root is not None else Path.cwd().resolve()
    artifact_path = _artifact_path({}, root)
    artifact_available, artifact_detail = _artifact_readiness(root, artifact_path)
    challenger_path = _artifact_path(
        {"artifact_path": str(DEFAULT_TEAM_SURROGATE_CHALLENGER_ARTIFACT)}, root
    )
    challenger_available = challenger_path.is_dir() and (challenger_path / "manifest.json").is_file()
    ensemble_paths = _ensemble_artifact_paths({}, root)
    ensemble_available = all(
        path.is_dir() and (path / "manifest.json").is_file() for path in ensemble_paths
    )
    runtime_available = find_spec("torch") is not None
    return (
        {"type": "known_stub", "available": True, "detail": "predefined trajectories; not Model Z physics"},
        {"type": "synthetic_mock", "available": True, "detail": "deterministic synthetic trajectories; not Model Z physics"},
        {
            "type": "team_surrogate",
            "available": artifact_available and runtime_available,
            "artifact_available": artifact_available,
            "detail": (
                artifact_detail
                if artifact_available
                else artifact_detail
            )
            if runtime_available
            else (
                "provisional WellST artifact is available but optional torch runtime is not installed"
                if artifact_available
                else "provisional WellST artifact and optional torch runtime are not installed"
            ),
            "artifact_path": str(artifact_path) if artifact_available else None,
        },
        {
            "type": "team_surrogate_challenger",
            "available": challenger_available and runtime_available,
            "artifact_available": challenger_available,
            "detail": (
                "baseline-response challenger artifact is available"
                if challenger_available
                else "baseline-response challenger artifact is not installed"
            )
            if runtime_available
            else "baseline-response challenger artifact requires optional torch runtime",
            "artifact_path": str(challenger_path) if challenger_available else None,
        },
        {
            "type": "team_surrogate_ensemble",
            "available": ensemble_available and runtime_available,
            "artifact_available": ensemble_available,
            "detail": (
                "three-member aggressive baseline-response ensemble is available"
                if ensemble_available
                else "aggressive ensemble artifacts are not installed"
            )
            if runtime_available
            else "aggressive ensemble requires optional torch runtime",
            "artifact_paths": [str(path) for path in ensemble_paths] if ensemble_available else [],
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
    if provider_type in {"team_surrogate", "surrogate", "team_surrogate_challenger", "challenger_surrogate"}:
        default = (
            DEFAULT_TEAM_SURROGATE_CHALLENGER_ARTIFACT
            if provider_type in {"team_surrogate_challenger", "challenger_surrogate"}
            else DEFAULT_TEAM_SURROGATE_ARTIFACT
        )
        artifact_path = _artifact_path(
            settings,
            default=default,
            use_environment=provider_type in {"team_surrogate", "surrogate"},
        )
        if provider_type == "surrogate" and "artifact_path" not in settings:
            raise ProviderUnavailableError(
                "provider.type=surrogate is a legacy alias; configure team_surrogate with artifact_path"
            )
        return TeamSurrogateTrajectoryProvider(
            artifact_path,
            device=str(settings.get("device", "auto")),
            provider_name=(
                "team_surrogate_challenger"
                if provider_type in {"team_surrogate_challenger", "challenger_surrogate"}
                else "team_surrogate"
            ),
        )
    if provider_type in {"team_surrogate_ensemble", "ensemble_surrogate", "aggressive_ensemble"}:
        paths = _ensemble_artifact_paths(settings)
        return EnsembleTeamSurrogateTrajectoryProvider(
            paths,
            device=str(settings.get("device", "auto")),
        )
    if provider_type == "model_z":
        return UnavailableModelZTruthEngine()
    raise ValueError(f"unsupported provider.type: {provider_type}")


def _artifact_path(
    settings: dict[str, object],
    repo_root: str | Path | None = None,
    *,
    default: Path = DEFAULT_TEAM_SURROGATE_ARTIFACT,
    use_environment: bool = True,
) -> Path:
    value = settings.get("artifact_path")
    if value is None and use_environment:
        value = os.environ.get("AIOS_TEAM_SURROGATE_ARTIFACT", str(default))
    if value is None:
        value = default
    path = Path(str(value)).expanduser()
    if path.is_absolute():
        return path.resolve()
    root = Path(repo_root).resolve() if repo_root is not None else Path.cwd().resolve()
    return (root / path).resolve()


def _ensemble_artifact_paths(settings: dict[str, object], repo_root: str | Path | None = None) -> tuple[Path, ...]:
    values = settings.get("artifact_paths")
    if isinstance(values, (list, tuple)):
        paths = tuple(_resolve_config_path(value, repo_root) for value in values)
        if paths:
            return paths
    root_value = settings.get("artifact_root", str(DEFAULT_TEAM_SURROGATE_ENSEMBLE_ROOT))
    root = _resolve_config_path(root_value, repo_root)
    return tuple(root / member for member in _ENSEMBLE_MEMBER_NAMES)


def _resolve_config_path(value: object, repo_root: str | Path | None = None) -> Path:
    path = Path(str(value)).expanduser()
    if path.is_absolute():
        return path.resolve()
    root = Path(repo_root).resolve() if repo_root is not None else Path.cwd().resolve()
    return (root / path).resolve()


def _artifact_readiness(root: Path, artifact_path: Path) -> tuple[bool, str]:
    """Return a cheap, secret-free preflight for the declared team artifact.

    The full WellST backend still performs its complete schema and tensor
    validation at construction time. This preflight keeps the catalog honest
    about missing files and the repository-owned delivery hash before a run is
    submitted.
    """
    missing = [name for name in _SURROGATE_REQUIRED_FILES if not (artifact_path / name).is_file()]
    if missing:
        return False, "provisional WellST artifact is missing: " + ", ".join(missing)
    try:
        manifest = json.loads((artifact_path / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False, "provisional WellST artifact manifest is invalid"
    declared_checkpoint = manifest.get("checkpoint_sha256") if isinstance(manifest, dict) else None
    if not declared_checkpoint:
        return False, "provisional WellST artifact manifest has no checkpoint hash"
    try:
        digest = hashlib.sha256((artifact_path / "model_state_dict.pt").read_bytes()).hexdigest()
    except OSError:
        return False, "provisional WellST artifact checkpoint is unreadable"
    if digest.lower() != str(declared_checkpoint).lower():
        return False, "provisional WellST artifact checkpoint hash mismatch"

    declared_path = (root / DEFAULT_TEAM_SURROGATE_ARTIFACT).resolve()
    if artifact_path == declared_path and os.environ.get("AIOS_TEAM_SURROGATE_ARTIFACT") is None:
        try:
            delivery = check_artifacts(root)
        except ValueError as exc:
            return False, f"artifact delivery contract is invalid: {exc}"
        checks = delivery.get("checks", [])
        check = next((item for item in checks if item.get("install_path") == DEFAULT_TEAM_SURROGATE_ARTIFACT.as_posix()), None)
        if not isinstance(check, dict) or check.get("status") != "ready":
            return False, f"artifact delivery contract is not ready: {check.get('status', 'missing') if isinstance(check, dict) else 'missing'}"
    return True, "provisional WellST artifact is available and its checkpoint hash is valid"
