from __future__ import annotations

from dataclasses import asdict, replace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from time import perf_counter
from typing import Any, Mapping

from aios_track2.constraints import ConstraintEngine, audit_final_schedule, get_final_constraint_profile
from aios_track2.data import ModelZScheduleParser, ModelZScheduleWriter
from aios_track2.domain import Candidate, ControlSchedule
from aios_track2.economics import OfficialChddAdapter
from aios_track2.mas import (
    CoordinationRequest,
    DEFAULT_PHYSICAL_ACQUISITION_POLICY,
    NumericalPlanningTools,
    OfflineFieldCoordinator,
    build_physical_acquisition_diagnostic,
    build_evidence_fixed_intents,
)
from aios_track2.mas.intents import ConstraintReview, InjectionSearchIntent, ProductionSearchIntent, to_jsonable
from aios_track2.mas.llm import LlmError
from aios_track2.mas.schemas import AgentRole, CandidateSummary, ToolTrace
from aios_track2.mas.structured import sanitize_raw_output
from aios_track2.optimization import BeamSearchOptimizer, CandidateEvaluator, HierarchicalCandidateGenerator
from aios_track2.paths import discover_repo_root
from aios_track2.simulator import ProviderUnavailableError, TrajectoryProvider

from .providers import build_trajectory_provider
from .regions import resolve_region_map
from .report import OptimizationRunReport, OptimizationRunResult, RunCandidateSummary, RunResult, npv_change_percent
from .explanation import build_decision_explanation, build_scenario_inspector
from .economic_audit import build_economics_payload
from .scenario import OptimizationScenario
from .search_plan import SearchPlanCompiler, ensure_executable_search_plan
from .reference import ReferenceCandidate, load_reference_candidate


