from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from aios_track2.domain import Candidate, ControlSchedule, Provenance, ScheduleStep, WellControl, WellMode
from aios_track2.mas import (
    InjectionSearchIntent,
    ProductionSearchIntent,
    SearchIntentKind,
    SearchIntentPayload,
    build_evidence_fixed_intents,
)
from aios_track2.optimization import (
    BeamSearchConfig,
    HierarchicalCandidateGenerator,
    SearchBudget,
    SearchEventType,
    SearchPlan,
)
from aios_track2.runtime import load_optimization_scenario, optimize_scenario


def _candidate() -> Candidate:
    schedule = ControlSchedule(
        (
            ScheduleStep(
                date(2025, 1, 1),
                (
                    WellControl("P1", WellMode.PRODUCER, 50.0),
                    WellControl("P2", WellMode.PRODUCER, 20.0),
                    WellControl("P3", WellMode.PRODUCER, 30.0),
                ),
            ),
        ),
        provenance=Provenance.SYNTHETIC_MOCK,
    )
    return Candidate("seed", schedule)


def test_intent_contract_is_typed_and_rejects_numeric_controls() -> None:
    payload = SearchIntentPayload(intent_type=SearchIntentKind.EXPLORE, exploration=True)
    intent = payload.to_intent(ProductionSearchIntent)

    assert intent.intent_type is SearchIntentKind.EXPLORE
    assert intent.exploration is True
    with pytest.raises(ValidationError):
        SearchIntentPayload.model_validate({"target_rate": 200.0})


def test_evidence_fixed_policy_returns_bounded_role_intents_without_rates() -> None:
    fixed = build_evidence_fixed_intents(ProductionSearchIntent(), InjectionSearchIntent())

    assert len(fixed) == 6
    assert [item.intent_type for item in fixed] == [
        SearchIntentKind.PRODUCTION_ADJUSTMENT,
        SearchIntentKind.INJECTION_BALANCE,
        SearchIntentKind.EXPLORE,
        SearchIntentKind.SHUT_TEST,
        SearchIntentKind.EXPLORE,
        SearchIntentKind.SHUT_TEST,
    ]
    assert all(not hasattr(item, "target_rate") for item in fixed)
    assert all(item.exploration for item in fixed[2:])


def test_balanced_policy_respects_cap_and_admits_multiwell_candidates() -> None:
    plan = SearchPlan(
        allowed_events=(SearchEventType.STOP, SearchEventType.RATE_PLATEAU_CHANGE),
        budget=SearchBudget(max_discrete_candidates=8, max_selected_wells=3),
        diversity_strategy="balanced_multiwell",
        multiwell_enabled=True,
    )
    generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(
            rate_step=5.0,
            regional_factors=(),
            diversity_strategy="balanced_multiwell",
            multiwell_enabled=True,
            max_discrete_candidates=8,
            max_selected_wells=3,
        ),
        search_plan=plan,
    )

    candidates = generator.neighbors(_candidate())
    stage_counts = generator.last_stage_counts

    assert len(candidates) == 8
    assert generator.last_unique_count >= len(candidates)
    assert sum(stage_counts.values()) == len(candidates)
    assert stage_counts["pair"] > 0
    assert stage_counts["triplet"] > 0
    assert any(len(item.metadata["events"]) == 2 for item in candidates)
    assert any(len(item.metadata["events"]) == 3 for item in candidates)
    assert len({item.candidate_id for item in candidates}) == len(candidates)


def test_balanced_policy_is_deterministic_and_legacy_remains_default() -> None:
    config = BeamSearchConfig(rate_step=5.0, regional_factors=())
    assert config.diversity_strategy == "legacy"
    assert config.multiwell_enabled is False

    plan = SearchPlan(
        allowed_events=(SearchEventType.STOP, SearchEventType.RATE_PLATEAU_CHANGE),
        budget=SearchBudget(max_discrete_candidates=8, max_selected_wells=3),
        diversity_strategy="balanced_multiwell",
        multiwell_enabled=True,
    )
    first = HierarchicalCandidateGenerator(config=BeamSearchConfig(
        rate_step=5.0,
        regional_factors=(),
        diversity_strategy="balanced_multiwell",
        multiwell_enabled=True,
        max_discrete_candidates=8,
        max_selected_wells=3,
    ), search_plan=plan).neighbors(_candidate())
    second = HierarchicalCandidateGenerator(config=BeamSearchConfig(
        rate_step=5.0,
        regional_factors=(),
        diversity_strategy="balanced_multiwell",
        multiwell_enabled=True,
        max_discrete_candidates=8,
        max_selected_wells=3,
    ), search_plan=plan).neighbors(_candidate())

    assert [item.metadata["events"] for item in first] == [item.metadata["events"] for item in second]
    assert [item.schedule for item in first] == [item.schedule for item in second]


def test_offline_evidence_preset_uses_typed_policy_without_llm() -> None:
    scenario = load_optimization_scenario("configs/phase1.known_stub.json")

    result = optimize_scenario(scenario, search_preset="evidence_fixed_mas")
    payload = result.to_dict()

    assert payload["mas_enabled"] is False
    assert payload["search_plan"]["intent_types"] == [
        "production_adjustment",
        "injection_balance",
        "explore",
        "shut_test",
        "explore",
        "shut_test",
    ]
    assert payload["optimizer_diagnostics"]["mas_search_intent_policy"] == "evidence_fixed"
    assert payload["optimizer_diagnostics"]["search_plan_fallback_used"] is False
