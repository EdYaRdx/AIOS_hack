from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Mapping

from aios_track2.config import load_json_config
from aios_track2.constraints import ConstraintConfig
from aios_track2.domain import (
    ControlSchedule,
    FieldState,
    Provenance,
    ScheduleStep,
    WellControl,
    WellMode,
    WellState,
)
from aios_track2.optimization import BeamSearchConfig, RiskConfig


@dataclass(frozen=True, slots=True)
class HorizonConfig:
    start: date
    months: int

    def __post_init__(self) -> None:
        if self.months < 1:
            raise ValueError("horizon.months must be positive")


@dataclass(frozen=True, slots=True)
class ProviderConfig:
    type: str
    settings: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class MasConfig:
    mode: str = "offline_deterministic"

    def __post_init__(self) -> None:
        if self.mode != "offline_deterministic":
            raise ValueError("Phase 1 supports only mas.mode='offline_deterministic'")


@dataclass(frozen=True, slots=True)
class ArtifactConfig:
    output_root: Path = Path("outputs/runs")
    schedule_filename: str = "wells_schedule.inc"
    report_filename: str = "run_report.json"
    manifest_filename: str = "manifest.json"
    top_k: int = 5

    def __post_init__(self) -> None:
        if self.top_k < 1:
            raise ValueError("artifacts.top_k must be positive")


@dataclass(frozen=True, slots=True)
class OptimizationScenario:
    scenario_id: str
    baseline_schedule: ControlSchedule
    initial_state: FieldState
    horizon: HorizonConfig
    constraints: ConstraintConfig
    provider: ProviderConfig
    optimizer: BeamSearchConfig
    risk: RiskConfig
    mas: MasConfig = MasConfig()
    objective: str = "maximize_official_chdd_subject_to_constraints"
    artifacts: ArtifactConfig = ArtifactConfig()
    run_id: str | None = None
    region_mapping: Mapping[str, str] = field(default_factory=dict)
    region_mode: str = "field"
    well_locations: Mapping[str, tuple[int, int]] = field(default_factory=dict)
    region_size: int = 20
    region_provenance: str = "field_wide_fallback"

    def __post_init__(self) -> None:
        if not self.scenario_id.strip():
            raise ValueError("scenario_id must not be blank")
        if self.objective != "maximize_official_chdd_subject_to_constraints":
            raise ValueError("unsupported objective for Phase 1")
        if self.region_mode not in {"field", "explicit", "spatial"}:
            raise ValueError("region mode must be field, explicit, or spatial")
        if self.region_size < 1:
            raise ValueError("region_size must be positive")
        known_wells = set(self.baseline_schedule.well_ids)
        unknown_mapped_wells = set(self.region_mapping) - known_wells
        if unknown_mapped_wells:
            raise ValueError(f"region mapping contains unknown wells: {sorted(unknown_mapped_wells)}")
        unknown_locations = set(self.well_locations) - known_wells
        if unknown_locations:
            raise ValueError(f"well locations contain unknown wells: {sorted(unknown_locations)}")

    @property
    def effective_run_id(self) -> str:
        return self.run_id or self.scenario_id


