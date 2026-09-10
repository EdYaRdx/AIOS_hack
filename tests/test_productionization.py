from __future__ import annotations

from datetime import date
import json
from pathlib import Path

import pytest

from aios_track2.domain import Candidate, ControlSchedule, Provenance, ScheduleStep, WellControl, WellMode
from aios_track2.mas import (
    CommitteeCandidateSetMismatch,
    ProductionSearchIntent,
    build_physical_acquisition_diagnostic,
    physical_positive_recall,
    rank_same_candidate_committee,
)
from aios_track2.optimization import BeamSearchConfig, HierarchicalCandidateGenerator, SearchBudget, SearchEventType, SearchPlan
from aios_track2.runtime import SearchPlanCompiler, load_optimization_scenario


ROOT = Path(__file__).resolve().parents[1]


def _single_well_candidate() -> Candidate:
    schedule = ControlSchedule(
        (
            ScheduleStep(
                date(2025, 1, 1),
                (WellControl("P1", WellMode.PRODUCER, 50.0),),
            ),
        ),
        provenance=Provenance.SYNTHETIC_MOCK,
    )
    return Candidate("seed", schedule)


def test_same_candidate_committee_uses_rank_and_sign_not_absolute_scale() -> None:
    scores = {
        "model_a": {"positive": 10.0, "negative": -2.0, "middle": 1.0},
        "model_b": {"positive": 0.1, "negative": -1000.0, "middle": 0.01},
        "ec95": {"positive": 100000.0, "negative": 1.0, "middle": 2.0},
    }
    ranking = rank_same_candidate_committee(scores)
    assert ranking[0].candidate_id == "positive"
    assert "ec95" not in {item.candidate_id for item in ranking}
    assert all(item.voter_count == 2 for item in ranking)

    rescaled = {
        model: {candidate: value * (1000 if model == "model_b" else 1) for candidate, value in values.items()}
        for model, values in scores.items()
    }
    assert [item.candidate_id for item in rank_same_candidate_committee(rescaled)] == [
        item.candidate_id for item in ranking
    ]


def test_same_candidate_committee_fails_closed_on_mismatched_candidate_sets() -> None:
    scores = {
        "model_a": {"candidate-1": 1.0, "candidate-2": 0.5},
        "model_b": {"candidate-1": 0.8},
    }
    with pytest.raises(CommitteeCandidateSetMismatch):
        rank_same_candidate_committee(scores)
    assert rank_same_candidate_committee(scores, allow_partial=True)


def test_physical_acquisition_diagnostic_is_advisory_and_explicitly_unavailable() -> None:
    unavailable = build_physical_acquisition_diagnostic(("candidate-1",))
    assert unavailable["status"] == "ADVISORY_UNAVAILABLE"
    assert unavailable["authority"] == "advisory_only"
    assert unavailable["final_winner_authority"] is False

    available = build_physical_acquisition_diagnostic(
        ("candidate-1", "candidate-2"),
        {"model_a": {"candidate-1": 1.0, "candidate-2": -1.0}},
    )
    assert available["status"] == "ADVISORY_AVAILABLE"
    assert available["ranked_top_k"][0]["candidate_id"] == "candidate-1"


def test_physical_corpus_recall_is_reportable_without_hardcoding_a_winner() -> None:
    corpus = json.loads(
        (ROOT / "experiments/physical_optimization_campaign/updated_physical_corpus.json").read_text(
            encoding="utf-8"
        )
    )
    scores_payload = json.loads(
        (ROOT / "experiments/physical_optimization_campaign/updated_model_scores.json").read_text(
            encoding="utf-8"
        )
    )
    model_deltas = {
        model: {row["candidate_id"]: row["predicted_delta_m"] for row in values["candidates"]}
        for model, values in scores_payload["models"].items()
    }
    ranked = rank_same_candidate_committee(model_deltas)
    positives = {
        row["candidate_id"] for row in corpus["rows"] if float(row["physical_delta_m"]) > 0
    }
    recall = physical_positive_recall(tuple(item.candidate_id for item in ranked), positives, top_k=5)
    assert 0.0 <= recall <= 1.0
    assert len(ranked) == corpus["corpus_size"]


def test_mas_intent_validation_binds_defaults_and_rejects_invalid_horizon() -> None:
    scenario = load_optimization_scenario(ROOT / "configs/phase1.known_stub.json")
    plan = SearchPlanCompiler().compile(
        scenario,
        production_intent=ProductionSearchIntent(),
    )
    assert plan.intent_validation_status == "repaired"
    assert "missing_window_bound_to_scenario_horizon" in " ".join(plan.intent_repairs)

    invalid = ProductionSearchIntent(
        start_date=date(2030, 1, 1),
        window_months=1,
    )
    with pytest.raises(ValueError, match="MAS intent validation failed"):
        SearchPlanCompiler().compile(scenario, production_intent=invalid)


def test_mas_intent_validation_normalizes_known_provider_aliases() -> None:
    scenario = load_optimization_scenario(ROOT / "configs/phase1.known_stub.json")
    plan = SearchPlanCompiler().compile(
        scenario,
        production_intent=ProductionSearchIntent(
            direction="increase_producer_liquid_rate",
            magnitude_class="typical",
        ),
    )
    assert plan.intent_validation_status == "repaired"
    assert "direction_alias_normalized:increase_producer_liquid_rate->increase" in " ".join(plan.intent_repairs)
    assert "magnitude_alias_normalized:typical->moderate" in " ".join(plan.intent_repairs)
    assert plan.to_dict()["intent_validation"]["status"] == "repaired"


