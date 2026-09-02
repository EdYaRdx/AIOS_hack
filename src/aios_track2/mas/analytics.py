from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from aios_track2.domain import WellMode
from aios_track2.optimization import (
    CandidateEvaluation,
    DEFAULT_HISTORICAL_SEARCH_PRIORS,
    DEFAULT_INJECTOR_PRIOR,
    DEFAULT_PRODUCER_PRIOR,
    DEFAULT_RATE_TRUST_REGION,
)
from aios_track2.simulator import SimulatorStatus

from .intents import to_jsonable
from aios_track2.runtime.regions import RegionMap, resolve_region_map
from aios_track2.runtime.scenario import OptimizationScenario


@dataclass(frozen=True, slots=True)
class ProviderStatusSummary:
    available: bool
    authoritative: bool
    provenance: str
    detail: str
    blocker_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True, slots=True)
class FieldSummary:
    scenario_id: str
    schedule_steps: int
    well_count: int
    producer_count: int
    injector_count: int
    shut_count: int
    first_date: str | None
    last_date: str | None
    region_count: int

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True, slots=True)
class RegionSummary:
    region_id: str
    well_ids: tuple[str, ...]
    producer_count: int
    injector_count: int
    shut_count: int
    total_target_rate: float
    mapping_provenance: str
    mapping_warning: str | None

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True, slots=True)
class WellSummary:
    well_id: str
    region_id: str
    mode: str
    target_rate: float
    control_mode: str
    schedule_steps: int
    mapping_provenance: str

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True, slots=True)
class SearchPriorsSummary:
    producer: Mapping[str, Any]
    injector: Mapping[str, Any]
    trust_region: Mapping[str, Any]
    evidence_policy: str = "search priors and trust regions are not hard constraints"
    search_profile: str = "normal"
    producer_delta_candidates: tuple[float, ...] = ()
    injector_delta_candidates: tuple[float, ...] = ()
    historical: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True, slots=True)
class ConstraintSummary:
    max_producer_liquid_rate: float | None
    max_injection_rate: float | None
    max_rate_change: float | None
    allow_producer_to_injector_conversion: bool
    unknowns: tuple[str, ...]
    known: tuple[str, ...] = ()
    not_applicable: tuple[str, ...] = ()
    statuses: Mapping[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True, slots=True)
class ScenarioBrief:
    scenario_id: str
    objective: str
    horizon: Mapping[str, Any]
    field_summary: FieldSummary
    region_summaries: tuple[RegionSummary, ...]
    well_role_counts: Mapping[str, int]
    search_priors: SearchPriorsSummary
    constraint_summary: ConstraintSummary
    provider_status: ProviderStatusSummary
    baseline_summary: Mapping[str, Any] | None
    unknowns_limitations: tuple[str, ...]

    @property
    def facts(self) -> Mapping[str, Any]:
        return {"scenario_id": self.scenario_id, "objective": self.objective, "horizon": self.horizon}

    @property
    def field_counts(self) -> FieldSummary:
        return self.field_summary

    @property
    def region_counts(self) -> tuple[RegionSummary, ...]:
        return self.region_summaries

    @property
    def well_counts(self) -> Mapping[str, int]:
        return self.well_role_counts

    @property
    def priors(self) -> SearchPriorsSummary:
        return self.search_priors

    @property
    def constraints(self) -> ConstraintSummary:
        return self.constraint_summary

    @property
    def unknowns(self) -> tuple[str, ...]:
        return self.unknowns_limitations

    def to_dict(self) -> dict[str, Any]:
        payload = to_jsonable(self)
        payload["facts"] = {
            "scenario_id": self.scenario_id,
            "objective": self.objective,
            "horizon": self.horizon,
        }
        payload["field_counts"] = self.field_summary.to_dict()
        payload["region_counts"] = [item.to_dict() for item in self.region_summaries]
        payload["well_counts"] = dict(self.well_role_counts)
        payload["priors"] = self.search_priors.to_dict()
        payload["constraints"] = self.constraint_summary.to_dict()
        payload["unknowns"] = list(self.unknowns_limitations)
        return payload