def load_optimization_scenario(path: str | Path) -> OptimizationScenario:
    payload = load_json_config(path)
    region_mapping, region_mode, well_locations, region_size, region_provenance = _parse_regions(
        payload.get("regions", payload.get("region_mapping", {}))
    )
    try:
        scenario = OptimizationScenario(
            scenario_id=str(payload["scenario_id"]),
            run_id=payload.get("run_id"),
            baseline_schedule=_parse_schedule(payload["baseline_schedule"]),
            initial_state=_parse_field_state(payload["initial_state"]),
            horizon=HorizonConfig(
                date.fromisoformat(str(payload["horizon"]["start"])),
                int(payload["horizon"]["months"]),
            ),
            constraints=ConstraintConfig(**payload["constraints"]),
            provider=ProviderConfig(
                str(payload["provider"]["type"]),
                payload["provider"].get("settings", {}),
            ),
            optimizer=BeamSearchConfig(
                beam_width=int(payload["optimizer"].get("beam_width", 4)),
                iterations=int(payload["optimizer"].get("iterations", 3)),
                rate_step=float(payload["optimizer"].get("rate_step", 10.0)),
                regional_factors=tuple(float(item) for item in payload["optimizer"].get("regional_factors", [0.9, 1.1])),
                producer_regional_factors=tuple(
                    float(item) for item in payload["optimizer"].get("producer_regional_factors", [])
                ),
                injector_regional_factors=tuple(
                    float(item) for item in payload["optimizer"].get("injector_regional_factors", [])
                ),
                allow_conversion=bool(payload["optimizer"].get("allow_conversion", False)),
                max_discrete_candidates=int(payload["optimizer"].get("max_discrete_candidates", 64)),
                max_regions=int(payload["optimizer"].get("max_regions", 8)),
                max_selected_wells=int(payload["optimizer"].get("max_selected_wells", 8)),
                continuous_population=int(payload["optimizer"].get("continuous_population", 0)),
                continuous_iterations=int(payload["optimizer"].get("continuous_iterations", 0)),
                total_evaluation_budget=int(payload["optimizer"].get("total_evaluation_budget", 256)),
                seed=int(payload["optimizer"].get("seed", 42)),
            ),
            risk=RiskConfig(
                uncertainty_penalty=float(payload.get("risk", {}).get("uncertainty_penalty", 0.0)),
                ood_penalty=float(payload.get("risk", {}).get("ood_penalty", 0.0)),
                trust_region_penalty=float(payload.get("risk", {}).get("trust_region_penalty", 0.0)),
            ),
            mas=MasConfig(str(payload.get("mas", {}).get("mode", "offline_deterministic"))),
            objective=str(payload.get("objective", "maximize_official_chdd_subject_to_constraints")),
            artifacts=ArtifactConfig(
                output_root=Path(payload.get("artifacts", {}).get("output_root", "outputs/runs")),
                schedule_filename=str(payload.get("artifacts", {}).get("schedule_filename", "wells_schedule.inc")),
                report_filename=str(payload.get("artifacts", {}).get("report_filename", "run_report.json")),
                manifest_filename=str(payload.get("artifacts", {}).get("manifest_filename", "manifest.json")),
                top_k=int(payload.get("artifacts", {}).get("top_k", 5)),
            ),
            region_mapping=region_mapping,
            region_mode=region_mode,
            well_locations=well_locations,
            region_size=region_size,
            region_provenance=region_provenance,
        )
    except KeyError as exc:
        raise ValueError(f"missing scenario field: {exc}") from exc
    return scenario


def _parse_schedule(payload: Mapping[str, Any]) -> ControlSchedule:
    steps = tuple(
        ScheduleStep(
            date.fromisoformat(str(step["date"])),
            tuple(_parse_control(control) for control in step["controls"]),
        )
        for step in payload["steps"]
    )
    return ControlSchedule(
        steps,
        name=str(payload.get("name", "scenario-baseline")),
        provenance=Provenance(str(payload.get("provenance", Provenance.SYNTHETIC_MOCK.value))),
    )


def _parse_control(payload: Mapping[str, Any]) -> WellControl:
    return WellControl(
        str(payload["well_id"]),
        WellMode(str(payload["mode"])),
        float(payload.get("target_rate", 0.0)),
        str(payload.get("control_mode", "RATE")),
        dict(payload.get("metadata", {})),
    )


def _parse_field_state(payload: Mapping[str, Any]) -> FieldState:
    return FieldState(
        date.fromisoformat(str(payload["date"])),
        tuple(
            WellState(
                str(well["well_id"]),
                WellMode(str(well["mode"])),
                wlpr=float(well.get("wlpr", 0.0)),
                womr=float(well.get("womr", 0.0)),
                wwir=float(well.get("wwir", 0.0)),
                bhp=float(well.get("bhp", 0.0)),
                thp=float(well.get("thp", 0.0)),
            )
            for well in payload.get("wells", [])
        ),
    )


def _parse_regions(
    payload: object,
) -> tuple[dict[str, str], str, dict[str, tuple[int, int]], int, str]:
    """Parse explicit or deterministic spatial region configuration."""
    if not payload:
        return {}, "field", {}, 20, "field_wide_fallback"
    if not isinstance(payload, Mapping):
        raise ValueError("regions must be an object")
    if "mode" not in payload and "mapping" not in payload and "locations" not in payload:
        return {str(well_id): str(region_id) for well_id, region_id in payload.items()}, "explicit", {}, 20, "scenario_explicit_region_map"
    mode = str(payload.get("mode", "explicit"))
    mapping_payload = payload.get("mapping", {})
    if not isinstance(mapping_payload, Mapping):
        raise ValueError("regions.mapping must be an object")
    mapping = {str(well_id): str(region_id) for well_id, region_id in mapping_payload.items()}
    locations_payload = payload.get("locations", {})
    if not isinstance(locations_payload, Mapping):
        raise ValueError("regions.locations must be an object")
    locations: dict[str, tuple[int, int]] = {}
    for well_id, location in locations_payload.items():
        if isinstance(location, Mapping):
            locations[str(well_id)] = (int(location["i"]), int(location["j"]))
        elif isinstance(location, (list, tuple)) and len(location) == 2:
            locations[str(well_id)] = (int(location[0]), int(location[1]))
        else:
            raise ValueError(f"invalid spatial location for well {well_id!r}")
    provenance = str(payload.get("provenance", "scenario_explicit_region_map" if mode == "explicit" else "project_spatial_region_generation"))
    return mapping, mode, locations, int(payload.get("region_size", 20)), provenance