def test_mas_intent_validation_normalizes_mixed_direction_from_live_provider() -> None:
    scenario = load_optimization_scenario(ROOT / "configs/phase1.known_stub.json")
    plan = SearchPlanCompiler().compile(
        scenario,
        production_intent=ProductionSearchIntent(direction="mixed"),
    )
    assert plan.intent_validation_status == "repaired"
    assert "direction_alias_normalized:mixed->both" in " ".join(plan.intent_repairs)
    assert plan.to_dict()["intent_validation"]["status"] == "repaired"


def test_mas_intent_validation_clamps_overlong_window_to_scenario_horizon() -> None:
    scenario = load_optimization_scenario(ROOT / "configs/phase1.known_stub.json")
    plan = SearchPlanCompiler().compile(
        scenario,
        production_intent=ProductionSearchIntent(
            start_date=date(2025, 1, 1),
            window_months=12,
        ),
        allow_horizon_clamp=True,
    )
    assert plan.window_months == scenario.optimization_horizon.months
    assert "window_clamped_to_scenario_horizon" in " ".join(plan.intent_repairs)


def test_mas_second_compile_keeps_explicit_horizon_clamp() -> None:
    scenario = load_optimization_scenario(ROOT / "configs/phase1.known_stub.json")
    intent = ProductionSearchIntent(start_date=date(2025, 1, 1), window_months=12)
    first = SearchPlanCompiler().compile(scenario, production_intent=intent, allow_horizon_clamp=True)
    second = SearchPlanCompiler().compile(scenario, production_intent=intent, allow_horizon_clamp=True)
    assert first.window_months == scenario.optimization_horizon.months
    assert second.window_months == scenario.optimization_horizon.months


def test_coverage_floor_preserves_stop_and_both_rate_directions() -> None:
    plan = SearchPlan(
        allowed_events=(SearchEventType.STOP, SearchEventType.RATE_PLATEAU_CHANGE),
        budget=SearchBudget(max_discrete_candidates=3, max_selected_wells=1),
        coverage_floor=True,
    )
    generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(
            iterations=1,
            regional_factors=(),
            max_discrete_candidates=3,
            max_selected_wells=1,
            coverage_floor=True,
        ),
        search_plan=plan,
    )
    candidates = generator.neighbors(_single_well_candidate())
    assert len(candidates) == 3
    assert generator.last_coverage_floor_admitted == ("stop", "rate_down", "rate_up")
    assert {item.metadata["events"][0]["event_type"] for item in candidates} == {
        "stop",
        "rate_plateau_change",
    }
    assert {item.metadata["events"][0]["rate_direction"] for item in candidates[1:]} == {"down", "up"}


def test_coverage_floor_is_generated_when_mas_allowed_events_are_empty() -> None:
    plan = SearchPlan(
        allowed_events=(),
        budget=SearchBudget(max_discrete_candidates=3, max_selected_wells=1),
        coverage_floor=True,
    )
    generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(
            iterations=1,
            regional_factors=(),
            max_discrete_candidates=3,
            max_selected_wells=1,
            coverage_floor=True,
        ),
        search_plan=plan,
    )
    candidates = generator.neighbors(_single_well_candidate())
    assert len(candidates) == 3
    assert generator.last_floor_generated == 3
    assert generator.last_floor_admitted == 3
    assert generator.last_mas_generated == 0
    assert all(item.metadata["planning_source"] == "deterministic_coverage_floor" for item in candidates)


def test_balanced_coverage_floor_survives_empty_mas_pool() -> None:
    plan = SearchPlan(
        allowed_events=(),
        budget=SearchBudget(max_discrete_candidates=3, max_selected_wells=1),
        diversity_strategy="balanced_multiwell",
        multiwell_enabled=True,
        coverage_floor=True,
    )
    generator = HierarchicalCandidateGenerator(
        BeamSearchConfig(
            iterations=1,
            regional_factors=(),
            max_discrete_candidates=3,
            max_selected_wells=1,
            diversity_strategy="balanced_multiwell",
            multiwell_enabled=True,
            coverage_floor=True,
        ),
        search_plan=plan,
    )
    candidates = generator.neighbors(_single_well_candidate())

    assert len(candidates) == 3
    assert generator.last_floor_generated == 3
    assert generator.last_floor_admitted == 3
    assert generator.last_coverage_floor_admitted == ("stop", "rate_down", "rate_up")
    assert {item.metadata["planning_source"] for item in candidates} == {"deterministic_coverage_floor"}


def test_multiwell_physical_interaction_and_incumbent_integrity_are_preserved() -> None:
    interaction = json.loads(
        (ROOT / "experiments/physical_optimization_campaign/physical_interactions.json").read_text(
            encoding="utf-8"
        )
    )
    incumbent = json.loads(
        (ROOT / "experiments/physical_optimization_campaign/physical_incumbent.json").read_text(
            encoding="utf-8"
        )
    )
    assert interaction["pair_candidate_id"] == "R1-W6-W65-RATE200-135"
    assert interaction["classification"] == "negative_interaction"
    assert incumbent["final_physical_incumbent"] == "R1-W6-RATE195"
    assert incumbent["independent_reproduction"]["passed"] is True
    assert incumbent["independent_reproduction"]["absolute_diff_m"] == 0.0
    materialization = json.loads(
        (ROOT / "experiments/physical_optimization_campaign/candidate_materialization.json").read_text(
            encoding="utf-8"
        )
    )
    by_id = {row["candidate_id"]: row for row in materialization["candidates"]}
    assert {item["well_id"] for item in by_id["R1-W6-W65-RATE200-135"]["typed_events"]} == {"6", "65"}
    assert {item["well_id"] for item in by_id["R1-EC95-STOP-5W"]["typed_events"]} == {"13", "17", "6", "65", "76"}
