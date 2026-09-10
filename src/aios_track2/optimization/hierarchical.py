from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import combinations, count, product
from math import inf
from time import perf_counter
from typing import Mapping, Sequence

import numpy as np

from aios_track2.domain import Candidate, ControlSchedule, FieldState, ScheduleStep, WellControl, WellMode

from .differential_evolution import DifferentialEvolution
from .evaluator import CandidateEvaluator
from .models import CandidateEvaluation, EvaluationStatus
from .priors import (
    DEFAULT_HISTORICAL_SEARCH_PRIORS,
    SearchProfile,
    SearchProfileConfig,
    resolve_search_profile,
)
from .search import (
    SearchBudget,
    SearchDiagnostics,
    SearchEventType,
    SearchPlan,
    SparseSearchEvent,
    evaluator_context_fingerprint,
    schedule_fingerprint,
)


@dataclass(frozen=True, slots=True)
class BeamSearchConfig:
    beam_width: int = 4
    iterations: int = 3
    rate_step: float = 10.0
    regional_factors: tuple[float, ...] = (0.9, 1.1)
    producer_regional_factors: tuple[float, ...] = ()
    injector_regional_factors: tuple[float, ...] = ()
    allow_conversion: bool = False
    max_discrete_candidates: int = 64
    max_regions: int = 8
    max_selected_wells: int = 8
    continuous_population: int = 0
    continuous_iterations: int = 0
    total_evaluation_budget: int = 256
    seed: int = 42
    search_profile: SearchProfile | str = SearchProfile.NORMAL
    producer_delta_candidates: tuple[float, ...] = ()
    injector_delta_candidates: tuple[float, ...] = ()
    diversity_strategy: str = "legacy"
    multiwell_enabled: bool = False
    single_candidate_share: float = 0.4
    pair_candidate_share: float = 0.35
    triplet_candidate_share: float = 0.15
    exploration_candidate_share: float = 0.1
    coverage_floor: bool = True

    def __post_init__(self) -> None:
        if self.beam_width < 1 or self.iterations < 1 or self.rate_step <= 0:
            raise ValueError("beam_width, iterations, and rate_step must be positive")
        SearchBudget(
            max_discrete_candidates=self.max_discrete_candidates,
            max_regions=self.max_regions,
            max_selected_wells=self.max_selected_wells,
            continuous_population=self.continuous_population,
            continuous_iterations=self.continuous_iterations,
            total_evaluation_budget=self.total_evaluation_budget,
            seed=self.seed,
        )
        object.__setattr__(self, "search_profile", resolve_search_profile(self.search_profile))
        if self.diversity_strategy not in {"legacy", "balanced_multiwell"}:
            raise ValueError("unsupported diversity_strategy")
        shares = (
            self.single_candidate_share,
            self.pair_candidate_share,
            self.triplet_candidate_share,
            self.exploration_candidate_share,
        )
        if any(value < 0 or value > 1 for value in shares):
            raise ValueError("candidate shares must be in [0, 1]")
        if self.multiwell_enabled and abs(sum(shares) - 1.0) > 1e-6:
            raise ValueError("multiwell candidate shares must sum to 1")
        for name, values in (
            ("producer_delta_candidates", self.producer_delta_candidates),
            ("injector_delta_candidates", self.injector_delta_candidates),
        ):
            if any(float(value) <= 0 for value in values):
                raise ValueError(f"{name} must contain positive deltas")
            if tuple(sorted(set(float(value) for value in values))) != tuple(float(value) for value in values):
                raise ValueError(f"{name} must be sorted and deduplicated")

    @property
    def profile_config(self) -> SearchProfileConfig:
        from .priors import SEARCH_PROFILES

        return SEARCH_PROFILES[self.search_profile]

    def resolved_delta_candidates(self, mode: WellMode) -> tuple[float, ...]:
        configured = (
            self.producer_delta_candidates
            if mode is WellMode.PRODUCER
            else self.injector_delta_candidates
        )
        if configured:
            return configured
        profile = self.profile_config
        return (
            profile.producer_delta_candidates
            if mode is WellMode.PRODUCER
            else profile.injector_delta_candidates
        )

    def proposal_delta_candidates(self, mode: WellMode) -> tuple[float, ...]:
        return self.resolved_delta_candidates(mode)

    def to_search_budget(self) -> SearchBudget:
        return SearchBudget(
            max_discrete_candidates=self.max_discrete_candidates,
            max_regions=self.max_regions,
            max_selected_wells=self.max_selected_wells,
            continuous_population=self.continuous_population,
            continuous_iterations=self.continuous_iterations,
            total_evaluation_budget=self.total_evaluation_budget,
            seed=self.seed,
        )


