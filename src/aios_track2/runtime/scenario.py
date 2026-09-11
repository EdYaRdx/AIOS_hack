from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from calendar import monthrange
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from aios_track2.config import get_polza_settings, load_json_config
from aios_track2.constraints import ConstraintConfig, constraint_config_from_payload
from aios_track2.data import ModelZScheduleParser
from aios_track2.domain import (
    ControlSchedule,
    FieldState,
    Provenance,
    ScheduleStep,
    WellControl,
    WellMode,
    WellState,
)
from aios_track2.economics import ChddRuntimeConfig
from aios_track2.optimization import BeamSearchConfig, RiskConfig

from .initial_state import load_initial_state_csv


@dataclass(frozen=True, slots=True)
class HorizonConfig:
    start: date
    months: int

    def __post_init__(self) -> None:
        if self.months < 1:
            raise ValueError("horizon.months must be positive")

    @property
    def end(self) -> date:
        return _add_months(self.start, self.months)


@dataclass(frozen=True, slots=True)
class ProviderConfig:
    type: str
    settings: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class MasConfig:
    mode: str = "offline_deterministic"
    llm_model: str = "deepseek/deepseek-v4-flash-0731"
    llm_provider: str = "fireworks"
    llm_base_url: str = "https://polza.ai/api/v1"
    routing_mode: str = "strict"
    allow_fallbacks: bool = False
    reasoning: str = "low"
    max_llm_calls: int = 10
    max_tool_calls_per_agent: int = 12
    # Planner intents may legally use a region-wide scope. Keep enough room
    # for a valid structured response even when a provider expands that scope.
    max_output_tokens: int = 2048
    timeout_seconds: float = 30.0
    max_retries: int = 1
    max_iterations: int = 2
    max_context_wells: int = 24
    search_intent_policy: str = "legacy"

    def __post_init__(self) -> None:
        if self.mode not in {"offline_deterministic", "offline", "live"}:
            raise ValueError("mas.mode must be offline_deterministic, offline, or live")
        if not self.llm_model.strip() or not self.llm_provider.strip() or not self.llm_base_url.strip():
            raise ValueError("live MAS model, provider, and base URL must not be blank")
        if self.routing_mode not in {"auto", "strict"}:
            raise ValueError("mas.routing_mode must be auto or strict")
        if self.allow_fallbacks != (self.routing_mode == "auto"):
            raise ValueError("mas.allow_fallbacks must match mas.routing_mode")
        if self.reasoning not in {"none", "low", "medium", "high", "minimal"}:
            raise ValueError("mas.reasoning must be none, low, medium, high, or minimal")
        if self.max_llm_calls < 1 or self.max_tool_calls_per_agent < 0 or self.max_output_tokens < 1:
            raise ValueError("MAS call and output limits must be positive")
        if self.timeout_seconds <= 0 or self.max_retries < 0 or self.max_retries > 1:
            raise ValueError("MAS timeout must be positive and max_retries must be 0 or 1")
        if self.max_iterations not in {1, 2}:
            raise ValueError("MAS max_iterations must be 1 or 2")
        if self.max_context_wells < 1 or self.max_context_wells > 64:
            raise ValueError("MAS max_context_wells must be between 1 and 64")
        if self.search_intent_policy not in {"legacy", "evidence_fixed"}:
            raise ValueError("mas.search_intent_policy must be legacy or evidence_fixed")

    @property
    def enabled(self) -> bool:
        return self.mode == "live"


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
    evaluation_horizon: HorizonConfig | None = None
    economic: ChddRuntimeConfig = field(default_factory=ChddRuntimeConfig)
    mas: MasConfig = MasConfig()
    objective: str = "maximize_official_chdd_subject_to_constraints"
    artifacts: ArtifactConfig = ArtifactConfig()
    run_id: str | None = None
    region_mapping: Mapping[str, str] = field(default_factory=dict)
    region_mode: str = "field"
    well_locations: Mapping[str, tuple[int, int]] = field(default_factory=dict)
    region_size: int = 20
    region_provenance: str = "field_wide_fallback"
    source_path: str | None = None

    def __post_init__(self) -> None:
        if self.evaluation_horizon is None:
            object.__setattr__(self, "evaluation_horizon", self.horizon)
        if not self.scenario_id.strip():
            raise ValueError("scenario_id must not be blank")
        if self.objective != "maximize_official_chdd_subject_to_constraints":
            raise ValueError("unsupported objective for Phase 1")
        if self.region_mode not in {"field", "explicit", "spatial"}:
            raise ValueError("region mode must be field, explicit, or spatial")
        if self.region_size < 1:
            raise ValueError("region_size must be positive")
        assert self.evaluation_horizon is not None
        if self.horizon.start < self.evaluation_horizon.start or self.horizon.end > self.evaluation_horizon.end:
            raise ValueError("optimization horizon must be contained in evaluation horizon")
        schedule_dates = {step.date for step in self.baseline_schedule.steps}
        expected_evaluation_dates = {
            _add_months(self.evaluation_horizon.start, month)
            for month in range(self.evaluation_horizon.months)
        }
        if not expected_evaluation_dates.issubset(schedule_dates):
            missing = sorted(expected_evaluation_dates - schedule_dates)
            raise ValueError(f"baseline schedule does not cover evaluation horizon: {missing}")
        if self.initial_state.date > self.evaluation_horizon.start:
            raise ValueError("initial_state.date must not be after evaluation horizon start")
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

    @property
    def optimization_horizon(self) -> HorizonConfig:
        """Canonical optimizer mutation window; ``horizon`` remains a legacy alias."""
        return self.horizon


