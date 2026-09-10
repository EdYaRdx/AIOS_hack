from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass, replace
from datetime import date
import math
from typing import Any

from aios_track2.mas.intents import ConstraintReview, InjectionSearchIntent, ProductionSearchIntent
from aios_track2.domain import WellMode
from aios_track2.optimization import DEFAULT_HISTORICAL_SEARCH_PRIORS, SearchEventType, SearchPlan

from .regions import RegionMap, resolve_region_map
from .scenario import OptimizationScenario


def add_months(value: date, months: int) -> date:
    month_index = value.year * 12 + value.month - 1 + months
    year, month_zero = divmod(month_index, 12)
    month = month_zero + 1
    return date(year, month, min(value.day, monthrange(year, month)[1]))


@dataclass(frozen=True, slots=True)
class SearchPlanExecutabilityResult:
    """Typed result for the distinction between valid and runnable plans."""

    executable: bool
    executable_families: tuple[str, ...]
    non_executable_families: tuple[str, ...]
    reasons: tuple[str, ...]
    effective_candidate_wells: tuple[str, ...]
    producer_wells: tuple[str, ...]
    injector_wells: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "executable": self.executable,
            "executable_families": list(self.executable_families),
            "non_executable_families": list(self.non_executable_families),
            "reasons": list(self.reasons),
            "effective_candidate_wells": list(self.effective_candidate_wells),
            "producer_wells": list(self.producer_wells),
            "injector_wells": list(self.injector_wells),
        }


@dataclass(frozen=True, slots=True)
class SearchPlanResolution:
    original_plan: SearchPlan
    effective_plan: SearchPlan
    initial: SearchPlanExecutabilityResult
    effective: SearchPlanExecutabilityResult
    fallback_used: bool
    fallback_reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "fallback_used": self.fallback_used,
            "fallback_reason": self.fallback_reason,
            "initial": self.initial.to_dict(),
            "effective": self.effective.to_dict(),
            "original_allowed_events": [item.value for item in self.original_plan.allowed_events],
            "effective_allowed_events": [item.value for item in self.effective_plan.allowed_events],
            "original_candidate_wells": list(self.original_plan.candidate_wells),
            "effective_candidate_wells": list(self.effective_plan.candidate_wells),
            "original_producer_allowed_events": [
                item.value for item in self.original_plan.producer_allowed_events or ()
            ],
            "effective_producer_allowed_events": [
                item.value for item in self.effective_plan.producer_allowed_events or ()
            ],
            "original_injector_allowed_events": [
                item.value for item in self.original_plan.injector_allowed_events or ()
            ],
            "effective_injector_allowed_events": [
                item.value for item in self.effective_plan.injector_allowed_events or ()
            ],
        }


@dataclass(frozen=True, slots=True)
class IntentValidationResult:
    intents: tuple[ProductionSearchIntent | InjectionSearchIntent, ...]
    status: str
    repairs: tuple[str, ...] = ()
    issues: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "repairs": list(self.repairs),
            "issues": list(self.issues),
            "intent_count": len(self.intents),
        }


