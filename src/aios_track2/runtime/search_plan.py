from __future__ import annotations

from calendar import monthrange
from datetime import date
from typing import Iterable

from aios_track2.mas.intents import ConstraintReview, InjectionSearchIntent, ProductionSearchIntent
from aios_track2.optimization import SearchEventType, SearchPlan

from .regions import RegionMap, resolve_region_map
from .scenario import OptimizationScenario


def add_months(value: date, months: int) -> date:
    month_index = value.year * 12 + value.month - 1 + months
    year, month_zero = divmod(month_index, 12)
    month = month_zero + 1
    return date(year, month, min(value.day, monthrange(year, month)[1]))


class SearchPlanCompiler:
    """Compile bounded MAS intent vocabulary into a deterministic SearchPlan."""

    _supported_events = frozenset(SearchEventType)

    def compile(
        self,
        scenario: OptimizationScenario,
        *,
        production_intent: ProductionSearchIntent | None = None,
        injection_intent: InjectionSearchIntent | None = None,
        constraint_review: ConstraintReview | None = None,
        region_map: RegionMap | None = None,
    ) -> SearchPlan:
        review = constraint_review or ConstraintReview()
        if not review.approved:
            raise ValueError("constraint review does not approve a search plan")
        resolved = region_map or resolve_region_map(scenario)
        known_wells = set(scenario.baseline_schedule.well_ids)
        known_regions = set(resolved.region_ids) | {"field"}
        intents = tuple(item for item in (production_intent, injection_intent) if item is not None)

        for intent in intents:
            unknown_wells = (set(intent.candidate_wells) | set(intent.priority)) - known_wells
            if unknown_wells:
                raise ValueError(f"search intent contains unknown wells: {sorted(unknown_wells)}")
            unknown_regions = set(intent.target_regions) - known_regions
            if unknown_regions:
                raise ValueError(f"search intent contains unknown regions: {sorted(unknown_regions)}")

        start, window = self._compile_window(scenario, intents)
        allowed_events = self._compile_events(scenario, production_intent, injection_intent, review)
        producer_events, injector_events = self._compile_role_events(
            scenario, production_intent, injection_intent, review, allowed_events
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
        intent_sources = "+".join(type(item).__name__ for item in intents) or "scenario_defaults"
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
            provenance=(
                "search_plan_compiler:v1;"
                f"scenario={scenario.scenario_id};regions={resolved.provenance};sources={intent_sources}"
            ),
        )

    def _compile_events(
        self,
        scenario: OptimizationScenario,
        production: ProductionSearchIntent | None,
        injection: InjectionSearchIntent | None,
        review: ConstraintReview,
    ) -> set[SearchEventType]:
        if production is None and injection is None:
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
            if production is not None:
                events.update(
                    set(production.allowed_events)
                    & {
                        SearchEventType.STOP,
                        SearchEventType.RATE_PLATEAU_CHANGE,
                        SearchEventType.PRODUCER_REGIONAL_SCALE,
                        SearchEventType.PRODUCER_TO_INJECTOR,
                    }
                )
            if injection is not None:
                events.update(
                    set(injection.allowed_events)
                    & {
                        SearchEventType.STOP,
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
        production: ProductionSearchIntent | None,
        injection: InjectionSearchIntent | None,
        review: ConstraintReview,
        allowed_events: set[SearchEventType],
    ) -> tuple[tuple[SearchEventType, ...], tuple[SearchEventType, ...]]:
        if production is None and injection is None:
            scoped = tuple(sorted(allowed_events, key=lambda item: item.value))
            return scoped, scoped
        producer_events = (
            set(production.allowed_events)
            & {
                SearchEventType.START,
                SearchEventType.STOP,
                SearchEventType.RATE_PLATEAU_CHANGE,
                SearchEventType.PRODUCER_REGIONAL_SCALE,
                SearchEventType.PRODUCER_TO_INJECTOR,
            }
            if production is not None
            else set()
        )
        injector_events = (
            set(injection.allowed_events)
            & {
                SearchEventType.START,
                SearchEventType.STOP,
                SearchEventType.RATE_PLATEAU_CHANGE,
                SearchEventType.INJECTOR_REGIONAL_SCALE,
            }
            if injection is not None
            else set()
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
    constraint_review: ConstraintReview | None = None,
) -> SearchPlan:
    return SearchPlanCompiler().compile(
        scenario,
        production_intent=production_intent,
        injection_intent=injection_intent,
        constraint_review=constraint_review,
    )