def load_optimization_scenario(path: str | Path) -> OptimizationScenario:
    source_path = Path(path)
    payload = load_json_config(source_path)
    polza = get_polza_settings()
    region_mapping, region_mode, well_locations, region_size, region_provenance = _parse_regions(
        payload.get("regions", payload.get("region_mapping", {}))
    )
    try:
        mas_payload = payload.get("mas", {})
        if not isinstance(mas_payload, Mapping):
            raise ValueError("mas must be an object")
        mas_mode = str(mas_payload.get("mode", "offline_deterministic"))
        routing_mode = str(mas_payload.get("routing_mode", "auto" if mas_mode == "live" else "strict"))
        optimization_horizon_payload = payload.get("optimization_horizon", payload.get("horizon"))
        evaluation_horizon_payload = payload.get("evaluation_horizon", optimization_horizon_payload)
        if not isinstance(optimization_horizon_payload, Mapping) or not isinstance(evaluation_horizon_payload, Mapping):
            raise ValueError("optimization_horizon and evaluation_horizon must be objects")
        baseline_schedule = _parse_schedule(payload["baseline_schedule"], source_path.parent)
        scenario = OptimizationScenario(
            scenario_id=str(payload["scenario_id"]),
            run_id=payload.get("run_id"),
            baseline_schedule=baseline_schedule,
            initial_state=_parse_field_state(payload["initial_state"], baseline_schedule, source_path.parent),
            horizon=HorizonConfig(
                date.fromisoformat(str(optimization_horizon_payload["start"])),
                int(optimization_horizon_payload["months"]),
            ),
            evaluation_horizon=HorizonConfig(
                date.fromisoformat(str(evaluation_horizon_payload["start"])),
                int(evaluation_horizon_payload["months"]),
            ),
            constraints=constraint_config_from_payload(payload["constraints"]),
            provider=ProviderConfig(
                str(payload["provider"]["type"]),
                _parse_provider_settings(payload["provider"], source_path.parent),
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
                search_profile=str(payload["optimizer"].get("search_profile", "normal")),
                producer_delta_candidates=tuple(
                    float(item) for item in payload["optimizer"].get("producer_delta_candidates", [])
                ),
                injector_delta_candidates=tuple(
                    float(item) for item in payload["optimizer"].get("injector_delta_candidates", [])
                ),
                diversity_strategy=str(payload["optimizer"].get("diversity_strategy", "legacy")),
                multiwell_enabled=bool(payload["optimizer"].get("multiwell_enabled", False)),
                single_candidate_share=float(payload["optimizer"].get("single_candidate_share", 0.4)),
                pair_candidate_share=float(payload["optimizer"].get("pair_candidate_share", 0.35)),
                triplet_candidate_share=float(payload["optimizer"].get("triplet_candidate_share", 0.15)),
                exploration_candidate_share=float(payload["optimizer"].get("exploration_candidate_share", 0.1)),
                coverage_floor=bool(payload["optimizer"].get("coverage_floor", True)),
            ),
            risk=RiskConfig(
                uncertainty_penalty=float(payload.get("risk", {}).get("uncertainty_penalty", 0.0)),
                ood_penalty=float(payload.get("risk", {}).get("ood_penalty", 0.0)),
                trust_region_penalty=float(payload.get("risk", {}).get("trust_region_penalty", 0.0)),
            ),
            economic=_parse_economic_config(payload.get("economic", payload.get("economics", {})), source_path.parent),
            mas=MasConfig(
                mode=mas_mode,
                llm_model=str(mas_payload.get("llm_model", polza.model)),
                llm_provider=str(mas_payload.get("llm_provider", polza.provider)),
                llm_base_url=str(mas_payload.get("llm_base_url", polza.base_url)),
                routing_mode=routing_mode,
                allow_fallbacks=bool(mas_payload.get("allow_fallbacks", routing_mode == "auto")),
                reasoning=str(mas_payload.get("reasoning", "low")),
                max_llm_calls=int(mas_payload.get("max_llm_calls", 10)),
                max_tool_calls_per_agent=int(mas_payload.get("max_tool_calls_per_agent", 12)),
                max_output_tokens=int(mas_payload.get("max_output_tokens", 2048)),
                timeout_seconds=float(mas_payload.get("timeout_seconds", 30.0)),
                max_retries=int(mas_payload.get("max_retries", 1)),
                max_iterations=int(mas_payload.get("max_iterations", 2)),
                max_context_wells=int(mas_payload.get("max_context_wells", 24)),
                search_intent_policy=str(mas_payload.get("search_intent_policy", "legacy")),
            ),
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
            source_path=source_path.name,
        )
    except KeyError as exc:
        raise ValueError(f"missing scenario field: {exc}") from exc
    return scenario