def validate_search_intents(
    scenario: OptimizationScenario,
    intents: tuple[ProductionSearchIntent | InjectionSearchIntent, ...],
    *,
    region_map: RegionMap,
    allow_horizon_clamp: bool = False,
) -> IntentValidationResult:
    """Validate MAS scope before it can become a numerical SearchPlan.

    Missing dates/events are repaired to the existing scenario contract and
    recorded. Unknown wells, role-incompatible action families, invalid
    windows, and invalid semantic magnitude values fail closed. Numerical rate
    bounds remain owned by BeamSearchConfig and ConstraintEngine.
    """
    horizon_start = scenario.optimization_horizon.start
    horizon_end = add_months(horizon_start, scenario.optimization_horizon.months)
    known_wells = set(scenario.baseline_schedule.well_ids)
    known_regions = set(region_map.region_ids) | {"field"}
    repairs: list[str] = []
    issues: list[str] = []
    normalized: list[ProductionSearchIntent | InjectionSearchIntent] = []
    if not intents:
        return IntentValidationResult((), "not_applicable")
    allowed_magnitudes = {"small", "moderate", "large", "wide", "conservative", "aggressive"}
    direction_aliases = {
        "up": "increase",
        "down": "decrease",
        "maximize": "increase",
        "minimize": "decrease",
        "maintain": "hold",
        "stable": "hold",
        "no_change": "hold",
        "unchanged": "hold",
        "maintain_rate": "hold",
        "raise": "increase",
        "lower": "decrease",
        "boost": "increase",
        "reduce": "decrease",
        "increase_producer_liquid_rate": "increase",
        "decrease_producer_liquid_rate": "decrease",
        "increase_injection_rate": "increase",
        "decrease_injection_rate": "decrease",
        "increase_rate": "increase",
        "decrease_rate": "decrease",
        "mixed": "both",
    }
    magnitude_aliases = {
        "low": "small",
        "typical": "moderate",
        "standard": "moderate",
        "nominal": "moderate",
        "maintain": "moderate",
        "high": "large",
    }
    for index, intent in enumerate(intents):
        label = f"intent[{index}]"
        unknown_wells = (set(intent.candidate_wells) | set(intent.priority)) - known_wells
        if unknown_wells:
            issues.append(f"{label}:unknown wells={sorted(unknown_wells)}")
        unknown_regions = set(intent.target_regions) - known_regions
        if unknown_regions:
            issues.append(f"{label}:unknown regions={sorted(unknown_regions)}")
        direction = direction_aliases.get(intent.direction, intent.direction)
        magnitude_class = magnitude_aliases.get(intent.magnitude_class, intent.magnitude_class)
        if direction != intent.direction:
            repairs.append(f"{label}:direction_alias_normalized:{intent.direction}->{direction}")
        if magnitude_class != intent.magnitude_class:
            repairs.append(f"{label}:magnitude_alias_normalized:{intent.magnitude_class}->{magnitude_class}")
        if direction not in {"increase", "decrease", "hold", "both"}:
            issues.append(f"{label}:unsupported_direction={intent.direction!r}")
        if magnitude_class not in allowed_magnitudes:
            issues.append(f"{label}:unsupported_magnitude_class={intent.magnitude_class!r}")
        if any(not math.isfinite(float(value)) for value in intent.priority.values()):
            issues.append(f"{label}:non_finite_priority")
        start = intent.start_date or horizon_start
        months = intent.window_months or scenario.optimization_horizon.months
        if start < horizon_start or start >= horizon_end:
            issues.append(f"{label}:start_date must fall inside scenario horizon")
        elif add_months(start, months) > horizon_end:
            if allow_horizon_clamp:
                months = (horizon_end.year - start.year) * 12 + horizon_end.month - start.month
                repairs.append(f"{label}:window_clamped_to_scenario_horizon:{months}_months")
            else:
                issues.append(f"{label}:time window exceeds scenario horizon")
        allowed = tuple(intent.allowed_events)
        if not allowed:
            allowed = type(intent)().allowed_events
            repairs.append(f"{label}:empty_action_family_repaired_to_role_defaults")
        if isinstance(intent, ProductionSearchIntent):
            role_events = {
                SearchEventType.STOP,
                SearchEventType.START,
                SearchEventType.RATE_PLATEAU_CHANGE,
                SearchEventType.PRODUCER_REGIONAL_SCALE,
                SearchEventType.PRODUCER_TO_INJECTOR,
            }
        else:
            role_events = {
                SearchEventType.STOP,
                SearchEventType.START,
                SearchEventType.RATE_PLATEAU_CHANGE,
                SearchEventType.INJECTOR_REGIONAL_SCALE,
            }
        invalid_events = set(allowed) - role_events
        if invalid_events:
            issues.append(f"{label}:role_incompatible_action_families={sorted(item.value for item in invalid_events)}")
        if (
            intent.start_date is None
            or intent.window_months is None
            or not intent.allowed_events
            or direction != intent.direction
            or magnitude_class != intent.magnitude_class
            or months != intent.window_months
        ):
            normalized.append(
                replace(
                    intent,
                    start_date=start,
                    window_months=months,
                    allowed_events=allowed,
                    direction=direction,
                    magnitude_class=magnitude_class,
                )
            )
            if intent.start_date is None or intent.window_months is None:
                repairs.append(f"{label}:missing_window_bound_to_scenario_horizon")
        else:
            normalized.append(intent)
    if issues:
        raise ValueError("MAS intent validation failed: " + "; ".join(issues))
    return IntentValidationResult(
        tuple(normalized),
        "repaired" if repairs else "valid",
        tuple(repairs),
    )