def optimize_scenario(
    scenario: OptimizationScenario,
    *,
    production_intent: ProductionSearchIntent | None = None,
    injection_intent: InjectionSearchIntent | None = None,
    additional_intents: tuple[Any, ...] = (),
    constraint_review: ConstraintReview | None = None,
    provider: TrajectoryProvider | None = None,
    evaluator: CandidateEvaluator | None = None,
    llm_provider: Any | None = None,
    collect_performance: bool = False,
    search_preset: str | None = None,
) -> RunResult:
    started = perf_counter()
    if evaluator is not None:
        if provider is None:
            provider = evaluator.trajectory_provider
        elif evaluator.trajectory_provider is not provider:
            raise ValueError("injected provider and evaluator must use the same provider instance")
    if provider is None:
        provider = build_trajectory_provider(scenario.provider)
    status = provider.status()
    if not status.available:
        raise ProviderUnavailableError(status.detail)

    if evaluator is None:
        evaluator = CandidateEvaluator(
            provider,
            ConstraintEngine(scenario.constraints),
            OfficialChddAdapter(runtime_config=scenario.economic),
            risk_config=scenario.risk,
            evaluation_start=scenario.evaluation_horizon.start,
            evaluation_end=scenario.evaluation_horizon.end,
            economic_context={
                "scenario_id": scenario.scenario_id,
                "scenario_config_hash": _scenario_config_hash(scenario),
            },
        )
    else:
        _ensure_evaluator_contract(evaluator, scenario)
        if evaluator.evaluation_start is None:
            evaluator.evaluation_start = scenario.evaluation_horizon.start
            evaluator.evaluation_end = scenario.evaluation_horizon.end
        elif (
            evaluator.evaluation_start != scenario.evaluation_horizon.start
            or evaluator.evaluation_end != scenario.evaluation_horizon.end
        ):
            raise ValueError("injected evaluator evaluation horizon does not match scenario")

    live_mas = None
    live_mas_runner = None
    offline_typed_mas = None
    mas_tools = None
    mas_failure: dict[str, Any] | None = None
    mas_execution_status = "MAS_OFF"
    mas_failure_traces: tuple[ToolTrace, ...] = ()
    additional_intents = tuple(additional_intents)
    evidence_fixed_policy = (
        scenario.mas.search_intent_policy == "evidence_fixed" or search_preset == "evidence_fixed_mas"
    )
    if scenario.mas.mode == "offline":
        from aios_track2.mas.facade import AiosAgentTools
        from aios_track2.mas.live import OfflineTypedMasRunner

        mas_tools = AiosAgentTools(scenario, provider=provider, evaluator=evaluator)
        offline_typed_mas = OfflineTypedMasRunner(scenario, mas_tools).run()
        production_intent = offline_typed_mas.production_intent
        injection_intent = offline_typed_mas.injection_intent
        mas_execution_status = "OFFLINE_TYPED"
    elif scenario.mas.enabled:
        from aios_track2.mas.facade import AiosAgentTools
        from aios_track2.mas.live import LiveMasRunner

        try:
            mas_tools = AiosAgentTools(scenario, provider=provider, evaluator=evaluator)
            live_mas_runner = LiveMasRunner(
                scenario,
                mas_tools,
                reasoner=llm_provider,
            )
            live_mas = live_mas_runner.run()
            production_intent = live_mas.production_intent
            injection_intent = live_mas.injection_intent
            mas_execution_status = "LIVE_SUCCEEDED"
        except (LlmError, KeyError, TypeError, ValueError) as exc:
            # A live planner is advisory. Preserve the failure as evidence and
            # return to the existing deterministic coverage floor without
            # allowing an invalid response to reach the numerical compiler.
            mas_failure = _mas_failure_payload(exc)
            completed = live_mas_runner.completed_traces if live_mas_runner is not None else ()
            mas_failure_traces = tuple(completed) + (
                ToolTrace(
                    AgentRole.FIELD_COORDINATOR,
                    "live_mas_failure_boundary",
                    "LIVE_FAILED",
                    {
                        "failure": mas_failure,
                        "fallback_status": "OFFLINE_FALLBACK",
                        "successful_live_result": False,
                        "agent_calls_completed": live_mas_runner.total_calls if live_mas_runner is not None else 0,
                    },
                ),
                ToolTrace(
                    AgentRole.FIELD_COORDINATOR,
                    "offline_fallback_boundary",
                    "OFFLINE_FALLBACK",
                    {
                        "fallback_status": "OFFLINE_FALLBACK",
                        "successful_live_result": False,
                        "coverage_floor_preserved": True,
                    },
                ),
                ToolTrace(
                    AgentRole.FIELD_COORDINATOR,
                    "deterministic_coverage_floor",
                    "DETERMINISTIC_COVERAGE",
                    {
                        "fallback_status": "OFFLINE_FALLBACK",
                        "reason": "live MAS did not produce a valid complete typed plan",
                        "llm_numerical_authority": False,
                    },
                ),
            )
            live_mas = None
            production_intent = None
            injection_intent = None
            mas_execution_status = "LIVE_FAILED_OFFLINE_FALLBACK"
    if evidence_fixed_policy:
        fixed_intents = build_evidence_fixed_intents(
            production_intent or ProductionSearchIntent(),
            injection_intent or InjectionSearchIntent(),
        )
        production_intent, injection_intent = fixed_intents[:2]
        additional_intents = tuple(fixed_intents[2:])

    region_map = resolve_region_map(scenario)
    requested_search_plan = SearchPlanCompiler().compile(
        scenario,
        production_intent=production_intent,
        injection_intent=injection_intent,
        additional_intents=additional_intents,
        constraint_review=constraint_review,
        region_map=region_map,
        allow_horizon_clamp=live_mas is not None,
    )
    search_plan_resolution = ensure_executable_search_plan(scenario, requested_search_plan)
    search_plan = search_plan_resolution.effective_plan

    tools = NumericalPlanningTools(
        BeamSearchOptimizer(
            HierarchicalCandidateGenerator(
                scenario.optimizer,
                regions=region_map.mapping,
                search_plan=search_plan,
            )
        ),
        evaluator,
    )
    decision = OfflineFieldCoordinator(tools).coordinate(
        CoordinationRequest(
            scenario.effective_run_id,
            Candidate(f"{scenario.scenario_id}-seed", scenario.baseline_schedule),
            scenario.initial_state,
            objective=scenario.objective,
        )
    )
    mas_review_trace: tuple[ToolTrace, ...] = ()
    mas_review_payload: dict[str, Any] = {}
    mas_iterations = 1
    if (
        live_mas_runner is not None
        and mas_tools is not None
        and live_mas is not None
        and scenario.mas.max_iterations >= 2
        and live_mas.coordinator.continue_planning
    ):
        from aios_track2.mas.live import _apply_coordinator_scope

        try:
            review_payload, review_trace = live_mas_runner.review(
                CandidateSummary.from_evaluation(decision.selected_evaluation).to_dict()
            )
        except (LlmError, KeyError, TypeError, ValueError) as exc:
            mas_failure = _mas_failure_payload(exc)
            mas_failure_traces = tuple(live_mas_runner.completed_traces) + (
                ToolTrace(
                    AgentRole.FIELD_COORDINATOR,
                    "live_mas_failure_boundary",
                    "LIVE_FAILED",
                    {
                        "failure": mas_failure,
                        "failure_stage": "coordinator_review",
                        "fallback_status": "OFFLINE_FALLBACK",
                        "successful_live_result": False,
                    },
                ),
                ToolTrace(
                    AgentRole.FIELD_COORDINATOR,
                    "offline_fallback_boundary",
                    "OFFLINE_FALLBACK",
                    {"fallback_status": "OFFLINE_FALLBACK", "coverage_floor_preserved": True},
                ),
                ToolTrace(
                    AgentRole.FIELD_COORDINATOR,
                    "deterministic_coverage_floor",
                    "DETERMINISTIC_COVERAGE",
                    {
                        "fallback_status": "OFFLINE_FALLBACK",
                        "reason": "coordinator review did not produce a valid typed decision",
                        "llm_numerical_authority": False,
                    },
                ),
            )
            live_mas = None
            production_intent = None
            injection_intent = None
            mas_execution_status = "LIVE_FAILED_OFFLINE_FALLBACK"
        else:
            mas_review_trace = (review_trace,)
            mas_review_payload = review_payload.model_dump(mode="json")
            if review_payload.continue_planning:
                production_intent = _apply_coordinator_scope(
                    live_mas.production_intent, review_payload, mas_tools, producer=True
                )
                injection_intent = _apply_coordinator_scope(
                    live_mas.injection_intent, review_payload, mas_tools, producer=False
                )
                requested_search_plan = SearchPlanCompiler().compile(
                    scenario,
                    production_intent=production_intent,
                    injection_intent=injection_intent,
                    additional_intents=additional_intents,
                    constraint_review=constraint_review,
                    region_map=region_map,
                    allow_horizon_clamp=live_mas is not None,
                )
                search_plan_resolution = ensure_executable_search_plan(scenario, requested_search_plan)
                search_plan = search_plan_resolution.effective_plan
                tools = NumericalPlanningTools(
                    BeamSearchOptimizer(
                        HierarchicalCandidateGenerator(
                            scenario.optimizer,
                            regions=region_map.mapping,
                            search_plan=search_plan,
                        )
                    ),
                    evaluator,
                )
                decision = OfflineFieldCoordinator(tools).coordinate(
                    CoordinationRequest(
                        scenario.effective_run_id,
                        Candidate(f"{scenario.scenario_id}-seed-iteration-2", scenario.baseline_schedule),
                        scenario.initial_state,
                        objective=scenario.objective,
                    )
                )
                mas_iterations = 2
    optimizer_diagnostics = asdict(tools.optimizer.last_diagnostics)
    reference_candidate, reference_candidate_error = _load_reference_candidate_safely()
    reference_payload = _build_reference_payload(
        reference_candidate,
        reference_candidate_error,
        scenario=scenario,
        evaluator=evaluator,
    )
    optimizer_diagnostics.update(
        {
            "search_profile": scenario.optimizer.search_profile.value,
            "historical_priors_version": search_plan.historical_priors_version,
            "historical_priors_source": search_plan.historical_priors_source,
            "requested_search_families": [item.value for item in requested_search_plan.allowed_events],
            "effective_search_families": [item.value for item in search_plan.allowed_events],
            "initial_plan_executable": search_plan_resolution.initial.executable,
            "search_plan_fallback_used": search_plan_resolution.fallback_used,
            "search_plan_fallback_reason": search_plan_resolution.fallback_reason,
            "original_allowed_events": [item.value for item in requested_search_plan.allowed_events],
            "effective_allowed_events": [item.value for item in search_plan.allowed_events],
            "original_candidate_wells": list(requested_search_plan.candidate_wells),
            "effective_candidate_wells": list(search_plan.candidate_wells),
            "producer_delta_candidates": list(search_plan.producer_delta_candidates),
            "injector_delta_candidates": list(search_plan.injector_delta_candidates),
            "initial_search_plan_executability": search_plan_resolution.initial.to_dict(),
            "effective_search_plan_executability": search_plan_resolution.effective.to_dict(),
            "fallback_still_non_executable": not search_plan_resolution.effective.executable,
            "typed_diagnostic": (
                None
                if search_plan_resolution.effective.executable
                else "no_executable_search_family_after_deterministic_fallback"
            ),
            "mas_iterations": mas_iterations,
            "mas_search_intent_policy": "evidence_fixed" if evidence_fixed_policy else scenario.mas.search_intent_policy,
            "search_intent_types": list(search_plan.intent_types),
            "exploration_intents": search_plan.exploration_intents,
            "intent_validation_status": search_plan.intent_validation_status,
            "intent_repairs": list(search_plan.intent_repairs),
            "intent_validation_issues": list(search_plan.intent_validation_issues),
            "coverage_floor_requested": list(optimizer_diagnostics.get("coverage_floor_requested", ())),
            "coverage_floor_admitted": list(optimizer_diagnostics.get("coverage_floor_admitted", ())),
            "admission_strategy": optimizer_diagnostics.get("admission_strategy", "legacy"),
            "physical_acquisition_policy": DEFAULT_PHYSICAL_ACQUISITION_POLICY.to_dict(),
            "mas_review": mas_review_payload,
            "search_preset": search_preset or "custom",
            "mas_execution_status": mas_execution_status,
            "mas_requested_mode": scenario.mas.mode,
            "mas_failure": mas_failure,
            "mas_agent_count": (
                live_mas.provenance.get("agent_count", 0)
                if live_mas is not None
                else offline_typed_mas.provenance.get("agent_count", 0)
                if offline_typed_mas is not None
                else 3 if scenario.mas.mode == "live" else 0
            ),
            "mas_agent_names": (
                live_mas.provenance.get("agent_names", [])
                if live_mas is not None
                else offline_typed_mas.provenance.get("agent_names", [])
                if offline_typed_mas is not None
                else ["production_planner", "injection_planner", "coordinator"] if scenario.mas.mode == "live" else []
            ),
            "mas_max_iterations": scenario.mas.max_iterations,
            "mas_max_retries": scenario.mas.max_retries,
            "mas_coordination": (
                live_mas.coordination
                if live_mas is not None
                else offline_typed_mas.coordination
                if offline_typed_mas is not None
                else {}
            ),
            "reference_candidate": {
                "injected": reference_candidate is not None,
                "candidate_id": reference_candidate.candidate_id if reference_candidate else None,
                "candidate_state": reference_candidate.candidate_state if reference_candidate else "UNAVAILABLE",
                "challenger_budget_consumed": False,
                "selected_well_slot_consumed": False,
                "beam_ranked": False,
                "automatic_promotion": False,
                "predicted_evaluation_status": reference_payload.get("predicted_evaluation_status"),
                "predicted_evaluation_error": reference_payload.get("predicted_evaluation_error"),
            },
        }
    )
    optimizer_diagnostics["candidate_pool"] = _candidate_pool_payload(
        decision.history,
        reference_candidate,
    )
    optimizer_diagnostics["budget_accounting"] = {
        "requested_evaluation_budget": scenario.optimizer.total_evaluation_budget,
        "effective_evaluation_budget": search_plan.budget.total_evaluation_budget,
        "search_preset": search_preset or "custom",
        "generated_candidates": optimizer_diagnostics["generated_candidates"],
        "unique_candidates_after_dedup": optimizer_diagnostics["unique_candidates_after_dedup"],
        "candidates_admitted_to_evaluation": optimizer_diagnostics["candidates_admitted_to_evaluation"],
        "baseline_evaluations": 1,
        "evaluated_challengers": max(0, optimizer_diagnostics["evaluation_budget_used"] - 1),
        "surrogate_calls": optimizer_diagnostics["sent_to_provider"],
        "official_chdd_calls": optimizer_diagnostics["chdd_evaluated"],
        "cache_hits": optimizer_diagnostics["cache_hits"],
        "beam_width": scenario.optimizer.beam_width,
        "iterations": scenario.optimizer.iterations,
        "max_discrete_candidates": search_plan.budget.max_discrete_candidates,
        "max_selected_wells": search_plan.budget.max_selected_wells,
        "max_regions": search_plan.budget.max_regions,
        "candidate_wells_considered": list(optimizer_diagnostics.get("candidate_wells_considered", ())),
        "candidate_stage_counts": dict(optimizer_diagnostics.get("candidate_stage_counts", {})),
        "coverage_floor_requested": list(optimizer_diagnostics.get("coverage_floor_requested", ())),
        "coverage_floor_admitted": list(optimizer_diagnostics.get("coverage_floor_admitted", ())),
        "floor_generated": optimizer_diagnostics.get("floor_generated", 0),
        "floor_admitted": optimizer_diagnostics.get("floor_admitted", 0),
        "mas_generated": optimizer_diagnostics.get("mas_generated", 0),
        "mas_unique_additions": optimizer_diagnostics.get("mas_unique_additions", 0),
        "admission_strategy": optimizer_diagnostics.get("admission_strategy", "legacy"),
        "multiwell_candidates": sum(
            value
            for key, value in optimizer_diagnostics.get("candidate_stage_counts", {}).items()
            if key in {"pair", "triplet", "region"}
        ),
        "budget_exhausted": optimizer_diagnostics["budget_exhausted"],
        "reference_candidate_injected": reference_candidate is not None,
        "reference_candidate_id": reference_candidate.candidate_id if reference_candidate else None,
        "reference_challenger_budget_consumed": False,
        "reference_selected_well_slot_consumed": False,
        "reference_beam_ranked": False,
        "reference_surrogate_evaluation_outside_budget": bool(
            reference_payload.get("predicted_evaluation_attempted", False)
        ),
    }
    optimizer_diagnostics["generated_candidates_by_family"] = dict(
        optimizer_diagnostics.get("generated_candidates_by_family")
        or optimizer_diagnostics.get("event_counts", {})
    )
    if not collect_performance and not scenario.mas.enabled:
        # Keep the established deterministic offline report stable. Acceptance
        # runners opt in when wall-clock measurements are part of the evidence.
        optimizer_diagnostics.pop("phase_timings", None)
        optimizer_diagnostics.pop("candidates_per_second", None)
    baseline_evaluation = decision.baseline_evaluation or decision.history[0]
    ranked_evaluations = sorted(
        decision.history,
        key=lambda item: (
            0 if item.status.value == "scored" else 1,
            -(item.risk_adjusted_score if item.status.value == "scored" else float("-inf")),
            item.candidate.candidate_id,
        ),
    )
    top_evaluations = []
    seen_candidate_ids: set[str] = set()
    for evaluation in ranked_evaluations:
        if evaluation.candidate.candidate_id in seen_candidate_ids:
            continue
        seen_candidate_ids.add(evaluation.candidate.candidate_id)
        top_evaluations.append(evaluation)
        if len(top_evaluations) >= scenario.artifacts.top_k:
            break

    optimizer_diagnostics["physical_acquisition"] = build_physical_acquisition_diagnostic(
        [evaluation.candidate.candidate_id for evaluation in decision.history]
    )

    run_dir = scenario.artifacts.output_root / scenario.effective_run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    schedule_path = run_dir / scenario.artifacts.schedule_filename
    report_path = run_dir / scenario.artifacts.report_filename
    manifest_path = run_dir / scenario.artifacts.manifest_filename

    ModelZScheduleWriter().write(decision.selected_candidate.schedule, schedule_path)
    parseback = validate_supported_schedule_parseback(decision.selected_candidate.schedule, schedule_path)
    final_profile = get_final_constraint_profile(scenario.constraints.constraint_profile_id)
    final_schedule_audit = (
        audit_final_schedule(ModelZScheduleParser().parse(schedule_path).schedule, final_profile)
        if final_profile is not None
        else None
    )
    if final_schedule_audit is not None:
        parseback["final_constraints"] = final_schedule_audit
        if not parseback["supported_subset_match"] or not final_schedule_audit["AIOS_period_only"] or not final_schedule_audit["repair_calendar_pass"]:
            raise RuntimeError("FINAL_SCHEDULE_GATE_FAILED: parse-back, AIOS period, or repair calendar mismatch")
    provider_status = {
        "name": provider.name,
        "available": status.available,
        "authoritative": status.authoritative,
        "provenance": status.provenance.value,
        "detail": status.detail,
        "blocker_id": status.blocker_id,
    }
    provider_metadata = getattr(provider, "provider_metadata", None)
    if callable(provider_metadata):
        provider_status["artifact"] = to_jsonable(provider_metadata())
    from aios_track2.mas.analytics import ScenarioAnalytics

    analytics = ScenarioAnalytics(
        scenario,
        status,
        region_map=region_map,
        baseline_evaluation=baseline_evaluation,
    )
    selected_evaluation = decision.selected_evaluation
    candidate_export_available = bool(
        parseback["readable"]
        and parseback["supported_subset_match"]
        and (
            final_schedule_audit is None
            or (
                final_schedule_audit["AIOS_period_only"]
                and final_schedule_audit["repair_calendar_pass"]
            )
        )
    )
    high_fidelity_verified = selected_evaluation.economic_value_status == "high_fidelity_verified"
    selected_candidate_state = (
        "PHYSICAL_VERIFIED"
        if high_fidelity_verified
        else "PHYSICAL_VALIDATION_REQUIRED"
        if candidate_export_available
        else "SCREENING"
    )
    optimized_summary = replace(
        RunCandidateSummary.from_evaluation(selected_evaluation, baseline_evaluation),
        candidate_state=selected_candidate_state,
    )
    baseline_chdd = baseline_evaluation.predicted_chdd_m
    optimized_chdd = optimized_summary.predicted_chdd_m
    delta_chdd = optimized_chdd - baseline_chdd if optimized_chdd is not None and baseline_chdd is not None else None
    delta_percent, delta_percent_status, uplift_percent = npv_change_percent(baseline_chdd, optimized_chdd)
    economics_payload = build_economics_payload(
        baseline_evaluation,
        selected_evaluation,
        scenario_id=scenario.scenario_id,
        repo_root=discover_repo_root(),
    )
    selected_schedule_hash = hashlib.sha256(schedule_path.read_bytes()).hexdigest()
    logical_schedule_hash = hashlib.sha256(
        json.dumps(_schedule_signature(decision.selected_candidate.schedule), separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    replay_payload = {
        **parseback,
        "semantic_status": (
            "SUPPORTED_SUBSET_PARSED_NOT_PHYSICALLY_REPLAYED"
            if parseback["supported_subset_match"]
            else "PARSEBACK_MISMATCH"
        ),
        "physical_replay_verified": False,
        "hashes": {
            "schedule_bytes_sha256": selected_schedule_hash,
            "logical_schedule_sha256": logical_schedule_hash,
        },
    }
    constraint_summary = analytics.get_constraint_summary().to_dict()
    constraint_summary.update(
        {
            "constraint_status": {
                str(key): value.value if hasattr(value, "value") else str(value)
                for key, value in selected_evaluation.constraint_report.constraint_status.items()
            },
            "unknown_constraints": list(selected_evaluation.constraint_report.unknown_constraints),
            "known_constraint_failures": to_jsonable(selected_evaluation.constraint_report.known_constraint_failures),
            "submission_feasible": selected_evaluation.constraint_report.submission_feasible,
            "trajectory_checked": selected_evaluation.constraint_report.trajectory_checked,
            "diagnostics": to_jsonable(selected_evaluation.constraint_report.diagnostics),
        }
    )
    chdd_period = (
        dict(selected_evaluation.chdd.basis.get("chdd_input_period", {}))
        if selected_evaluation.chdd is not None
        else {}
    )
    chdd_schedule_binding_pass = bool(
        selected_evaluation.chdd is not None
        and parseback["supported_subset_match"]
        and (final_schedule_audit is None or final_schedule_audit["AIOS_period_only"])
        and (not chdd_period or chdd_period.get("AIOS_period_only"))
        and selected_evaluation.chdd.basis.get("candidate_id") == selected_evaluation.candidate.candidate_id
    )
    final_constraint_pass = bool(
        high_fidelity_verified
        and final_profile is not None
        and selected_evaluation.constraint_report.submission_feasible
        and final_schedule_audit is not None
        and final_schedule_audit["AIOS_period_only"]
        and final_schedule_audit["repair_calendar_pass"]
    )
    final_chdd_available = bool(final_constraint_pass and chdd_schedule_binding_pass)
    selected_payload = CandidateSummary.from_evaluation(selected_evaluation).to_dict()
    selected_payload.update(
        {
            "candidate_state": selected_candidate_state,
            "physical_validation_candidate_export_available": candidate_export_available,
            "strict_opm_input_eligible": candidate_export_available,
            "final_constraint_pass": final_constraint_pass,
            "final_chdd_m_rub": selected_evaluation.predicted_chdd_m if final_chdd_available else None,
            "submission_approved": False,
        }
    )
    verification = {
        "provider_provenance": status.provenance.value,
        "trajectory_validated": selected_evaluation.trajectory_validated,
        "search_feasible": decision.accepted,
        "validation_ready": selected_evaluation.validation_ready,
        "high_fidelity_verified": high_fidelity_verified,
        "organizer_validation_ready": high_fidelity_verified and selected_evaluation.validation_ready,
        "not_validation_ready": not (high_fidelity_verified and selected_evaluation.validation_ready),
        "submission_ready": False,
        "candidate_state": selected_candidate_state,
        "physical_validation_candidate_export_available": candidate_export_available,
        "surrogate_unknown_does_not_block_opm_candidate_export": candidate_export_available,
        "final_submission_download_remains_fail_closed": True,
        "final_constraint_pass": final_constraint_pass,
        "final_chdd_available": final_chdd_available,
        "economic_value_status": selected_evaluation.economic_value_status,
        "submission_feasible": selected_evaluation.constraint_report.submission_feasible,
        "unknown_constraints": list(selected_evaluation.constraint_report.unknown_constraints),
        "constraint_profile_id": scenario.constraints.constraint_profile_id,
        "schedule_audit": final_schedule_audit,
        "chdd_input_period": chdd_period,
        "chdd_schedule_binding_pass": chdd_schedule_binding_pass,
    }
    fallback_trace = ToolTrace(
        AgentRole.FIELD_COORDINATOR,
        "validate_search_plan_executability",
        "fallback_used" if search_plan_resolution.fallback_used else "executable",
        {
            "initial_executable": search_plan_resolution.initial.executable,
            "fallback_used": search_plan_resolution.fallback_used,
            "fallback_reason": search_plan_resolution.fallback_reason,
            "original_allowed_events": [item.value for item in requested_search_plan.allowed_events],
            "effective_allowed_events": [item.value for item in search_plan.allowed_events],
            "original_candidate_wells": list(requested_search_plan.candidate_wells),
            "effective_candidate_wells": list(search_plan.candidate_wells),
            "research_priors_are_constraints": False,
        },
    )
    mas_result_traces = (
        live_mas.traces
        if live_mas is not None
        else offline_typed_mas.traces
        if offline_typed_mas is not None
        else ()
    )
    trace_objects = mas_failure_traces + mas_result_traces + mas_review_trace + decision.traces
    if search_plan_resolution.fallback_used:
        trace_objects += (fallback_trace,)
    if live_mas is not None:
        mas_contract = {
            "requested_provider": scenario.mas.llm_provider,
            "resolved_provider": live_mas.provenance.get("reported_provider") or live_mas.provenance.get("provider"),
            "fallback_used": bool(live_mas.provenance.get("fallback_used", False)),
            "fallback_reason": live_mas.provenance.get("fallback_reason"),
            "agent_roles": ["production_planner", "injection_planner", "coordinator"],
            "intent_validation": search_plan.to_dict().get("intent_validation", {}),
            "compiled_search_plan": search_plan.to_dict(),
        }
        trace_objects = tuple(
            ToolTrace(
                trace.role,
                trace.tool,
                trace.outcome,
                {**trace.details, "mas_contract": mas_contract},
            )
            for trace in trace_objects
        )
    elif offline_typed_mas is not None:
        typed_contract = {
            "execution_status": "OFFLINE_TYPED",
            "agent_roles": ["production_planner", "injection_planner", "coordinator"],
            "typed_messages": ["ProductionSearchIntent", "InjectionSearchIntent", "CoordinatorDecision"],
            "llm_calls": 0,
            "numerical_authority": "existing deterministic compiler/optimizer",
        }
        trace_objects = tuple(
            ToolTrace(
                trace.role,
                trace.tool,
                trace.outcome,
                {**trace.details, "mas_contract": typed_contract},
            )
            for trace in trace_objects
        )
    all_traces = tuple(trace.to_dict() for trace in trace_objects)
    mas_decision_payload = (
        live_mas.coordinator.to_dict()
        if live_mas is not None
        else offline_typed_mas.coordinator.to_dict()
        if offline_typed_mas is not None
        else {
            "status": "OFFLINE_FALLBACK" if mas_failure else "MAS_OFF",
            "live_failure": mas_failure,
        }
    )
    if live_mas is not None:
        mas_decision_payload["coordination"] = live_mas.coordination
    elif offline_typed_mas is not None:
        mas_decision_payload["coordination"] = offline_typed_mas.coordination
    if mas_review_payload:
        mas_decision_payload["review"] = mas_review_payload
    decision_explanation = build_decision_explanation(
        scenario,
        baseline_evaluation,
        selected_evaluation,
        provider_status,
        search_plan.to_dict(),
        optimizer_diagnostics,
        mas_decision=mas_decision_payload,
    )
    scenario_inspector = build_scenario_inspector(
        scenario,
        provider_status=provider_status,
        search_profile=scenario.optimizer.search_profile.value,
    )
    run_timestamp = datetime.now(timezone.utc).isoformat() if (live_mas is not None or offline_typed_mas is not None or mas_failure or collect_performance) else ""
    report_mode = (
        "live_mas"
        if live_mas is not None
        else "offline_typed_mas"
        if offline_typed_mas is not None
        else "offline_fallback"
        if mas_failure
        else decision.mode
    )
    mas_provenance = (
        live_mas.provenance
        if live_mas is not None
        else offline_typed_mas.provenance
        if offline_typed_mas is not None
        else {}
        if scenario.mas.mode == "offline_deterministic" and mas_failure is None
        else {
            "status": "LIVE_FAILED_OFFLINE_FALLBACK" if mas_failure else "MAS_OFF",
            "provider": scenario.mas.llm_provider if scenario.mas.mode == "live" else "deterministic",
            "requested_model": scenario.mas.llm_model if scenario.mas.mode == "live" else None,
            "requested_provider": scenario.mas.llm_provider if scenario.mas.mode == "live" else None,
            "fallback_used": bool(mas_failure),
            "fallback_reason": mas_failure.get("code") if mas_failure else None,
        }
    )
    mas_diagnostics = (
        live_mas.diagnostics
        if live_mas is not None
        else offline_typed_mas.diagnostics
        if offline_typed_mas is not None
        else {}
        if scenario.mas.mode == "offline_deterministic" and mas_failure is None
        else {
            "status": "LIVE_FAILED_OFFLINE_FALLBACK" if mas_failure else "MAS_OFF",
            "llm_calls": live_mas_runner.total_calls if live_mas_runner is not None else 0,
            "tool_calls": live_mas_runner.total_tool_calls if live_mas_runner is not None else 0,
            "agent_count": 0,
            "max_iterations": scenario.mas.max_iterations,
            "max_retries": scenario.mas.max_retries,
            "failure": mas_failure,
        }
    )
    code_head, code_dirty, code_diff_hash = _repository_provenance(discover_repo_root())
    report = OptimizationRunReport(
        schema_version="aios.track2.run-report.v1",
        run_id=scenario.effective_run_id,
        scenario_id=scenario.scenario_id,
        objective=scenario.objective,
        mode=report_mode,
        accepted_by_pipeline=decision.accepted,
        selected=selected_payload,
        baseline=CandidateSummary.from_evaluation(baseline_evaluation).to_dict(),
        optimized=optimized_summary,
        baseline_chdd_m=baseline_chdd,
        optimized_chdd_m=optimized_chdd,
        delta_chdd_m=delta_chdd,
        delta_chdd_percent=delta_percent,
        delta_percent_status=delta_percent_status,
        uplift_percent=uplift_percent,
        baseline_economic_value_status=baseline_evaluation.economic_value_status,
        optimized_economic_value_status=decision.selected.economic_value_status,
        economic_authority="official-organizer-python",
        economic_configuration=evaluator.chdd.effective_configuration(),
        optimization_horizon={
            "start": scenario.optimization_horizon.start.isoformat(),
            "months": scenario.optimization_horizon.months,
            "end": scenario.optimization_horizon.end.isoformat(),
        },
        evaluation_horizon={
            "start": scenario.evaluation_horizon.start.isoformat(),
            "months": scenario.evaluation_horizon.months,
            "end": scenario.evaluation_horizon.end.isoformat(),
        },
        verification=verification,
        top_candidates=tuple(RunCandidateSummary.from_evaluation(item, baseline_evaluation) for item in top_evaluations),
        diagnostics=optimizer_diagnostics,
        constraint_summary=constraint_summary,
        provider_status=provider_status,
        provider_invocation_count=getattr(provider, "invocation_count", None),
        search_plan=search_plan.to_dict(),
        region_map=region_map.to_dict(),
        traces=all_traces,
        artifact={"schedule": str(schedule_path), "report": str(report_path), "manifest": str(manifest_path)},
        schedule_parseback=parseback,
        flags={
            "high_fidelity_verified": high_fidelity_verified,
            "organizer_validation_ready": high_fidelity_verified and selected_evaluation.validation_ready,
            "not_validation_ready": not (high_fidelity_verified and selected_evaluation.validation_ready),
            "submission_ready": False,
            "physical_validation_candidate_export_available": candidate_export_available,
            "surrogate_unknown_does_not_block_opm_candidate_export": candidate_export_available,
            "final_submission_download_remains_fail_closed": True,
            "search_feasible": decision.accepted,
            "validation_ready": selected_evaluation.validation_ready,
            "trajectory_validated": selected_evaluation.trajectory_validated,
            "numerical_runtime_hardened": True,
            "core_integration_ready": True,
            "sparse_hierarchical_optimizer_ready": True,
            "harness_domain_boundary_ready": True,
            "core_ready": True,
            "optimizer_ready": True,
            "historical_priors_ready": True,
            "search_plan_executability_ready": True,
            "live_llm_ready": live_mas is not None,
            "mas_ready": live_mas is not None or offline_typed_mas is not None,
            "live_llm_provider_ready": live_mas is not None,
            "real_llm_mas_ready": live_mas is not None,
            "experiment_api_ready": True,
            "experiment_ui_ready": True,
            "team_surrogate_slot_ready": True,
            "team_surrogate_provider_ready": provider.name == "team_surrogate" and status.available,
            "real_surrogate_inference_ready": provider.name == "team_surrogate" and status.available,
            "real_surrogate_e2e_ready": provider.name == "team_surrogate" and selected_evaluation.trajectory_validated and decision.accepted,
            "polza_live_smoke_passed": False,
            "submission_feasible": selected_evaluation.constraint_report.submission_feasible,
            "MAS_PHYSICAL_VALUE_SUPPORTED": DEFAULT_PHYSICAL_ACQUISITION_POLICY.mas_physical_value_supported,
            "MULTIWELL_PRODUCTION_READY": DEFAULT_PHYSICAL_ACQUISITION_POLICY.multiwell_production_ready,
            "PHYSICALLY_CALIBRATED_ACQUISITION_READY": DEFAULT_PHYSICAL_ACQUISITION_POLICY.physically_calibrated_acquisition_ready,
            "PRODUCTION_SEARCH_READY": DEFAULT_PHYSICAL_ACQUISITION_POLICY.production_search_ready,
        },
        limitations=(
            "Run is not high-fidelity verified unless high_fidelity_verified is true.",
            "Validation-ready means the project contract and configured constraints passed; it is not organizer submission validation.",
            "Research observations are future optimizer priors, not hard constraints.",
            "Spatial regions are search groupings, not hydrodynamic connectivity claims.",
            "Live MAS failure, when present, is recorded and uses the deterministic coverage floor; it is not reported as a successful live result.",
        ),
        alternatives_considered=decision.alternatives_considered,
        explanation=decision.explanation,
        warnings=(
            "Run is not high-fidelity verified unless high_fidelity_verified is true.",
            "Historical Model Z control statistics are future optimizer priors, not hard constraints.",
        ) + (("Live MAS failed; deterministic coverage floor was used. See LIVE_FAILED and OFFLINE_FALLBACK trace entries.",) if mas_failure else ()),
        timestamp=run_timestamp,
        scenario_config_hash=_scenario_config_hash(scenario),
        seed=scenario.optimizer.seed,
        runtime_ms=(perf_counter() - started) * 1000.0 if (live_mas is not None or offline_typed_mas is not None or mas_failure or collect_performance) else None,
        schedule_hash=logical_schedule_hash,
        mas_enabled=live_mas is not None,
        llm_provenance=mas_provenance,
        llm_diagnostics=mas_diagnostics,
        mas_decision=mas_decision_payload,
        agent_trace=all_traces if (live_mas is not None or offline_typed_mas is not None or mas_failure) else (),
        explanation_details=decision_explanation.to_dict(),
        candidate_change_summary=decision_explanation.selected_changes,
        scenario_inspector=scenario_inspector,
        economics=economics_payload,
        replay=replay_payload,
        code_head=code_head,
        code_dirty=code_dirty,
        code_diff_hash=code_diff_hash,
        reference_candidate=reference_payload,
    )
    _write_json(report_path, report.to_dict())
    _write_json(
        manifest_path,
        {
            "run_id": scenario.effective_run_id,
            "scenario_id": scenario.scenario_id,
            "artifacts": {
                "schedule": str(schedule_path),
                "report": str(report_path),
                "manifest": str(manifest_path),
            },
            "report_schema_version": report.schema_version,
            "validation_status": report.to_dict()["validation_status"],
            "economic_configuration": report.economic_configuration,
            "optimization_horizon": report.optimization_horizon,
            "evaluation_horizon": report.evaluation_horizon,
            "source_tree": "src/aios_track2",
            "organizer_originals_modified": False,
            "official_chdd_modified": False,
            "timestamp": report.timestamp,
            "scenario_config_hash": report.scenario_config_hash,
            "seed": report.seed,
            "runtime_ms": report.runtime_ms,
            "schedule_hash": report.schedule_hash,
            "schedule_sha256": selected_schedule_hash,
            "candidate_id": selected_evaluation.candidate.candidate_id,
            "candidate_state": selected_candidate_state,
            "constraint_profile_id": scenario.constraints.constraint_profile_id,
            "constraint_profile_sha256": final_profile.sha256 if final_profile is not None else None,
            "management_start": final_profile.management_start.isoformat() if final_profile is not None else scenario.evaluation_horizon.start.isoformat(),
            "management_end_exclusive": final_profile.management_end_exclusive.isoformat() if final_profile is not None else scenario.evaluation_horizon.end.isoformat(),
            "CHDD_m_rub": selected_evaluation.predicted_chdd_m if final_chdd_available else None,
            "predicted_CHDD_m_rub": selected_evaluation.predicted_chdd_m,
            "CHDD_status": "FINAL" if final_chdd_available else "PREDICTED_NOT_FINAL",
            "CHDD_method": "OfficialChddAdapter/Official CHDD",
            "CHDD_period_start": chdd_period.get("period_start"),
            "CHDD_period_end_exclusive": chdd_period.get("period_end_exclusive"),
            "trajectory_fidelity": selected_evaluation.economic_value_status,
            "mandatory_repairs_count": len(final_profile.repairs) if final_profile is not None else 0,
            "constraint_status": constraint_summary.get("constraint_status", {}),
            "schedule_audit": final_schedule_audit,
            "chdd_input_period": chdd_period,
            "binding": {
                "candidate_id": selected_evaluation.candidate.candidate_id,
                "schedule_sha256": selected_schedule_hash,
                "CHDD_m_rub": selected_evaluation.predicted_chdd_m if final_chdd_available else None,
                "predicted_CHDD_m_rub": selected_evaluation.predicted_chdd_m,
                "predicted_CHDD_schedule_binding_pass": chdd_schedule_binding_pass,
                "final_CHDD_schedule_binding_pass": final_chdd_available,
            },
            "physical_validation_candidate": {
                "export_available": candidate_export_available,
                "strict_opm_input_eligible": candidate_export_available,
                "schedule_sha256": selected_schedule_hash,
                "candidate_id": selected_evaluation.candidate.candidate_id,
                "provenance": status.provenance.value,
                "non_final": selected_candidate_state == "PHYSICAL_VALIDATION_REQUIRED",
            },
            "final_constraint_pass": final_constraint_pass,
            "final_chdd_available": final_chdd_available,
            "submission_ready": False,
            "submission_status": f"{selected_candidate_state}_NOT_SUBMISSION_AUTHORITY",
            "economics": report.economics,
            "replay": report.replay,
            "code_head": report.code_head,
            "code_dirty": report.code_dirty,
            "code_diff_hash": report.code_diff_hash,
            "reference_candidate": report.reference_candidate,
            "candidate_pool": report.diagnostics.get("candidate_pool", {}),
            "mas_enabled": report.mas_enabled,
            "llm_provenance": report.llm_provenance,
        },
    )
    return RunResult(
        scenario.effective_run_id,
        run_dir,
        report_path,
        schedule_path,
        manifest_path,
        report,
    )


def _ensure_evaluator_contract(evaluator: CandidateEvaluator, scenario: OptimizationScenario) -> None:
    """Reject injected evaluators that would hide an explicit scenario config."""
    runtime_config = getattr(evaluator.chdd, "runtime_config", None)
    if runtime_config is None or runtime_config.to_dict() != scenario.economic.to_dict():
        raise ValueError("injected evaluator economic configuration does not match scenario")


def _repository_code_head(root: Path) -> str | None:
    """Record the product revision when the runtime is executed from a checkout."""
    return _repository_provenance(root)[0]


def _repository_provenance(root: Path) -> tuple[str | None, bool | None, str | None]:
    """Return cheap checkout provenance without making Git a runtime dependency."""
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            check=True,
            text=True,
            timeout=1.0,
        )
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None, None, None
    head = completed.stdout.strip() or None
    try:
        status = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain=v1", "--untracked-files=all"],
            capture_output=True,
            check=True,
            text=True,
            timeout=1.0,
        )
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return head, None, None

    status_text = status.stdout or ""
    relevant_untracked: list[str] = []
    relevant_status: list[str] = []
    dirty = False
    for line in status_text.splitlines():
        if len(line) < 3:
            continue
        path = line[3:].split(" -> ")[-1]
        if line[:2] != "??" or _relevant_untracked_path(path):
            dirty = True
            relevant_status.append(line)
        if line[:2] == "??" and _relevant_untracked_path(path):
            relevant_untracked.append(path)

    try:
        diff = subprocess.run(
            ["git", "-C", str(root), "diff", "HEAD", "--no-ext-diff", "--binary", "--"],
            capture_output=True,
            check=True,
            timeout=1.0,
        )
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return head, dirty, None
    digest = hashlib.sha256()
    digest.update(diff.stdout or b"")
    digest.update("\n".join(relevant_status).encode("utf-8", errors="replace"))
    for relative_path in sorted(relevant_untracked):
        path = root / relative_path
        digest.update(relative_path.encode("utf-8", errors="replace"))
        try:
            digest.update(path.read_bytes())
        except OSError:
            digest.update(b"<unreadable>")
    return head, dirty, digest.hexdigest()