def _parse_schedule(payload: Mapping[str, Any], base_dir: Path | None = None) -> ControlSchedule:
    if payload.get("source") == "model_z_schedule":
        source_path = Path(str(payload["path"]))
        if not source_path.is_absolute():
            source_path = (base_dir or Path.cwd()) / source_path
        parsed = ModelZScheduleParser().parse(source_path)
        start = date.fromisoformat(str(payload["start"]))
        months = int(payload["months"])
        missing_well_mode = str(payload.get("missing_well_mode", "error"))
        return _materialize_schedule_window(
            parsed.schedule,
            tuple(item.well_id for item in parsed.locations),
            start,
            months,
            str(payload.get("name", "model-z-demo-baseline")),
            missing_well_mode=missing_well_mode,
        )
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


def _parse_field_state(
    payload: Mapping[str, Any],
    baseline_schedule: ControlSchedule | None = None,
    base_dir: Path | None = None,
) -> FieldState:
    if payload.get("source") == "csv":
        csv_path = Path(str(payload["path"]))
        metadata_path = payload.get("metadata_path")
        if not csv_path.is_absolute():
            csv_path = (base_dir or Path.cwd()) / csv_path
        if metadata_path is not None:
            metadata_path = Path(str(metadata_path))
            if not metadata_path.is_absolute():
                metadata_path = (base_dir or Path.cwd()) / metadata_path
        expected_well_ids = baseline_schedule.well_ids if baseline_schedule is not None else None
        return load_initial_state_csv(
            csv_path,
            metadata_path=metadata_path,
            expected_well_ids=expected_well_ids,
        )
    if payload.get("source") == "schedule_modes":
        if baseline_schedule is None or not baseline_schedule.steps:
            raise ValueError("schedule_modes initial state requires a non-empty baseline schedule")
        requested_date = date.fromisoformat(str(payload.get("date", baseline_schedule.steps[0].date)))
        controls = {item.well_id: item for item in baseline_schedule.steps[0].controls}
        if requested_date != baseline_schedule.steps[0].date:
            raise ValueError("schedule_modes initial state date must equal baseline schedule start")
        wells = tuple(WellState(well_id, control.mode) for well_id, control in sorted(controls.items()))
        return FieldState(
            requested_date,
            wells,
            _state_metadata(
                requested_date,
                wells,
                source="schedule_modes",
                fidelity="demo_default",
                dynamic_values_available=False,
            ),
        )
    state_date = date.fromisoformat(str(payload["date"]))
    wells = tuple(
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
        )
    return FieldState(
        state_date,
        wells,
        _state_metadata(
            state_date,
            wells,
            source=str(payload.get("source", "scenario_inline")),
            fidelity=str(payload.get("fidelity", "provided")),
            dynamic_values_available=bool(payload.get("dynamic_values_available", bool(wells))),
            feature_schema_version=str(payload.get("feature_schema_version", "domain.well-state.v1")),
        ),
    )


def _state_metadata(
    state_date: date,
    wells: tuple[WellState, ...],
    *,
    source: str,
    fidelity: str,
    dynamic_values_available: bool,
    feature_schema_version: str = "domain.well-state.v1",
) -> dict[str, Any]:
    values = [
        {
            "well_id": well.well_id,
            "mode": well.mode.value,
            "wlpr": well.wlpr,
            "womr": well.womr,
            "wwir": well.wwir,
            "bhp": well.bhp,
            "thp": well.thp,
        }
        for well in wells
    ]
    canonical = json.dumps(values, sort_keys=True, separators=(",", ":"))
    return {
        "state_contract_version": "aios.track2.initial-state.v1",
        "date": state_date.isoformat(),
        "source": source,
        "fidelity": fidelity,
        "dynamic_values_available": dynamic_values_available,
        "feature_schema_version": feature_schema_version,
        "well_ordering": "well_id_ascending",
        "well_ordering_hash": hashlib.sha256(",".join(well.well_id for well in wells).encode()).hexdigest(),
        "state_hash": hashlib.sha256(canonical.encode()).hexdigest(),
        "units": {
            "wlpr": "m3/day",
            "womr": "organizer-compatible oil-rate unit",
            "wwir": "m3/day",
            "bhp": "provider-declared pressure unit",
            "thp": "provider-declared pressure unit",
        },
    }