def assess_search_plan_executability(
    scenario: OptimizationScenario,
    plan: SearchPlan,
) -> SearchPlanExecutabilityResult:
    """Check whether a plan can generate a supported candidate locally."""
    controls = _controls_at_search_start(scenario, plan)
    requested_wells = set(plan.candidate_wells)
    selected = tuple(
        control
        for control in controls
        if not requested_wells or control.well_id in requested_wells
    )
    producer_wells = tuple(sorted(control.well_id for control in selected if control.mode is WellMode.PRODUCER))
    injector_wells = tuple(sorted(control.well_id for control in selected if control.mode is WellMode.INJECTOR))
    mutable_wells = tuple(sorted(set(producer_wells) | set(injector_wells)))
    startable_wells = tuple(
        sorted(
            control.well_id
            for control in selected
            if control.mode is WellMode.SHUT and _previous_active_control(scenario.baseline_schedule, control.well_id, controls)
        )
    )
    executable: list[str] = []
    non_executable: list[str] = []
    reasons: list[str] = []
    allowed = set(plan.allowed_events)

    def role_events(mode: WellMode) -> set[SearchEventType]:
        scoped = plan.producer_allowed_events if mode is WellMode.PRODUCER else plan.injector_allowed_events
        return set(allowed if scoped is None else scoped)

    def mark(event: SearchEventType, can_run: bool, reason: str) -> None:
        if can_run:
            executable.append(event.value)
        else:
            non_executable.append(event.value)
            reasons.append(f"{event.value}:{reason}")

    if SearchEventType.STOP in allowed:
        mark(
            SearchEventType.STOP,
            any(
                control.mode is not WellMode.SHUT
                and SearchEventType.STOP in role_events(control.mode)
                for control in selected
            ),
            "no_mutable_role_wells",
        )
    if SearchEventType.RATE_PLATEAU_CHANGE in allowed:
        producer_deltas = plan.producer_delta_candidates or scenario.optimizer.proposal_delta_candidates(WellMode.PRODUCER)
        injector_deltas = plan.injector_delta_candidates or scenario.optimizer.proposal_delta_candidates(WellMode.INJECTOR)
        can_rate = bool(
            (producer_wells and SearchEventType.RATE_PLATEAU_CHANGE in role_events(WellMode.PRODUCER) and producer_deltas)
            or (injector_wells and SearchEventType.RATE_PLATEAU_CHANGE in role_events(WellMode.INJECTOR) and injector_deltas)
        )
        mark(SearchEventType.RATE_PLATEAU_CHANGE, can_rate, "no_mutable_candidate_wells_or_deltas")
    if SearchEventType.START in allowed:
        mark(
            SearchEventType.START,
            bool(startable_wells)
            and any(SearchEventType.START in role_events(WellMode.PRODUCER) or SearchEventType.START in role_events(WellMode.INJECTOR) for _ in startable_wells),
            "no_shut_well_with_known_previous_active_mode",
        )
    if SearchEventType.REGIONAL_SCALE in allowed:
        mark(
            SearchEventType.REGIONAL_SCALE,
            bool(scenario.optimizer.regional_factors)
            and bool(mutable_wells)
            and any(SearchEventType.REGIONAL_SCALE in role_events(control.mode) for control in selected),
            "global_factors_or_mutable_role_wells_missing",
        )
    if SearchEventType.PRODUCER_REGIONAL_SCALE in allowed:
        mark(
            SearchEventType.PRODUCER_REGIONAL_SCALE,
            bool(producer_wells)
            and SearchEventType.PRODUCER_REGIONAL_SCALE in role_events(WellMode.PRODUCER)
            and bool(plan.producer_regional_factors or scenario.optimizer.producer_regional_factors),
            "producer_role_wells_or_factors_missing",
        )
    if SearchEventType.INJECTOR_REGIONAL_SCALE in allowed:
        mark(
            SearchEventType.INJECTOR_REGIONAL_SCALE,
            bool(injector_wells)
            and SearchEventType.INJECTOR_REGIONAL_SCALE in role_events(WellMode.INJECTOR)
            and bool(plan.injector_regional_factors or scenario.optimizer.injector_regional_factors),
            "injector_role_wells_or_factors_missing",
        )
    if SearchEventType.PRODUCER_TO_INJECTOR in allowed:
        mark(
            SearchEventType.PRODUCER_TO_INJECTOR,
            bool(producer_wells) and scenario.optimizer.allow_conversion,
            "conversion_disabled_or_no_producer_wells",
        )
    unsupported = allowed - {
        SearchEventType.STOP,
        SearchEventType.RATE_PLATEAU_CHANGE,
        SearchEventType.REGIONAL_SCALE,
        SearchEventType.PRODUCER_REGIONAL_SCALE,
        SearchEventType.INJECTOR_REGIONAL_SCALE,
        SearchEventType.PRODUCER_TO_INJECTOR,
        SearchEventType.START,
    }
    for event in sorted(unsupported, key=lambda item: item.value):
        non_executable.append(event.value)
        reasons.append(f"{event.value}:unsupported_by_hierarchical_generator")
    if not mutable_wells:
        reasons.append("plan:no_mutable_wells_at_search_start")
    if plan.budget.total_evaluation_budget < 1:
        reasons.append("plan:non_positive_evaluation_budget")
    return SearchPlanExecutabilityResult(
        executable=bool(executable) and plan.budget.total_evaluation_budget > 0,
        executable_families=tuple(sorted(set(executable))),
        non_executable_families=tuple(sorted(set(non_executable))),
        reasons=tuple(dict.fromkeys(reasons)),
        effective_candidate_wells=mutable_wells,
        producer_wells=producer_wells,
        injector_wells=injector_wells,
    )