def _relevant_untracked_path(path: str) -> bool:
    normalized = path.replace("\\", "/")
    return normalized.startswith(("src/", "tests/", "configs/", "experiments/")) or normalized in {
        "Dockerfile",
        "pyproject.toml",
        ".env.example",
    }


def _scenario_config_hash(scenario: OptimizationScenario) -> str:
    payload = json.dumps(to_jsonable(scenario), ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def validate_supported_schedule_parseback(schedule: ControlSchedule, path: str | Path) -> dict[str, Any]:
    parsed = ModelZScheduleParser().parse(path)
    expected = _schedule_signature(schedule)
    actual = _schedule_signature(parsed.schedule)
    realized_payload = json.dumps(actual, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    overwritten = [
        {
            "date": event.date.isoformat(),
            "well_id": event.control.well_id,
            "keyword": event.keyword,
        }
        for event in parsed.command_events
        if event.overwritten_by_later_same_date_command
    ]
    return {
        "readable": True,
        "supported_subset_match": actual == expected,
        "expected_controls": len(expected),
        "actual_controls": len(actual),
        "overwritten_same_date_commands": overwritten,
        "realized_controls": {
            "count": len(actual),
            "sha256": hashlib.sha256(realized_payload).hexdigest(),
            "preview_first": [
                {"date": item[0], "well_id": item[1], "mode": item[2], "target_rate": item[3]}
                for item in actual[:5]
            ],
            "preview_last": [
                {"date": item[0], "well_id": item[1], "mode": item[2], "target_rate": item[3]}
                for item in actual[-5:]
            ],
        },
        "source": "ModelZScheduleWriter -> ModelZScheduleParser",
    }


def _schedule_signature(schedule: ControlSchedule) -> tuple[tuple[str, str, str, float], ...]:
    return tuple(
        sorted(
            (
                step.date.isoformat(),
                control.well_id,
                control.mode.value,
                round(float(control.target_rate), 10),
            )
            for step in schedule.steps
            for control in step.controls
        )
    )


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(to_jsonable(payload), ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _mas_failure_payload(exc: BaseException) -> dict[str, Any]:
    """Serialize a live-MAS failure without leaking provider credentials."""

    details = getattr(exc, "details", {})
    return {
        "code": getattr(exc, "code", "MAS_FAILURE"),
        "type": type(exc).__name__,
        "message": sanitize_raw_output(str(exc), limit=500),
        "details": to_jsonable(details) if isinstance(details, Mapping) else {},
        "network_retry_count": int(getattr(exc, "network_retry_count", 0) or 0),
        "secret_exposed": False,
    }


def _load_reference_candidate_safely() -> tuple[ReferenceCandidate | None, str | None]:
    """Resolve the registry-backed reference without blocking normal dev runs."""

    try:
        return load_reference_candidate(discover_repo_root()), None
    except Exception as exc:  # evidence is optional for non-canonical development scenarios
        return None, f"{type(exc).__name__}: {exc}"


def _build_reference_payload(
    reference_candidate: ReferenceCandidate | None,
    reference_candidate_error: str | None,
    *,
    scenario: OptimizationScenario,
    evaluator: CandidateEvaluator,
) -> dict[str, Any]:
    """Build the score-separated reference contract without changing ranking."""

    if reference_candidate is None:
        return {
            "schema_version": "aios.track2.reference-candidate.v1",
            "candidate_id": None,
            "candidate_state": "UNAVAILABLE",
            "promotion_state": "UNAVAILABLE",
            "immutable": True,
            "predicted_score": None,
            "predicted_chdd_m": None,
            "predicted_evaluation_status": "UNAVAILABLE",
            "predicted_evaluation_error": reference_candidate_error,
            "verified_physical_score": None,
            "pool_role": "verified_reference",
            "challenger_budget_consumed": False,
            "selected_well_slot_consumed": False,
            "beam_ranked": False,
            "automatic_promotion": False,
        }

    payload = reference_candidate.to_dict()
    payload["predicted_evaluation_attempted"] = False
    if scenario.scenario_id != "baseline-real-initial-state-v1":
        payload["predicted_evaluation_status"] = "NOT_EVALUATED_NON_CANONICAL_SCENARIO"
        return payload

    payload["predicted_evaluation_attempted"] = True
    try:
        evaluation = evaluator.evaluate(reference_candidate.candidate, scenario.initial_state)
    except Exception as exc:  # CandidateEvaluator normally converts provider failures to evidence.
        payload["predicted_evaluation_status"] = "FAILED"
        payload["predicted_evaluation_error"] = f"{type(exc).__name__}: {exc}"
        return payload
    payload["predicted_evaluation_status"] = evaluation.status.value.upper()
    payload["predicted_score"] = evaluation.predicted_chdd_m
    payload["predicted_chdd_m"] = evaluation.predicted_chdd_m
    payload["predicted_evaluation_error"] = evaluation.error
    payload["predicted_economic_value_status"] = evaluation.economic_value_status
    payload["verified_physical_score"] = reference_candidate.physical_chdd
    return payload


def _candidate_pool_payload(
    history: tuple[Any, ...],
    reference_candidate: ReferenceCandidate | None,
) -> dict[str, Any]:
    """Serialize baseline, immutable reference and predicted challengers distinctly."""

    baseline = history[0] if history else None
    challengers = history[1:] if len(history) > 1 else ()
    entries: list[dict[str, Any]] = []
    if baseline is not None:
        entries.append(
            {
                "candidate_id": baseline.candidate.candidate_id,
                "candidate_state": "BASELINE",
                "pool_role": "baseline",
                "budget_consumed": True,
            }
        )
    if reference_candidate is not None:
        entries.append(
            {
                "candidate_id": reference_candidate.candidate_id,
                "candidate_state": reference_candidate.candidate_state,
                "pool_role": "verified_reference",
                "budget_consumed": False,
                "selected_well_slot_consumed": False,
                "beam_ranked": False,
                "automatic_promotion": False,
            }
        )
    entries.extend(
        {
            "candidate_id": evaluation.candidate.candidate_id,
            "candidate_state": "PREDICTED",
            "pool_role": "challenger",
            "budget_consumed": True,
        }
        for evaluation in challengers
    )
    return {
        "schema_version": "aios.track2.candidate-pool.v1",
        "reference_injected": reference_candidate is not None,
        "reference_candidate_id": reference_candidate.candidate_id if reference_candidate else None,
        "reference_consumes_challenger_budget": False,
        "reference_consumes_selected_well_slot": False,
        "reference_is_beam_ranked": False,
        "entries": entries,
    }
