from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from aios_track2.constraints import ConstraintStatus
from aios_track2.domain import Candidate, WellMode


@dataclass(frozen=True, slots=True)
class DecisionExplanation:
    schema_version: str
    scenario_id: str
    provider: str
    fidelity: str
    artifact_id: str | None
    baseline_npv_m: float | None
    selected_npv_m: float | None
    delta_npv_m: float | None
    planner_recommendations: Mapping[str, Any]
    coordinator_strategy: Mapping[str, Any]
    effective_search_scope: Mapping[str, Any]
    fallback_used: bool
    candidate_counts: Mapping[str, Any]
    selected_changes: tuple[Mapping[str, Any], ...]
    constraint_status: Mapping[str, Any]
    unknown_constraints: tuple[str, ...]
    validation_status: str
    notes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "scenario_id": self.scenario_id,
            "provider": self.provider,
            "fidelity": self.fidelity,
            "artifact_id": self.artifact_id,
            "baseline_npv_m": self.baseline_npv_m,
            "selected_npv_m": self.selected_npv_m,
            "delta_npv_m": self.delta_npv_m,
            "planner_recommendations": dict(self.planner_recommendations),
            "coordinator_strategy": dict(self.coordinator_strategy),
            "effective_search_scope": dict(self.effective_search_scope),
            "fallback_used": self.fallback_used,
            "candidate_counts": dict(self.candidate_counts),
            "selected_changes": list(self.selected_changes),
            "constraint_status": dict(self.constraint_status),
            "unknown_constraints": list(self.unknown_constraints),
            "validation_status": self.validation_status,
            "notes": list(self.notes),
        }


def build_decision_explanation(
    scenario: Any,
    baseline: Any,
    selected: Any,
    provider_status: Mapping[str, Any],
    search_plan: Mapping[str, Any],
    diagnostics: Mapping[str, Any],
    *,
    mas_decision: Mapping[str, Any] | None = None,
) -> DecisionExplanation:
    provider_metadata = provider_status.get("artifact", {})
    if not isinstance(provider_metadata, Mapping):
        provider_metadata = {}
    planner_recommendations: dict[str, Any] = {}
    coordinator_strategy: dict[str, Any] = {}
    if isinstance(mas_decision, Mapping):
        for role in ("production_intent", "injection_intent"):
            if mas_decision.get(role) is not None:
                planner_recommendations[role] = mas_decision[role]
        for key in ("rationale", "accepted", "needs_optimization", "selected_regions", "selected_wells", "reason_codes", "confidence"):
            if key in mas_decision:
                coordinator_strategy[key] = mas_decision[key]
    if not planner_recommendations:
        planner_recommendations["mode"] = "offline_deterministic"
    selected_changes = _candidate_changes(baseline.candidate, selected.candidate)
    constraint_report = selected.constraint_report
    status = "validation_ready" if selected.validation_ready else "development_only"
    return DecisionExplanation(
        "aios.track2.decision-explanation.v1",
        scenario.scenario_id,
        str(provider_status.get("name", "unknown")),
        str(provider_metadata.get("fidelity", provider_status.get("provenance", "unknown"))),
        provider_metadata.get("artifact_id"),
        baseline.predicted_chdd_m,
        selected.predicted_chdd_m,
        (
            selected.predicted_chdd_m - baseline.predicted_chdd_m
            if selected.predicted_chdd_m is not None and baseline.predicted_chdd_m is not None
            else None
        ),
        planner_recommendations,
        coordinator_strategy,
        {
            "target_regions": list(search_plan.get("target_regions", ())),
            "candidate_wells": list(search_plan.get("candidate_wells", ())),
            "start_date": search_plan.get("start_date"),
            "window_months": search_plan.get("window_months"),
            "allowed_events": list(search_plan.get("allowed_events", ())),
        },
        bool(diagnostics.get("search_plan_fallback_used", False)),
        {
            key: diagnostics.get(key, 0)
            for key in (
                "generated_candidates",
                "deduplicated_candidates",
                "rejected_by_constraints",
                "sent_to_provider",
                "trajectory_rejected",
                "chdd_evaluated",
                "scored",
            )
        },
        selected_changes,
        {
            str(key): value.value if isinstance(value, ConstraintStatus) else str(value)
            for key, value in constraint_report.constraint_status.items()
        },
        tuple(constraint_report.unknown_constraints),
        status,
        (
            ("Provider output is provisional and not high-fidelity verified.",)
            if provider_status.get("provenance") != "verified_high_fidelity"
            else ()
        ),
    )