def ensure_executable_search_plan(
    scenario: OptimizationScenario,
    plan: SearchPlan,
) -> SearchPlanResolution:
    """Apply one deterministic rate fallback without another MAS call."""
    initial = assess_search_plan_executability(scenario, plan)
    if initial.executable:
        return SearchPlanResolution(plan, plan, initial, initial, False)
    fallback_wells = initial.effective_candidate_wells
    if plan.candidate_wells and fallback_wells:
        available = set(initial.effective_candidate_wells)
        fallback_wells = tuple(well_id for well_id in plan.candidate_wells if well_id in available)
        if not fallback_wells:
            fallback_wells = initial.effective_candidate_wells
    allowed = list(plan.allowed_events)
    if SearchEventType.RATE_PLATEAU_CHANGE not in allowed:
        allowed.append(SearchEventType.RATE_PLATEAU_CHANGE)

    def add_role_rate(mode: WellMode, configured: tuple[SearchEventType, ...] | None) -> tuple[SearchEventType, ...] | None:
        if configured is None:
            return None
        role_wells = initial.producer_wells if mode is WellMode.PRODUCER else initial.injector_wells
        if not role_wells:
            return configured
        values = list(configured)
        if SearchEventType.RATE_PLATEAU_CHANGE not in values:
            values.append(SearchEventType.RATE_PLATEAU_CHANGE)
        return tuple(sorted(set(values), key=lambda item: item.value))

    effective = replace(
        plan,
        candidate_wells=tuple(fallback_wells),
        allowed_events=tuple(sorted(set(allowed), key=lambda item: item.value)),
        producer_allowed_events=add_role_rate(WellMode.PRODUCER, plan.producer_allowed_events),
        injector_allowed_events=add_role_rate(WellMode.INJECTOR, plan.injector_allowed_events),
        provenance=f"{plan.provenance};deterministic_fallback=rate_plateau_change",
    )
    final = assess_search_plan_executability(scenario, effective)
    reason = ";".join(initial.reasons) or "plan_has_no_supported_executable_family"
    return SearchPlanResolution(plan, effective, initial, final, True, reason)


