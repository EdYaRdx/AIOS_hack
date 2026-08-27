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

    def __post_init__(self) -> None:
        if not self.scenario_id.strip():
            raise ValueError("scenario_id must not be blank")
        if self.objective != "maximize_official_chdd_subject_to_constraints":
            raise ValueError("unsupported objective for Phase 1")

    @property
    def effective_run_id(self) -> str:
        return self.run_id or self.scenario_id


def load_optimization_scenario(path: str | Path) -> OptimizationScenario:
    payload = load_json_config(path)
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
            ),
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