def build_scenario_inspector(
    scenario: Any,
    *,
    provider_status: Mapping[str, Any] | None = None,
    search_profile: str | None = None,
) -> dict[str, Any]:
    config = scenario.constraints
    known: dict[str, Any] = {}
    for name in (
        "max_producer_liquid_rate",
        "max_injection_rate",
        "max_rate_change",
        "bhp_min",
        "bhp_max",
        "thp_min",
        "thp_max",
        "field_production_cap",
        "field_injection_cap",
    ):
        value = getattr(config, name)
        if value is not None:
            known[name] = value
    unknown = [name for name in config.required_unknown_constraints if getattr(config, name, None) is None]
    not_applicable = [name for name in ("bhp_range", "thp_range", "field_production_cap", "field_injection_cap") if name not in known and name not in unknown]
    artifact = provider_status.get("artifact", {}) if provider_status else {}
    provider_type = scenario.provider.type
    initial_state_metadata = getattr(scenario.initial_state, "metadata", {})
    if not isinstance(initial_state_metadata, Mapping):
        initial_state_metadata = {}
    predicted_status = (
        "predicted_unverified_by_model_z"
        if provider_type in {
            "team_surrogate",
            "team_surrogate_challenger",
            "team_surrogate_ensemble",
        }
        else "development_only"
    )
    return {
        "schema_version": "aios.track2.scenario-inspector.v1",
        "scenario_id": scenario.scenario_id,
        "source": scenario.source_path or "runtime_object",
        "well_count": len(scenario.baseline_schedule.well_ids),
        "optimization_horizon": {"start": scenario.optimization_horizon.start.isoformat(), "months": scenario.optimization_horizon.months, "end": scenario.optimization_horizon.end.isoformat()},
        "evaluation_horizon": {"start": scenario.evaluation_horizon.start.isoformat(), "months": scenario.evaluation_horizon.months, "end": scenario.evaluation_horizon.end.isoformat()},
        "provider": scenario.provider.type,
        "artifact_id": artifact.get("artifact_id") or initial_state_metadata.get("artifact_id"),
        "provider_fidelity": artifact.get(
            "fidelity",
            "provisional_pretrain"
            if provider_type in {"team_surrogate", "team_surrogate_challenger", "team_surrogate_ensemble"}
            else "unknown",
        ),
        "economic_authority": "OfficialChddAdapter/Official CHDD",
        "economic_value_status": predicted_status,
        "predicted_chdd": {"label": "Predicted CHDD", "value": None, "status": predicted_status},
        "economic_contract": {
            "predicted_label": "PREDICTED_SURROGATE",
            "physical_label": "STRICT_OPM_REPLAY",
            "reference_label": "ORGANIZER_REFERENCE",
            "predicted_basis": "Official CHDD applied to provider trajectory",
            "physical_reference_is_claim": False,
        },
        "physical_strict_opm_reference": {
            "chdd_m": 11773.948156824054,
            "confirmed_uplift_percent": 0.0,
            "fidelity": "provisional_strict_opm",
            "high_fidelity_verified": False,
        },
        "mas_mode": scenario.mas.mode,
        "search_profile": search_profile or scenario.optimizer.search_profile.value,
        "seed": scenario.optimizer.seed,
        "budget": scenario.optimizer.total_evaluation_budget,
        "constraints": {"known": known, "unknown": unknown, "not_applicable": not_applicable},
        "initial_state": dict(scenario.initial_state.metadata),
    }


def _candidate_changes(before: Candidate, after: Candidate) -> tuple[Mapping[str, Any], ...]:
    before_map = {(step.date.isoformat(), control.well_id): control for step in before.schedule.steps for control in step.controls}
    after_map = {(step.date.isoformat(), control.well_id): control for step in after.schedule.steps for control in step.controls}
    changes: list[Mapping[str, Any]] = []
    for key in sorted(set(before_map) | set(after_map)):
        old = before_map.get(key)
        new = after_map.get(key)
        if old is None or new is None or (old.mode is new.mode and old.target_rate == new.target_rate):
            continue
        changes.append(
            {
                "date": key[0],
                "well_id": key[1],
                "before_mode": old.mode.value if old else None,
                "after_mode": new.mode.value if new else None,
                "before_rate": float(old.target_rate) if old else None,
                "after_rate": float(new.target_rate) if new else None,
            }
        )
    return tuple(changes)