def _parse_provider_settings(payload: Mapping[str, Any], base_dir: Path) -> dict[str, Any]:
    settings = payload.get("settings", {})
    if not isinstance(settings, Mapping):
        raise ValueError("provider.settings must be an object")
    result = dict(settings)
    if str(payload.get("type")) in {
        "team_surrogate",
        "surrogate",
        "team_surrogate_challenger",
        "challenger_surrogate",
        "team_surrogate_ensemble",
        "ensemble_surrogate",
        "aggressive_ensemble",
    }:
        artifact_path = result.get("artifact_path")
        if artifact_path is not None:
            path = Path(str(artifact_path))
            result["artifact_path"] = str((base_dir / path).resolve() if not path.is_absolute() else path.resolve())
        artifact_root = result.get("artifact_root")
        if artifact_root is not None:
            path = Path(str(artifact_root))
            result["artifact_root"] = str((base_dir / path).resolve() if not path.is_absolute() else path.resolve())
        artifact_paths = result.get("artifact_paths")
        if artifact_paths is not None:
            if not isinstance(artifact_paths, (list, tuple)):
                raise ValueError("provider.settings.artifact_paths must be a list")
            resolved_paths = []
            for value in artifact_paths:
                path = Path(str(value))
                resolved_paths.append(str((base_dir / path).resolve() if not path.is_absolute() else path.resolve()))
            result["artifact_paths"] = resolved_paths
    return result


def _materialize_schedule_window(
    source: ControlSchedule,
    source_well_ids: tuple[str, ...],
    start: date,
    months: int,
    name: str,
    *,
    missing_well_mode: str = "error",
) -> ControlSchedule:
    if months < 1:
        raise ValueError("baseline source months must be positive")
    well_ids = tuple(sorted(set(source_well_ids) or set(source.well_ids)))
    if not well_ids:
        raise ValueError("baseline source contains no wells")
    if missing_well_mode not in {"error", "shut"}:
        raise ValueError("baseline source missing_well_mode must be error or shut")
    latest: dict[str, WellControl] = {}
    source_index = 0
    ordered_steps = tuple(sorted(source.steps, key=lambda item: item.date))
    result: list[ScheduleStep] = []
    for offset in range(months):
        target_date = _add_months(start, offset)
        while source_index < len(ordered_steps) and ordered_steps[source_index].date <= target_date:
            latest.update({control.well_id: control for control in ordered_steps[source_index].controls})
            source_index += 1
        missing = set(well_ids) - set(latest)
        if missing:
            if missing_well_mode != "shut":
                raise ValueError(f"baseline source has no control history for wells: {sorted(missing)}")
            latest.update({well_id: WellControl(well_id, WellMode.SHUT) for well_id in sorted(missing)})
        result.append(ScheduleStep(target_date, tuple(latest[well_id] for well_id in well_ids)))
    return ControlSchedule(tuple(result), name=name, provenance=source.provenance)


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


def _parse_economic_config(payload: object, base_dir: Path) -> ChddRuntimeConfig:
    if not payload:
        return ChddRuntimeConfig()
    if not isinstance(payload, Mapping):
        raise ValueError("economic must be an object")
    assumptions = payload.get("assumptions", {})
    if not isinstance(assumptions, Mapping):
        raise ValueError("economic.assumptions must be an object")
    pumps_payload = payload.get("pumps", [])
    if not isinstance(pumps_payload, list) or any(not isinstance(item, Mapping) for item in pumps_payload):
        raise ValueError("economic.pumps must be a list of objects")
    norms_value = payload.get("norms_path")
    norms_path = None
    if norms_value is not None:
        norms_path = Path(str(norms_value))
        if not norms_path.is_absolute():
            norms_path = (base_dir / norms_path).resolve()
    return ChddRuntimeConfig(
        calculation_start_date=payload.get("calculation_start_date"),
        assumptions=dict(assumptions),
        pumps=tuple(dict(item) for item in pumps_payload),
        norms_path=norms_path,
    )


def _add_months(value: date, months: int) -> date:
    month_index = value.year * 12 + value.month - 1 + months
    year, month_zero = divmod(month_index, 12)
    month = month_zero + 1
    return date(year, month, min(value.day, monthrange(year, month)[1]))
