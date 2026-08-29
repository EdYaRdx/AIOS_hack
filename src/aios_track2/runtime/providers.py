from __future__ import annotations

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
from aios_track2.simulator.stub import make_trajectory_point

from .scenario import ProviderConfig, _parse_control


def trajectory_provider_catalog() -> tuple[dict[str, object], ...]:
    """Registry metadata consumed by the API/UI without creating fake providers."""
    return (
        {"type": "known_stub", "available": True, "detail": "predefined trajectories; not Model Z physics"},
        {"type": "synthetic_mock", "available": True, "detail": "deterministic synthetic trajectories; not Model Z physics"},
        {"type": "surrogate", "available": False, "detail": "team surrogate is not registered yet"},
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
    if provider_type == "surrogate":
        raise ProviderUnavailableError(
            "surrogate provider is not configured in Phase 1; provide a TrajectoryProvider adapter later"
        )
    if provider_type == "model_z":
        return UnavailableModelZTruthEngine()
    raise ValueError(f"unsupported provider.type: {provider_type}")