class HierarchicalCandidateGenerator:
    """Evidence-based sparse hierarchy: events, regions, selected-well plateau refinements."""

    def __init__(
        self,
        config: BeamSearchConfig | None = None,
        *,
        regions: Mapping[str, str] | None = None,
        search_plan: SearchPlan | None = None,
    ) -> None:
        self.config = config or BeamSearchConfig()
        self.regions = dict(regions or {})
        if search_plan is None:
            default_events = [SearchEventType.STOP, SearchEventType.RATE_PLATEAU_CHANGE]
            if self.config.regional_factors:
                default_events.append(SearchEventType.REGIONAL_SCALE)
            if self.config.producer_regional_factors:
                default_events.append(SearchEventType.PRODUCER_REGIONAL_SCALE)
            if self.config.injector_regional_factors:
                default_events.append(SearchEventType.INJECTOR_REGIONAL_SCALE)
            self.search_plan = SearchPlan(
                allowed_events=tuple(default_events),
                producer_regional_factors=self.config.producer_regional_factors,
                injector_regional_factors=self.config.injector_regional_factors,
                search_profile=self.config.search_profile.value,
                producer_delta_candidates=self.config.proposal_delta_candidates(WellMode.PRODUCER),
                injector_delta_candidates=self.config.proposal_delta_candidates(WellMode.INJECTOR),
                historical_priors_version=DEFAULT_HISTORICAL_SEARCH_PRIORS.version,
                historical_priors_source=DEFAULT_HISTORICAL_SEARCH_PRIORS.source_path,
                diversity_strategy=self.config.diversity_strategy,
                multiwell_enabled=self.config.multiwell_enabled,
                single_candidate_share=self.config.single_candidate_share,
                pair_candidate_share=self.config.pair_candidate_share,
                triplet_candidate_share=self.config.triplet_candidate_share,
                exploration_candidate_share=self.config.exploration_candidate_share,
                coverage_floor=self.config.coverage_floor,
                budget=self.config.to_search_budget(),
            )
        else:
            self.search_plan = search_plan
        self._ids = count(1)
        self.last_generated_count = 0
        self.last_deduplicated_count = 0
        self.last_unique_count = 0
        self.last_event_counts: dict[str, int] = {}
        self.last_raw_event_counts: dict[str, int] = {}
        self.last_admitted_well_counts: dict[str, int] = {}
        self.last_raw_well_counts: dict[str, int] = {}
        self.last_stage_counts: dict[str, int] = {}
        self._stage_by_fingerprint: dict[str, str] = {}
        self.last_regional_changes = 0
        self.last_selected_well_refinements = 0
        self.last_selected_wells: tuple[str, ...] = ()
        self.last_coverage_floor_requested: tuple[str, ...] = ()
        self.last_coverage_floor_admitted: tuple[str, ...] = ()
        self.last_floor_generated = 0
        self.last_floor_admitted = 0
        self.last_mas_generated = 0
        self.last_mas_unique_additions = 0
        self._floor_fingerprints: set[str] = set()
        self.last_admission_strategy = "legacy"

    def neighbors(self, candidate: Candidate) -> tuple[Candidate, ...]:
        self.last_generated_count = 0
        self.last_deduplicated_count = 0
        self.last_unique_count = 0
        self.last_event_counts = {}
        self.last_raw_event_counts = {}
        self.last_admitted_well_counts = {}
        self.last_raw_well_counts = {}
        self.last_stage_counts = {}
        self._stage_by_fingerprint = {}
        self.last_regional_changes = 0
        self.last_selected_well_refinements = 0
        self.last_selected_wells = ()
        self.last_coverage_floor_requested = ()
        self.last_coverage_floor_admitted = ()
        self.last_floor_generated = 0
        self.last_floor_admitted = 0
        self.last_mas_generated = 0
        self.last_mas_unique_additions = 0
        self._floor_fingerprints = set()
        self.last_admission_strategy = "legacy"
        if not candidate.schedule.steps:
            return ()
        generated: list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]] = []
        indices = self._window_indices(candidate.schedule)
        if not indices:
            return ()
        effective_date = candidate.schedule.steps[indices[0]].date
        selected = self._selected_controls(candidate.schedule, indices[0])
        self.last_selected_wells = tuple(control.well_id for control in selected)
        coverage_floor_enabled = self.search_plan.coverage_floor and (
            not self.search_plan.allowed_events
            or SearchEventType.STOP in self.search_plan.allowed_events
            or SearchEventType.RATE_PLATEAU_CHANGE in self.search_plan.allowed_events
            or bool(self.search_plan.intent_types)
        )

        if SearchEventType.STOP in self.search_plan.allowed_events:
            for control in selected:
                if control.mode is not WellMode.SHUT and self._role_allows(SearchEventType.STOP, control.mode):
                    event = SparseSearchEvent(
                        SearchEventType.STOP,
                        control.well_id,
                        effective_date,
                        self.search_plan.window_months,
                        target_rate=0.0,
                        target_mode=WellMode.SHUT,
                    )
                    generated.append((self._apply_control(candidate.schedule, indices, control.well_id, WellMode.SHUT, 0.0), (event,)))

        if SearchEventType.START in self.search_plan.allowed_events:
            for control in selected:
                if control.mode is not WellMode.SHUT:
                    continue
                previous = self._previous_active_control(candidate.schedule, control.well_id, indices[0])
                if previous is None or not self._role_allows(SearchEventType.START, previous.mode):
                    continue
                event = SparseSearchEvent(
                    SearchEventType.START,
                    control.well_id,
                    effective_date,
                    self.search_plan.window_months,
                    target_rate=previous.target_rate,
                    target_mode=previous.mode,
                )
                generated.append(
                    (
                        self._apply_control(candidate.schedule, indices, control.well_id, previous.mode, previous.target_rate),
                        (event,),
                    )
                )

        if (
            self.config.allow_conversion
            and SearchEventType.PRODUCER_TO_INJECTOR in self.search_plan.allowed_events
        ):
            for control in selected:
                if control.mode is WellMode.PRODUCER:
                    if not self._role_allows(SearchEventType.PRODUCER_TO_INJECTOR, control.mode):
                        continue
                    event = SparseSearchEvent(
                        SearchEventType.PRODUCER_TO_INJECTOR,
                        control.well_id,
                        effective_date,
                        self.search_plan.window_months,
                        target_rate=control.target_rate,
                        target_mode=WellMode.INJECTOR,
                    )
                    generated.append(
                        (
                            self._apply_control(
                                candidate.schedule,
                                indices,
                                control.well_id,
                                WellMode.INJECTOR,
                                control.target_rate,
                            ),
                            (event,),
                        )
                    )

        for region_id in self._target_regions(candidate.schedule):
            regional_events = (
                (SearchEventType.REGIONAL_SCALE, self.config.regional_factors, None),
                (
                    SearchEventType.PRODUCER_REGIONAL_SCALE,
                    self.search_plan.producer_regional_factors or self.config.producer_regional_factors,
                    WellMode.PRODUCER,
                ),
                (
                    SearchEventType.INJECTOR_REGIONAL_SCALE,
                    self.search_plan.injector_regional_factors or self.config.injector_regional_factors,
                    WellMode.INJECTOR,
                ),
            )
            for event_type, configured_factors, mode in regional_events:
                if event_type not in self.search_plan.allowed_events:
                    continue
                if mode is None and not self._regional_event_applies_to_any_role(event_type):
                    continue
                for factor in configured_factors:
                    event = SparseSearchEvent(
                        event_type,
                        None,
                        effective_date,
                        self.search_plan.window_months,
                        target_rate=factor,
                        region_id=region_id,
                    )
                    generated.append(
                        (self._scale_region(candidate.schedule, indices, region_id, factor, mode, event_type), (event,))
                    )

        if SearchEventType.RATE_PLATEAU_CHANGE in self.search_plan.allowed_events:
            for control in selected:
                if control.mode is WellMode.SHUT or not self._role_allows(SearchEventType.RATE_PLATEAU_CHANGE, control.mode):
                    continue
                for delta in self._rate_deltas(control.mode):
                    target = max(0.0, control.target_rate + delta)
                    mode = WellMode.SHUT if target == 0.0 else control.mode
                    event = SparseSearchEvent(
                        SearchEventType.RATE_PLATEAU_CHANGE,
                        control.well_id,
                        effective_date,
                        self.search_plan.window_months,
                        target_rate=target,
                        target_mode=mode,
                        rate_direction="down" if delta < 0 else "up",
                    )
                    generated.append((self._apply_control(candidate.schedule, indices, control.well_id, mode, target), (event,)))

        mas_generated = list(generated)
        floor_generated: list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]] = []
        if coverage_floor_enabled:
            floor_generated = self._coverage_floor_candidates(candidate.schedule, indices, selected, effective_date)
            self._floor_fingerprints = {schedule_fingerprint(schedule) for schedule, _ in floor_generated}
        self.last_floor_generated = len(floor_generated)
        self.last_mas_generated = len(mas_generated)
        mas_fingerprints = {schedule_fingerprint(schedule) for schedule, _ in mas_generated}
        self.last_mas_unique_additions = len(mas_fingerprints - self._floor_fingerprints)

        if self.config.diversity_strategy == "balanced_multiwell" and self.config.multiwell_enabled:
            # Balanced multiwell has its own explicit admission policy. The
            # floor must not consume the multiwell stage quotas before
            # pair/triplet composition runs, but its representatives still
            # have to survive when MAS omits an action family.
            generated = self._order_balanced_candidates(candidate.schedule, indices, mas_generated)
            generated = self._merge_balanced_coverage_floor(generated, floor_generated)
            self.last_admission_strategy = "balanced_multiwell"
        elif coverage_floor_enabled:
            generated = self._order_coverage_floor(floor_generated + mas_generated)
            self.last_admission_strategy = "coverage_first"
        else:
            generated = mas_generated

        unique: dict[str, tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]] = {}
        for schedule, events in generated:
            unique[schedule_fingerprint(schedule)] = (schedule, events)

        self.last_generated_count = len(generated)
        self.last_deduplicated_count = len(generated) - len(unique)
        self.last_unique_count = len(unique)
        for _, events in generated:
            for event in events:
                key = event.event_type.value
                self.last_raw_event_counts[key] = self.last_raw_event_counts.get(key, 0) + 1
                if event.well_id is not None:
                    self.last_raw_well_counts[event.well_id] = self.last_raw_well_counts.get(event.well_id, 0) + 1
        self.last_event_counts = {}
        self.last_regional_changes = 0
        self.last_selected_well_refinements = 0
        candidates: list[Candidate] = []
        admitted_records = list(unique.values())[: self.search_plan.budget.max_discrete_candidates]
        self.last_floor_admitted = sum(
            1 for schedule, _ in admitted_records if schedule_fingerprint(schedule) in self._floor_fingerprints
        )
        for schedule, events in admitted_records:
            fingerprint = schedule_fingerprint(schedule)
            stage = self._stage_by_fingerprint.get(fingerprint, "single")
            self.last_stage_counts[stage] = self.last_stage_counts.get(stage, 0) + 1
            for event in events:
                self.last_event_counts[event.event_type.value] = self.last_event_counts.get(event.event_type.value, 0) + 1
                if event.well_id is not None:
                    self.last_admitted_well_counts[event.well_id] = self.last_admitted_well_counts.get(event.well_id, 0) + 1
                if event.event_type in (
                    SearchEventType.REGIONAL_SCALE,
                    SearchEventType.PRODUCER_REGIONAL_SCALE,
                    SearchEventType.INJECTOR_REGIONAL_SCALE,
                ):
                    self.last_regional_changes += 1
                if event.event_type is SearchEventType.RATE_PLATEAU_CHANGE:
                    self.last_selected_well_refinements += 1
            candidates.append(
                Candidate(
                    f"{candidate.candidate_id}-n{next(self._ids):04d}",
                    schedule,
                    parent_id=candidate.candidate_id,
                    metadata={
                        "generator": "evidence_based_sparse_hierarchical",
                        "search_plan_provenance": self.search_plan.provenance,
                        "events": [event.to_metadata() for event in events],
                        "search_profile": self.search_plan.search_profile,
                        "proposal_delta_policy": "historical_prior_ordering_only;technical_constraints_separate",
                        "research_priors_are_constraints": False,
                        "candidate_stage": stage,
                        "planning_source": (
                            "deterministic_coverage_floor"
                            if fingerprint in self._floor_fingerprints
                            else ("mas_intent" if self.search_plan.intent_types else "deterministic_baseline")
                        ),
                        "exploration": bool(stage == "exploration" or self.search_plan.exploration_intents),
                    },
                )
            )
        return tuple(candidates)

    def _merge_balanced_coverage_floor(
        self,
        balanced: list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]],
        floor: list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]],
    ) -> list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]]:
        """Reserve one bounded representative for every generated floor family.

        The balanced policy composes its quotas from MAS proposals.  Keeping
        floor representatives outside that composition preserves the policy's
        stage shares while preventing an empty or partial MAS response from
        removing the deterministic STOP/rate-direction safety net.
        """
        if not floor:
            return balanced
        floor_by_family: dict[str, tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]] = {}
        for record in floor:
            event = record[1][0] if len(record[1]) == 1 else None
            if event is None:
                continue
            if event.event_type is SearchEventType.STOP:
                family = "stop"
            elif event.event_type is SearchEventType.RATE_PLATEAU_CHANGE:
                family = "rate_down" if event.rate_direction == "down" else "rate_up"
            else:
                continue
            floor_by_family.setdefault(family, record)

        ordered_floor = [floor_by_family[key] for key in ("stop", "rate_down", "rate_up") if key in floor_by_family]
        cap = self.search_plan.budget.max_discrete_candidates
        selected: list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]] = []
        seen: set[str] = set()
        for record in ordered_floor[:cap]:
            fingerprint = schedule_fingerprint(record[0])
            if fingerprint not in seen:
                selected.append(record)
                seen.add(fingerprint)
        for record in balanced:
            fingerprint = schedule_fingerprint(record[0])
            if fingerprint in seen:
                continue
            if len(selected) >= cap:
                break
            selected.append(record)
            seen.add(fingerprint)
        self.last_coverage_floor_requested = tuple(
            key for key in ("stop", "rate_down", "rate_up") if key in floor_by_family
        )
        self.last_coverage_floor_admitted = self.last_coverage_floor_requested[:cap]
        return selected

    def _coverage_floor_candidates(
        self,
        schedule: ControlSchedule,
        step_indices: Sequence[int],
        selected: Sequence[WellControl],
        effective_date,
    ) -> list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]]:
        """Generate STOP/RATE-DOWN/RATE-UP independently of MAS intents."""

        records: list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]] = []
        for control in selected:
            if control.mode is not WellMode.SHUT:
                event = SparseSearchEvent(
                    SearchEventType.STOP,
                    control.well_id,
                    effective_date,
                    self.search_plan.window_months,
                    target_rate=0.0,
                    target_mode=WellMode.SHUT,
                    provenance="deterministic_coverage_floor",
                )
                records.append((self._apply_control(schedule, step_indices, control.well_id, WellMode.SHUT, 0.0), (event,)))

                deltas = self._rate_deltas(control.mode)
                directions = (
                    next((delta for delta in deltas if delta < 0), None),
                    next((delta for delta in deltas if delta > 0), None),
                )
                for delta in directions:
                    if delta is None:
                        continue
                    target = max(0.0, control.target_rate + delta)
                    mode = WellMode.SHUT if target == 0.0 else control.mode
                    event = SparseSearchEvent(
                        SearchEventType.RATE_PLATEAU_CHANGE,
                        control.well_id,
                        effective_date,
                        self.search_plan.window_months,
                        target_rate=target,
                        target_mode=mode,
                        rate_direction="down" if delta < 0 else "up",
                        provenance="deterministic_coverage_floor",
                    )
                    records.append((self._apply_control(schedule, step_indices, control.well_id, mode, target), (event,)))
        return records

    def _order_coverage_floor(
        self,
        generated: list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]],
    ) -> list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]]:
        """Admit bounded baseline coverage before repeating one family."""
        buckets: dict[str, list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]]] = {
            "stop": [],
            "rate_down": [],
            "rate_up": [],
            "other": [],
        }
        for record in generated:
            events = record[1]
            event = events[0] if len(events) == 1 else None
            if event is not None and event.event_type is SearchEventType.STOP:
                key = "stop"
            elif event is not None and event.event_type is SearchEventType.RATE_PLATEAU_CHANGE:
                key = "rate_down" if event.rate_direction == "down" else "rate_up"
            else:
                key = "other"
            buckets[key].append(record)
        requested = tuple(key for key in ("stop", "rate_down", "rate_up") if buckets[key])
        ordered: list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]] = []
        seen: set[str] = set()
        for key in requested:
            record = buckets[key].pop(0)
            ordered.append(record)
            seen.add(schedule_fingerprint(record[0]))
        while any(buckets.values()):
            for key in ("stop", "rate_down", "rate_up", "other"):
                if not buckets[key]:
                    continue
                record = buckets[key].pop(0)
                fingerprint = schedule_fingerprint(record[0])
                if fingerprint not in seen:
                    ordered.append(record)
                    seen.add(fingerprint)
        self.last_coverage_floor_requested = requested
        cap = self.search_plan.budget.max_discrete_candidates
        self.last_coverage_floor_admitted = tuple(
            key for index, key in enumerate(requested)
            if index < cap
        )
        return ordered

    def _order_balanced_candidates(
        self,
        baseline: ControlSchedule,
        step_indices: Sequence[int],
        generated: list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]],
    ) -> list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]]:
        """Build a bounded, deterministic single/pair/triplet admission order.

        The legacy generator remains the source of valid one-event proposals.
        This policy only composes distinct-well proposals and reorders admission;
        numeric rates still come from the optimizer event generator.
        """
        cap = self.search_plan.budget.max_discrete_candidates
        shares = (
            self.search_plan.single_candidate_share,
            self.search_plan.pair_candidate_share,
            self.search_plan.triplet_candidate_share,
            self.search_plan.exploration_candidate_share,
        )
        targets = self._allocate_stage_targets(cap, shares)
        unique_singles: dict[str, tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]] = {}
        for schedule, events in generated:
            if len(events) != 1:
                continue
            unique_singles.setdefault(schedule_fingerprint(schedule), (schedule, events))

        singles = list(unique_singles.values())
        core_singles = self._select_balanced_singles(singles, targets[0])
        selected_fingerprints = {schedule_fingerprint(item[0]) for item in core_singles}
        remaining_singles = [item for item in singles if schedule_fingerprint(item[0]) not in selected_fingerprints]
        exploration = self._select_balanced_singles(remaining_singles, targets[3])

        pair_sources = self._representative_well_proposals(singles)
        pairs = self._compose_multiwell_candidates(baseline, step_indices, pair_sources, 2, targets[1])
        triplets = self._compose_multiwell_candidates(baseline, step_indices, pair_sources, 3, targets[2])

        ordered = self._mark_stage(core_singles, "single")
        ordered.extend(self._mark_stage(pairs, "pair"))
        ordered.extend(self._mark_stage(triplets, "triplet"))
        ordered.extend(self._mark_stage(exploration, "exploration"))

        seen = {schedule_fingerprint(schedule) for schedule, _ in ordered}
        for item in singles:
            fingerprint = schedule_fingerprint(item[0])
            if fingerprint not in seen:
                self._stage_by_fingerprint.setdefault(fingerprint, "single")
                ordered.append(item)
                seen.add(fingerprint)
        # Keep the full bounded pool for diagnostics; the caller applies the cap.
        return ordered

    @staticmethod
    def _allocate_stage_targets(cap: int, shares: tuple[float, ...]) -> tuple[int, ...]:
        raw = [cap * share for share in shares]
        targets = [int(value) for value in raw]
        for index in sorted(range(len(raw)), key=lambda item: (-(raw[item] - targets[item]), item))[: cap - sum(targets)]:
            targets[index] += 1
        return tuple(targets)

    def _select_balanced_singles(
        self,
        records: Sequence[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]],
        quota: int,
    ) -> list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]]:
        if quota <= 0:
            return []
        family_buckets: dict[
            str,
            dict[str, list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]]],
        ] = {}
        for record in records:
            event = record[1][0]
            well_key = event.well_id or f"region:{event.region_id}"
            family_buckets.setdefault(event.event_type.value, {}).setdefault(well_key, []).append(record)
        families: dict[str, list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]]] = {}
        for family, buckets in family_buckets.items():
            well_rank = {well_id: index for index, well_id in enumerate(self.last_selected_wells)}
            ordered_wells = sorted(
                buckets,
                key=lambda well_id: (well_rank.get(well_id, len(well_rank)), well_id),
            )
            values: list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]] = []
            while ordered_wells:
                next_wells: list[str] = []
                for well_key in ordered_wells:
                    well_values = buckets[well_key]
                    values.append(well_values.pop(0))
                    if well_values:
                        next_wells.append(well_key)
                ordered_wells = next_wells
            families[family] = values
        family_order = sorted(
            families,
            key=lambda value: (
                {"stop": 0, "start": 1, "rate_plateau_change": 2}.get(value, 3),
                value,
            ),
        )
        cursors = {family: 0 for family in family_order}
        selected: list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]] = []
        while family_order and len(selected) < quota:
            next_families: list[str] = []
            for family in family_order:
                values = families[family]
                cursor = cursors[family]
                if cursor < len(values):
                    selected.append(values[cursor])
                    cursors[family] = cursor + 1
                    if len(selected) >= quota:
                        break
                if cursors[family] < len(values):
                    next_families.append(family)
            family_order = next_families
        return selected

    def _representative_well_proposals(
        self,
        records: Sequence[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]],
    ) -> tuple[tuple[SparseSearchEvent, ...], ...]:
        by_well: dict[str, list[SparseSearchEvent]] = {}
        for _, events in records:
            event = events[0]
            if event.well_id is None:
                continue
            values = by_well.setdefault(event.well_id, [])
            if event.event_type is SearchEventType.STOP:
                values.insert(0, event)
            elif len(values) < 2:
                values.append(event)
        well_rank = {well_id: index for index, well_id in enumerate(self.last_selected_wells)}
        return tuple(
            tuple(by_well[well_id][:2])
            for well_id in sorted(by_well, key=lambda item: (well_rank.get(item, len(well_rank)), item))
            if by_well[well_id]
        )

    def _compose_multiwell_candidates(
        self,
        baseline: ControlSchedule,
        step_indices: Sequence[int],
        sources: Sequence[tuple[SparseSearchEvent, ...]],
        order: int,
        quota: int,
    ) -> list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]]:
        if quota <= 0 or len(sources) < order:
            return []
        records: list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]] = []
        choices = list(combinations(sources, order))
        for choice in choices:
            for variant_indexes in product(*(range(min(len(source), 2)) for source in choice)):
                events = tuple(
                    source[variant_index]
                    for source, variant_index in zip(choice, variant_indexes)
                )
                well_ids = [event.well_id for event in events]
                if len(set(well_ids)) != len(well_ids):
                    continue
                schedule = baseline
                for event in events:
                    schedule = self._apply_event(schedule, step_indices, event)
                fingerprint = schedule_fingerprint(schedule)
                if any(schedule_fingerprint(item[0]) == fingerprint for item in records):
                    continue
                records.append((schedule, events))
                if len(records) >= quota:
                    break
            if len(records) >= quota:
                break
        return records

    def _mark_stage(
        self,
        records: Sequence[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]],
        stage: str,
    ) -> list[tuple[ControlSchedule, tuple[SparseSearchEvent, ...]]]:
        for schedule, _ in records:
            self._stage_by_fingerprint.setdefault(schedule_fingerprint(schedule), stage)
        return list(records)

    def _apply_event(
        self,
        schedule: ControlSchedule,
        step_indices: Sequence[int],
        event: SparseSearchEvent,
    ) -> ControlSchedule:
        if event.event_type in (
            SearchEventType.REGIONAL_SCALE,
            SearchEventType.PRODUCER_REGIONAL_SCALE,
            SearchEventType.INJECTOR_REGIONAL_SCALE,
        ):
            return self._scale_region(
                schedule,
                step_indices,
                str(event.region_id),
                float(event.target_rate or 1.0),
                event_type=event.event_type,
            )
        if event.well_id is None or event.target_mode is None or event.target_rate is None:
            return schedule
        return self._apply_control(
            schedule,
            step_indices,
            event.well_id,
            event.target_mode,
            float(event.target_rate),
        )

    def _window_indices(self, schedule: ControlSchedule) -> tuple[int, ...]:
        start_index = len(schedule.steps) - 1
        if self.search_plan.start_date is not None:
            start_index = next(
                (index for index, step in enumerate(schedule.steps) if step.date >= self.search_plan.start_date),
                len(schedule.steps),
            )
        if start_index >= len(schedule.steps):
            return ()
        if self.search_plan.window_months is None:
            return tuple(range(start_index, len(schedule.steps)))
        return tuple(range(start_index, min(len(schedule.steps), start_index + self.search_plan.window_months)))

    def _selected_controls(self, schedule: ControlSchedule, step_index: int) -> tuple[WellControl, ...]:
        allowed = set(self.search_plan.candidate_wells)
        controls = [
            control
            for control in schedule.steps[step_index].controls
            if not allowed or control.well_id in allowed
        ]
        controls.sort(
            key=lambda item: (
                -float(self.search_plan.priority.get(item.well_id, 0.0)),
                item.mode.value,
                -item.target_rate,
                item.well_id,
            )
        )
        limit = self.search_plan.budget.max_selected_wells
        if self.config.diversity_strategy != "balanced_multiwell" or not self.config.multiwell_enabled:
            return tuple(controls[:limit])
        by_role: dict[WellMode, list[WellControl]] = {}
        for control in controls:
            by_role.setdefault(control.mode, []).append(control)
        role_order = [mode for mode in (WellMode.PRODUCER, WellMode.INJECTOR, WellMode.SHUT) if mode in by_role]
        selected: list[WellControl] = []
        while role_order and len(selected) < limit:
            next_roles: list[WellMode] = []
            for mode in role_order:
                values = by_role[mode]
                if values:
                    selected.append(values.pop(0))
                    if len(selected) >= limit:
                        break
                if values:
                    next_roles.append(mode)
            role_order = next_roles
        return tuple(selected)

    def _rate_deltas(self, mode: WellMode) -> tuple[float, ...]:
        configured = (
            self.search_plan.producer_delta_candidates
            if mode is WellMode.PRODUCER
            else self.search_plan.injector_delta_candidates
        )
        magnitudes = configured or self.config.proposal_delta_candidates(mode)
        trust_region = (
            self.search_plan.producer_trust_region
            if mode is WellMode.PRODUCER
            else self.search_plan.injector_trust_region
        )
        magnitudes = tuple(
            sorted(magnitudes, key=lambda value: (float(value) > trust_region, float(value)))
        )
        if any(float(value) == self.config.rate_step for value in magnitudes):
            ordered = (float(self.config.rate_step),) + tuple(
                float(value) for value in magnitudes if float(value) != self.config.rate_step
            )
            magnitudes = ordered
        # Keep the legacy negative-first ordering while exposing both directions.
        return tuple(-float(value) for value in reversed(magnitudes)) + tuple(float(value) for value in magnitudes)

    def _target_regions(self, schedule: ControlSchedule) -> tuple[str, ...]:
        configured = tuple(self.search_plan.target_regions)
        if configured:
            return configured[: self.search_plan.budget.max_regions]
        region_ids = sorted(set(self.regions.get(well_id, "field") for well_id in schedule.well_ids))
        return tuple(region_ids[: self.search_plan.budget.max_regions])

    @staticmethod
    def _apply_control(
        schedule: ControlSchedule,
        step_indices: Sequence[int],
        well_id: str,
        mode: WellMode,
        target_rate: float,
    ) -> ControlSchedule:
        steps = list(schedule.steps)
        for step_index in step_indices:
            step = steps[step_index]
            controls = tuple(
                replace(control, mode=mode, target_rate=target_rate)
                if control.well_id == well_id
                else control
                for control in step.controls
            )
            steps[step_index] = ScheduleStep(step.date, controls)
        return ControlSchedule(tuple(steps), schedule.name, schedule.provenance)

    def _scale_region(
        self,
        schedule: ControlSchedule,
        step_indices: Sequence[int],
        region_id: str,
        factor: float,
        mode: WellMode | None = None,
        event_type: SearchEventType = SearchEventType.REGIONAL_SCALE,
    ) -> ControlSchedule:
        steps = list(schedule.steps)
        target_indices = set(step_indices)
        for index, step in enumerate(schedule.steps):
            if index not in target_indices:
                continue
            steps[index] = ScheduleStep(
                step.date,
                tuple(
                    replace(control, target_rate=control.target_rate * factor)
                    if (
                        control.mode is not WellMode.SHUT
                        and (mode is None or control.mode is mode)
                        and (mode is not None or self._role_allows(event_type, control.mode))
                        and self.regions.get(control.well_id, "field") == region_id
                    )
                    else control
                    for control in step.controls
                ),
            )
        return ControlSchedule(tuple(steps), schedule.name, schedule.provenance)

    def _role_allows(self, event_type: SearchEventType, mode: WellMode) -> bool:
        if mode is WellMode.PRODUCER:
            scoped = self.search_plan.producer_allowed_events
        elif mode is WellMode.INJECTOR:
            scoped = self.search_plan.injector_allowed_events
        else:
            return False
        return event_type in (self.search_plan.allowed_events if scoped is None else scoped)

    @staticmethod
    def _previous_active_control(schedule: ControlSchedule, well_id: str, step_index: int) -> WellControl | None:
        for index in range(step_index - 1, -1, -1):
            for control in schedule.steps[index].controls:
                if control.well_id == well_id and control.mode is not WellMode.SHUT:
                    return control
        return None


    def _regional_event_applies_to_any_role(self, event_type: SearchEventType) -> bool:
        return self._role_allows(event_type, WellMode.PRODUCER) or self._role_allows(event_type, WellMode.INJECTOR)