def _controls_at_search_start(scenario: OptimizationScenario, plan: SearchPlan) -> tuple[Any, ...]:
    if not scenario.baseline_schedule.steps:
        return ()
    start = plan.start_date or scenario.optimization_horizon.start
    step = next((item for item in scenario.baseline_schedule.steps if item.date >= start), None)
    return step.controls if step is not None else ()


def _previous_active_control(schedule: Any, well_id: str, controls: tuple[Any, ...]) -> Any | None:
    """Return a known active control immediately before the search-start step."""
    start_date = next((step.date for step in schedule.steps if step.controls == controls), None)
    if start_date is None:
        return None
    previous = None
    for step in schedule.steps:
        if step.date >= start_date:
            break
        for control in step.controls:
            if control.well_id == well_id and control.mode is not WellMode.SHUT:
                previous = control
    return previous


class SearchPlanCompiler:
    """Compile bounded MAS intent vocabulary into a deterministic SearchPlan."""

    _supported_events = frozenset(SearchEventType)

    def compile(
        self,
        scenario: OptimizationScenario,
        *,
        production_intent: ProductionSearchIntent | None = None,
        injection_intent: InjectionSearchIntent | None = None,
        additional_intents: tuple[ProductionSearchIntent | InjectionSearchIntent, ...] = (),
        constraint_review: ConstraintReview | None = None,
        region_map: RegionMap | None = None,
        allow_horizon_clamp: bool = False,
    ) -> SearchPlan:
        review = constraint_review or ConstraintReview()
        if not review.approved:
            raise ValueError("constraint review does not approve a search plan")
        resolved = region_map or resolve_region_map(scenario)
        intents = tuple(item for item in (production_intent, injection_intent) if item is not None) + tuple(additional_intents)
        intent_validation = validate_search_intents(
            scenario,
            intents,
            region_map=resolved,
            allow_horizon_clamp=allow_horizon_clamp,
        )
        intents = intent_validation.intents

        start, window = self._compile_window(scenario, intents)
        allowed_events = self._compile_events(scenario, intents, review)
        producer_events, injector_events = self._compile_role_events(
            scenario, intents, review, allowed_events
        )
        target_regions = self._compile_regions(intents, resolved)
        candidate_wells = tuple(sorted({well_id for intent in intents for well_id in intent.candidate_wells}))
        priority = self._compile_priority(intents)
        producer_factors = (
            scenario.optimizer.producer_regional_factors or scenario.optimizer.regional_factors
            if SearchEventType.PRODUCER_REGIONAL_SCALE in allowed_events
            else ()
        )
        injector_factors = (
            scenario.optimizer.injector_regional_factors or scenario.optimizer.regional_factors
            if SearchEventType.INJECTOR_REGIONAL_SCALE in allowed_events
            else ()
        )
        intent_sources = "+".join(
            f"{type(item).__name__}:{item.intent_type.value}" for item in intents
        ) or "scenario_defaults"
        return SearchPlan(
            target_regions=target_regions,
            candidate_wells=candidate_wells,
            start_date=start,
            window_months=window,
            allowed_events=tuple(sorted(allowed_events, key=lambda item: item.value)),
            budget=scenario.optimizer.to_search_budget(),
            priority=priority,
            producer_regional_factors=tuple(producer_factors),
            injector_regional_factors=tuple(injector_factors),
            producer_allowed_events=producer_events,
            injector_allowed_events=injector_events,
            search_profile=scenario.optimizer.search_profile.value,
            producer_delta_candidates=scenario.optimizer.proposal_delta_candidates(WellMode.PRODUCER),
            injector_delta_candidates=scenario.optimizer.proposal_delta_candidates(WellMode.INJECTOR),
            producer_trust_region=DEFAULT_HISTORICAL_SEARCH_PRIORS.producer_trust_region,
            injector_trust_region=DEFAULT_HISTORICAL_SEARCH_PRIORS.injector_trust_region,
            historical_priors_version="model-z-control-history.v1",
            historical_priors_source=DEFAULT_HISTORICAL_SEARCH_PRIORS.source_path,
            intent_types=tuple(item.intent_type.value for item in intents),
            exploration_intents=sum(1 for item in intents if item.exploration),
            diversity_strategy=scenario.optimizer.diversity_strategy,
            multiwell_enabled=scenario.optimizer.multiwell_enabled,
            single_candidate_share=scenario.optimizer.single_candidate_share,
            pair_candidate_share=scenario.optimizer.pair_candidate_share,
            triplet_candidate_share=scenario.optimizer.triplet_candidate_share,
            exploration_candidate_share=scenario.optimizer.exploration_candidate_share,
            coverage_floor=scenario.optimizer.coverage_floor,
            intent_validation_status=intent_validation.status,
            intent_repairs=intent_validation.repairs,
            intent_validation_issues=intent_validation.issues,
            provenance=(
                "search_plan_compiler:v1;"
                f"scenario={scenario.scenario_id};regions={resolved.provenance};sources={intent_sources}"
            ),
        )

    def _compile_events(
        self,
        scenario: OptimizationScenario,
        intents: tuple[ProductionSearchIntent | InjectionSearchIntent, ...],
        review: ConstraintReview,
    ) -> set[SearchEventType]:
        if not intents:
            events = {
                SearchEventType.STOP,
                SearchEventType.RATE_PLATEAU_CHANGE,
            }
            if scenario.optimizer.regional_factors:
                events.add(SearchEventType.REGIONAL_SCALE)
            if scenario.optimizer.producer_regional_factors:
                events.add(SearchEventType.PRODUCER_REGIONAL_SCALE)
            if scenario.optimizer.injector_regional_factors:
                events.add(SearchEventType.INJECTOR_REGIONAL_SCALE)
        else:
            events = set()
            for intent in intents:
                if isinstance(intent, ProductionSearchIntent):
                    events.update(
                        set(intent.allowed_events)
                        & {
                            SearchEventType.STOP,
                            SearchEventType.START,
                            SearchEventType.RATE_PLATEAU_CHANGE,
                            SearchEventType.PRODUCER_REGIONAL_SCALE,
                            SearchEventType.PRODUCER_TO_INJECTOR,
                        }
                    )
                else:
                    events.update(
                        set(intent.allowed_events)
                        & {
                            SearchEventType.STOP,
                            SearchEventType.START,
                            SearchEventType.RATE_PLATEAU_CHANGE,
                            SearchEventType.INJECTOR_REGIONAL_SCALE,
                        }
                    )
        events &= self._supported_events
        review_events = review.allowed_events or review.allowed_event_types
        if review_events:
            events &= set(review_events)
        if SearchEventType.PRODUCER_TO_INJECTOR in events and not (
            scenario.optimizer.allow_conversion
            and scenario.constraints.allow_producer_to_injector_conversion
        ):
            events.remove(SearchEventType.PRODUCER_TO_INJECTOR)
        return events

    def _compile_role_events(
        self,
        scenario: OptimizationScenario,
        intents: tuple[ProductionSearchIntent | InjectionSearchIntent, ...],
        review: ConstraintReview,
        allowed_events: set[SearchEventType],
    ) -> tuple[tuple[SearchEventType, ...], tuple[SearchEventType, ...]]:
        if not intents:
            scoped = tuple(sorted(allowed_events, key=lambda item: item.value))
            return scoped, scoped
        producer_events: set[SearchEventType] = set()
        injector_events: set[SearchEventType] = set()
        for intent in intents:
            if isinstance(intent, ProductionSearchIntent):
                producer_events.update(
                    set(intent.allowed_events)
                    & {
                        SearchEventType.START,
                        SearchEventType.STOP,
                        SearchEventType.RATE_PLATEAU_CHANGE,
                        SearchEventType.PRODUCER_REGIONAL_SCALE,
                        SearchEventType.PRODUCER_TO_INJECTOR,
                    }
                )
            else:
                injector_events.update(
                    set(intent.allowed_events)
                    & {
                        SearchEventType.START,
                        SearchEventType.STOP,
                        SearchEventType.RATE_PLATEAU_CHANGE,
                        SearchEventType.INJECTOR_REGIONAL_SCALE,
                    }
                )
        review_events = review.allowed_events or review.allowed_event_types
        if review_events:
            allowed_review = set(review_events)
            producer_events &= allowed_review
            injector_events &= allowed_review
        producer_events &= allowed_events
        injector_events &= allowed_events
        if not (scenario.optimizer.allow_conversion and scenario.constraints.allow_producer_to_injector_conversion):
            producer_events.discard(SearchEventType.PRODUCER_TO_INJECTOR)
        return (
            tuple(sorted(producer_events, key=lambda item: item.value)),
            tuple(sorted(injector_events, key=lambda item: item.value)),
        )

    @staticmethod
    def _compile_regions(intents: tuple[object, ...], region_map: RegionMap) -> tuple[str, ...]:
        requested = {region for intent in intents for region in intent.target_regions}
        if not requested:
            wells = {well_id for intent in intents for well_id in intent.candidate_wells}
            requested = {region_map.mapping.get(well_id, "field") for well_id in wells}
        return tuple(sorted(requested))

    @staticmethod
    def _compile_priority(intents: tuple[object, ...]) -> dict[str, float]:
        priority: dict[str, float] = {}
        for intent in intents:
            for well_id, value in sorted(intent.priority.items()):
                if well_id in priority and priority[well_id] != float(value):
                    raise ValueError(f"conflicting priorities for well {well_id!r}")
                priority[well_id] = float(value)
        return priority

    @staticmethod
    def _compile_window(scenario: OptimizationScenario, intents: tuple[object, ...]) -> tuple[date, int]:
        horizon_start = scenario.optimization_horizon.start
        horizon_end = add_months(horizon_start, scenario.optimization_horizon.months)
        for intent in intents:
            intent_start = intent.start_date or horizon_start
            intent_window = intent.window_months or scenario.optimization_horizon.months
            if intent_start < horizon_start or intent_start >= horizon_end:
                raise ValueError("search intent start_date must fall inside scenario horizon")
            if add_months(intent_start, intent_window) > horizon_end:
                raise ValueError("search intent time window exceeds scenario horizon")
        requested_starts = [intent.start_date for intent in intents if intent.start_date is not None]
        start = max(requested_starts, default=horizon_start)
        if start < horizon_start or start >= horizon_end:
            raise ValueError("search intent start_date must fall inside scenario horizon")
        end = min(
            [horizon_end]
            + [
                add_months(
                    intent.start_date or horizon_start,
                    intent.window_months or scenario.optimization_horizon.months,
                )
                for intent in intents
            ]
        )
        if end <= start:
            raise ValueError("search intent time windows do not overlap")
        months = 0
        cursor = start
        while cursor < end:
            months += 1
            cursor = add_months(cursor, 1)
        return start, min(months, scenario.optimization_horizon.months)


def compile_search_plan(
    scenario: OptimizationScenario,
    production_intent: ProductionSearchIntent | None = None,
    injection_intent: InjectionSearchIntent | None = None,
    additional_intents: tuple[ProductionSearchIntent | InjectionSearchIntent, ...] = (),
    constraint_review: ConstraintReview | None = None,
) -> SearchPlan:
    return SearchPlanCompiler().compile(
        scenario,
        production_intent=production_intent,
        injection_intent=injection_intent,
        additional_intents=additional_intents,
        constraint_review=constraint_review,
    )