def _prior_summary(prior: Any) -> dict[str, Any]:
    return {
        "mode": prior.mode.value,
        "typical": {"min": prior.typical_min, "max": prior.typical_max},
        "supported": {"min": prior.supported_min, "max": prior.supported_max},
        "aggressive": {"min": prior.aggressive_min, "max": prior.aggressive_max},
        "source": prior.source,
        "policy": prior.kind.value,
    }


class ScenarioAnalytics:
    """Read-only deterministic analytics for a future agent or UI transport."""

    def __init__(
        self,
        scenario: OptimizationScenario,
        provider_status: SimulatorStatus | ProviderStatusSummary,
        *,
        region_map: RegionMap | None = None,
        baseline_evaluation: CandidateEvaluation | Mapping[str, Any] | None = None,
    ) -> None:
        self.scenario = scenario
        self.region_map = region_map or resolve_region_map(scenario)
        self.baseline_evaluation = baseline_evaluation
        self.provider_status = (
            provider_status
            if isinstance(provider_status, ProviderStatusSummary)
            else ProviderStatusSummary(
                provider_status.available,
                provider_status.authoritative,
                provider_status.provenance.value,
                provider_status.detail,
                provider_status.blocker_id,
            )
        )

    def get_scenario_brief(self) -> ScenarioBrief:
        return ScenarioBrief(
            self.scenario.scenario_id,
            self.scenario.objective,
            {"start": self.scenario.horizon.start.isoformat(), "months": self.scenario.horizon.months},
            self.get_field_summary(),
            self.get_region_summaries(),
            self._role_counts(),
            self.get_search_priors(),
            self.get_constraint_summary(),
            self.get_provider_status(),
            self._baseline_summary(),
            tuple(
                item
                for item in (
                    self.region_map.warning,
                    "Provider trajectories are not high-fidelity verified unless explicitly marked.",
                    "Research observations are future search priors, not hard constraints.",
                )
                if item
            ),
        )

    def get_field_summary(self) -> FieldSummary:
        controls = self._current_controls()
        return FieldSummary(
            self.scenario.scenario_id,
            len(self.scenario.baseline_schedule.steps),
            len(self.scenario.baseline_schedule.well_ids),
            sum(control.mode is WellMode.PRODUCER for control in controls),
            sum(control.mode is WellMode.INJECTOR for control in controls),
            sum(control.mode is WellMode.SHUT for control in controls),
            self.scenario.baseline_schedule.steps[0].date.isoformat() if self.scenario.baseline_schedule.steps else None,
            self.scenario.baseline_schedule.steps[-1].date.isoformat() if self.scenario.baseline_schedule.steps else None,
            len(self.region_map.region_ids),
        )

    def get_region_summaries(self) -> tuple[RegionSummary, ...]:
        return tuple(self._region_summary(region_id) for region_id in self.region_map.region_ids)

    def get_region_summary(self, region_id: str) -> RegionSummary:
        if region_id not in self.region_map.region_ids:
            raise KeyError(f"unknown region: {region_id}")
        return self._region_summary(region_id)

    def get_well_summary(self, well_id: str) -> WellSummary:
        for control in self._current_controls():
            if control.well_id == well_id:
                return WellSummary(
                    well_id,
                    self.region_map.mapping.get(well_id, "field"),
                    control.mode.value,
                    control.target_rate,
                    control.control_mode,
                    sum(well_id in {item.well_id for item in step.controls} for step in self.scenario.baseline_schedule.steps),
                    self.region_map.provenance,
                )
        raise KeyError(f"unknown well: {well_id}")

    def get_search_priors(self) -> SearchPriorsSummary:
        return SearchPriorsSummary(
            _prior_summary(DEFAULT_PRODUCER_PRIOR),
            _prior_summary(DEFAULT_INJECTOR_PRIOR),
            {"max_delta": DEFAULT_RATE_TRUST_REGION.max_delta, "source": DEFAULT_RATE_TRUST_REGION.source, "policy": DEFAULT_RATE_TRUST_REGION.kind.value},
            search_profile=self.scenario.optimizer.search_profile.value,
            producer_delta_candidates=self.scenario.optimizer.resolved_delta_candidates(WellMode.PRODUCER),
            injector_delta_candidates=self.scenario.optimizer.resolved_delta_candidates(WellMode.INJECTOR),
            historical=DEFAULT_HISTORICAL_SEARCH_PRIORS.summary(),
        )

    def get_constraint_summary(self) -> ConstraintSummary:
        config = self.scenario.constraints
        unknowns = tuple(
            name
            for name in config.required_unknown_constraints
            if (
                name == "max_producer_liquid_rate" and config.max_producer_liquid_rate is None
            )
            or (name == "max_injection_rate" and config.max_injection_rate is None)
        )
        known = tuple(
            name
            for name, value in (
                ("max_producer_liquid_rate", config.max_producer_liquid_rate),
                ("max_injection_rate", config.max_injection_rate),
                ("max_rate_change", config.max_rate_change),
                ("bhp_range", config.bhp_min or config.bhp_max),
                ("thp_range", config.thp_min or config.thp_max),
                ("field_production_cap", config.field_production_cap),
                ("field_injection_cap", config.field_injection_cap),
            )
            if value is not None
        )
        not_applicable = tuple(
            name
            for name in (
                "max_producer_liquid_rate",
                "max_injection_rate",
                "max_rate_change",
                "bhp_range",
                "thp_range",
                "field_production_cap",
                "field_injection_cap",
            )
            if name not in known and name not in unknowns
        )
        return ConstraintSummary(
            config.max_producer_liquid_rate,
            config.max_injection_rate,
            config.max_rate_change,
            config.allow_producer_to_injector_conversion,
            unknowns,
            known,
            not_applicable,
            {name: "known" for name in known} | {name: "unknown" for name in unknowns} | {name: "not_applicable" for name in not_applicable},
        )

    def get_provider_status(self) -> ProviderStatusSummary:
        return self.provider_status

    def _current_controls(self) -> tuple[Any, ...]:
        return self.scenario.baseline_schedule.steps[0].controls if self.scenario.baseline_schedule.steps else ()

    def _role_counts(self) -> dict[str, int]:
        controls = self._current_controls()
        return {
            "producer": sum(control.mode is WellMode.PRODUCER for control in controls),
            "injector": sum(control.mode is WellMode.INJECTOR for control in controls),
            "shut": sum(control.mode is WellMode.SHUT for control in controls),
        }

    def _region_summary(self, region_id: str) -> RegionSummary:
        controls = tuple(
            control for control in self._current_controls() if self.region_map.mapping.get(control.well_id, "field") == region_id
        )
        return RegionSummary(
            region_id,
            tuple(sorted(control.well_id for control in controls)),
            sum(control.mode is WellMode.PRODUCER for control in controls),
            sum(control.mode is WellMode.INJECTOR for control in controls),
            sum(control.mode is WellMode.SHUT for control in controls),
            sum(control.target_rate for control in controls),
            self.region_map.provenance,
            self.region_map.warning,
        )

    def _baseline_summary(self) -> dict[str, Any] | None:
        if self.baseline_evaluation is None:
            return None
        if isinstance(self.baseline_evaluation, Mapping):
            return dict(self.baseline_evaluation)
        return {
            "candidate_id": self.baseline_evaluation.candidate.candidate_id,
            "status": self.baseline_evaluation.status.value,
            "chdd_m": self.baseline_evaluation.predicted_chdd_m,
            "economic_value_status": self.baseline_evaluation.economic_value_status,
        }