class BeamSearchOptimizer:
    def __init__(self, generator: HierarchicalCandidateGenerator) -> None:
        self.generator = generator
        self.last_diagnostics = SearchDiagnostics()
        self._cache: dict[str, CandidateEvaluation] = {}
        self._budget_used = 0
        self._cache_hits = 0
        self._rejected = 0
        self._sent_to_provider = 0
        self._scored = 0
        self._budget_exhausted = False
        self._continuous_refinements = 0
        self._control_rejected = 0
        self._trajectory_rejected = 0
        self._chdd_evaluated = 0
        self._phase_timings: dict[str, float] = {}

    def optimize(
        self,
        initial: Candidate,
        state: FieldState,
        evaluator: CandidateEvaluator,
        *,
        initial_evaluation: CandidateEvaluation | None = None,
    ) -> tuple[CandidateEvaluation, tuple[CandidateEvaluation, ...]]:
        optimizer_started = perf_counter()
        self._cache = {}
        self._budget_used = 0
        self._cache_hits = 0
        self._rejected = 0
        self._sent_to_provider = 0
        self._scored = 0
        self._budget_exhausted = False
        self._continuous_refinements = 0
        self._control_rejected = 0
        self._trajectory_rejected = 0
        self._chdd_evaluated = 0
        self._admitted_candidates = 0
        self._phase_timings = {}

        generated = 0
        deduplicated = 0
        unique_candidates = 0
        regional_changes = 0
        selected_refinements = 0
        event_counts: dict[str, int] = {}
        raw_event_counts: dict[str, int] = {}
        candidate_stage_counts: dict[str, int] = {}
        candidate_wells_considered: set[str] = set()
        best_scores: list[float] = []
        floor_generated = 0
        floor_admitted = 0
        mas_generated = 0
        mas_unique_additions = 0

        if initial_evaluation is None:
            first = self._evaluate_cached(initial, state, evaluator)
        else:
            first = initial_evaluation
            self._cache[evaluator_context_fingerprint(initial, evaluator)] = first
            self._cache[evaluator_context_fingerprint(first.candidate, evaluator)] = first
            self._budget_used = 1
            self._record_evaluation(first)
            if first.status is EvaluationStatus.REJECTED:
                self._rejected = 1
            elif first.status is EvaluationStatus.SCORED:
                self._sent_to_provider = 1
                self._scored = 1
            elif first.status is EvaluationStatus.FAILED:
                self._sent_to_provider = 1
        history: list[CandidateEvaluation] = [first]
        beam = [first]
        best_scores.append(self._best_score(history))

        for _ in range(self.generator.config.iterations):
            candidates: list[Candidate] = []
            for item in beam:
                neighbors = self.generator.neighbors(item.candidate)
                candidate_wells_considered.update(self.generator.last_selected_wells)
                candidates.extend(neighbors)
                generated += self.generator.last_generated_count
                deduplicated += self.generator.last_deduplicated_count
                unique_candidates += getattr(
                    self.generator,
                    "last_unique_count",
                    self.generator.last_generated_count - self.generator.last_deduplicated_count,
                )
                regional_changes += self.generator.last_regional_changes
                selected_refinements += self.generator.last_selected_well_refinements
                floor_generated += self.generator.last_floor_generated
                floor_admitted += self.generator.last_floor_admitted
                mas_generated += self.generator.last_mas_generated
                mas_unique_additions += self.generator.last_mas_unique_additions
                for key, value in self.generator.last_event_counts.items():
                    event_counts[key] = event_counts.get(key, 0) + value
                for key, value in self.generator.last_raw_event_counts.items():
                    raw_event_counts[key] = raw_event_counts.get(key, 0) + value
                for key, value in self.generator.last_stage_counts.items():
                    candidate_stage_counts[key] = candidate_stage_counts.get(key, 0) + value
            if not candidates:
                break

            evaluated: list[CandidateEvaluation] = []
            for candidate in candidates:
                if self._budget_used >= self.generator.search_plan.budget.total_evaluation_budget:
                    self._budget_exhausted = True
                    break
                self._admitted_candidates += 1
                evaluated.append(self._evaluate_cached(candidate, state, evaluator))
            history.extend(evaluated)

            if self._continuous_enabled() and evaluated:
                refined = self._continuous_refine(evaluated, state, evaluator)
                history.extend(refined)

            scored = [item for item in evaluated if item.status is EvaluationStatus.SCORED]
            if not scored:
                break
            beam = sorted(scored, key=lambda item: (-item.risk_adjusted_score, item.candidate.candidate_id))[
                : self.generator.config.beam_width
            ]
            best_scores.append(self._best_score(history))
            if self._budget_exhausted:
                break

        viable = [item for item in history if item.status is EvaluationStatus.SCORED]
        best = first if not viable else sorted(viable, key=lambda item: (-item.risk_adjusted_score, item.candidate.candidate_id))[0]
        self.last_diagnostics = SearchDiagnostics(
            generated_candidates=generated,
            deduplicated_candidates=deduplicated,
            rejected_by_constraints=self._rejected,
            sent_to_provider=self._sent_to_provider,
            scored=self._scored,
            cache_hits=self._cache_hits,
            evaluation_budget_used=self._budget_used,
            best_score_by_iteration=tuple(best_scores),
            event_counts=event_counts,
            regional_changes=regional_changes,
            selected_well_refinements=selected_refinements,
            continuous_refinements=self._continuous_refinements,
            budget_exhausted=self._budget_exhausted,
            generated_candidates_by_family=dict(sorted(event_counts.items())),
            search_profile=self.generator.search_plan.search_profile,
            historical_priors_version=self.generator.search_plan.historical_priors_version,
            historical_priors_source=self.generator.search_plan.historical_priors_source,
            control_rejected=self._control_rejected,
            trajectory_rejected=self._trajectory_rejected,
            chdd_evaluated=self._chdd_evaluated,
            unique_candidates_after_dedup=unique_candidates,
            candidates_admitted_to_evaluation=self._admitted_candidates,
            raw_generated_candidates_by_family=dict(sorted(raw_event_counts.items())),
            candidate_wells_considered=tuple(sorted(candidate_wells_considered)),
            candidate_stage_counts=dict(sorted(candidate_stage_counts.items())),
            coverage_floor_requested=tuple(self.generator.last_coverage_floor_requested),
            coverage_floor_admitted=tuple(self.generator.last_coverage_floor_admitted),
            floor_generated=floor_generated,
            floor_admitted=floor_admitted,
            mas_generated=mas_generated,
            mas_unique_additions=mas_unique_additions,
            admission_strategy=self.generator.last_admission_strategy,
            phase_timings={
                **self._phase_timings,
                "optimizer_total_ms": (perf_counter() - optimizer_started) * 1000.0,
            },
            candidates_per_second=(
                generated / max((perf_counter() - optimizer_started), 1e-9)
                if generated
                else 0.0
            ),
        )
        return best, tuple(history)

    def _evaluate_cached(self, candidate: Candidate, state: FieldState, evaluator: CandidateEvaluator) -> CandidateEvaluation:
        key = evaluator_context_fingerprint(candidate, evaluator)
        cached = self._cache.get(key)
        if cached is not None:
            self._cache_hits += 1
            return cached
        self._budget_used += 1
        result = evaluator.evaluate(candidate, state)
        self._cache[key] = result
        self._record_evaluation(result)
        if result.status is EvaluationStatus.REJECTED:
            self._rejected += 1
        elif result.status is EvaluationStatus.SCORED:
            self._sent_to_provider += 1
            self._scored += 1
        elif result.status is EvaluationStatus.FAILED:
            self._sent_to_provider += 1
        return result

    def _record_evaluation(self, result: CandidateEvaluation) -> None:
        for name, duration in result.timings.items():
            self._phase_timings[name] = self._phase_timings.get(name, 0.0) + float(duration)
        if result.status is EvaluationStatus.REJECTED:
            if result.failure_type == "TRAJECTORY_CONSTRAINT_FAILED":
                self._trajectory_rejected += 1
            else:
                self._control_rejected += 1
        elif result.status is EvaluationStatus.SCORED:
            self._chdd_evaluated += 1

    def _continuous_enabled(self) -> bool:
        budget = self.generator.search_plan.budget
        return budget.continuous_population >= 4 and budget.continuous_iterations >= 1

    def _continuous_refine(
        self,
        evaluated: Sequence[CandidateEvaluation],
        state: FieldState,
        evaluator: CandidateEvaluator,
    ) -> tuple[CandidateEvaluation, ...]:
        seed_items = [item for item in evaluated if item.status is EvaluationStatus.SCORED]
        if not seed_items or self._budget_used >= self.generator.search_plan.budget.total_evaluation_budget:
            return ()
        seed = sorted(seed_items, key=lambda item: (-item.risk_adjusted_score, item.candidate.candidate_id))[0]
        indices = self.generator._window_indices(seed.candidate.schedule)
        if not indices:
            return ()
        controls = self.generator._selected_controls(seed.candidate.schedule, indices[0])
        controls = tuple(control for control in controls if control.mode is not WellMode.SHUT)
        if not controls:
            return ()

        bounds = []
        for control in controls:
            delta = (
                self.generator.search_plan.producer_trust_region
                if control.mode is WellMode.PRODUCER
                else self.generator.search_plan.injector_trust_region
            )
            bounds.append((max(0.0, control.target_rate - delta), control.target_rate + delta))

        best: CandidateEvaluation | None = None

        def objective(vector: np.ndarray) -> float:
            nonlocal best
            if self._budget_used >= self.generator.search_plan.budget.total_evaluation_budget:
                self._budget_exhausted = True
                return inf
            schedule = seed.candidate.schedule
            for control, target_rate in zip(controls, vector, strict=True):
                mode = WellMode.SHUT if float(target_rate) == 0.0 else control.mode
                schedule = self.generator._apply_control(schedule, indices, control.well_id, mode, float(target_rate))
            candidate = Candidate(
                f"{seed.candidate.candidate_id}-de{self._continuous_refinements + 1:04d}",
                schedule,
                parent_id=seed.candidate.candidate_id,
                metadata={
                    "generator": "evidence_based_sparse_hierarchical_de",
                    "selected_wells": [control.well_id for control in controls],
                    "research_priors_are_constraints": False,
                },
            )
            self._admitted_candidates += 1
            result = self._evaluate_cached(candidate, state, evaluator)
            self._continuous_refinements += 1
            if result.status is EvaluationStatus.SCORED and (
                best is None or result.risk_adjusted_score > best.risk_adjusted_score
            ):
                best = result
            return -result.risk_adjusted_score if result.status is EvaluationStatus.SCORED else inf

        budget = self.generator.search_plan.budget
        optimizer = DifferentialEvolution(
            population_size=budget.continuous_population,
            generations=budget.continuous_iterations,
            seed=budget.seed,
        )
        optimizer.minimize(objective, bounds)
        return () if best is None else (best,)

    @staticmethod
    def _best_score(history: Sequence[CandidateEvaluation]) -> float:
        scored = [item.risk_adjusted_score for item in history if item.status is EvaluationStatus.SCORED]
        return max(scored) if scored else -inf
