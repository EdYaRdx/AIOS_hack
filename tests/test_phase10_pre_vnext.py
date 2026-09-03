import hashlib
import json
from pathlib import Path

from aios_track2.api.server import ExperimentService, _html


REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ROOT = REPO_ROOT / "experiments" / "surrogate_benchmark" / "phase10_pre_vnext"


def test_canonical_scenario_is_discoverable_with_real_initial_state(tmp_path):
    service = ExperimentService(REPO_ROOT, tmp_path / "runs")

    visible = service.scenarios()
    assert {item["id"] for item in visible} == {
        "phase1-known-stub", "kt2-surrogate-demo", "baseline-real-initial-state-v1"
    }
    canonical = next(item for item in visible if item["id"] == "baseline-real-initial-state-v1")
    scenario = service.resolve_scenario(canonical["id"])

    assert scenario.provider.type == "team_surrogate"
    assert len(scenario.baseline_schedule.well_ids) == 103
    assert scenario.initial_state.date.isoformat() == "2007-01-01"
    assert scenario.optimization_horizon.months == 224


def test_ui_exposes_canonical_and_quick_demo_provenance():
    html = _html().decode("utf-8")

    assert "Canonical physical reference: strict OPM + Official CHDD = 11773.948156824054" in html
    assert "Canonical, 224 months, 103 wells, real initial state" in html
    assert "Quick Demo, 4 months, demo initial state" in html
    assert "Smoke, 1 month, demo initial state" in html
    assert "Predicted baseline CHDD" in html
    assert "Pred. baseline CHDD" in html
    assert "economic_authority" in html


def test_pre_vnext_manifest_hashes_match_compact_package():
    manifest = json.loads((PACKAGE_ROOT / "manifest.json").read_text(encoding="utf-8"))

    for filename, expected in manifest["files"].items():
        actual = hashlib.sha256((PACKAGE_ROOT / filename).read_bytes()).hexdigest()
        assert actual == expected


def test_pre_vnext_records_have_required_horizons_and_pair_count():
    ablation = [json.loads(line) for line in (PACKAGE_ROOT / "mas_ablation.jsonl").read_text(encoding="utf-8").splitlines()]
    horizons = [json.loads(line) for line in (PACKAGE_ROOT / "horizon_sensitivity.jsonl").read_text(encoding="utf-8").splitlines()]

    assert len(ablation) == 6
    assert {(row["seed"], row["mas_enabled"]) for row in ablation} == {
        (42, False), (42, True), (43, False), (43, True), (44, False), (44, True)
    }
    assert [row["horizon_months"] for row in horizons] == [12, 48, 120, 224]
    assert all(row["artifact_id"] == "wellst-v1-ec95df7f7c95" for row in ablation + horizons)
    assert all(row["initial_state_date"] == "2007-01-01" for row in ablation + horizons)
    assert all(
        all(key in row for key in ("candidates_per_second", "mas_iterations", "rejected_by_constraints", "trajectory_rejected"))
        for row in ablation + horizons
    )


def test_pairwise_analysis_and_vnext_contract_are_complete():
    pairwise = json.loads((PACKAGE_ROOT / "mas_pairwise_analysis.json").read_text(encoding="utf-8"))
    contract = (PACKAGE_ROOT / "vnext_rerun_contract.md").read_text(encoding="utf-8")

    assert [item["classification"] for item in pairwise["pairs"]] == [
        "C_DIFFERENT_SCHEDULE_DIFFERENT_SCORE",
        "A_IDENTICAL_EFFECTIVE_SCHEDULE",
        "A_IDENTICAL_EFFECTIVE_SCHEDULE",
    ]
    assert [item["comparison"] for item in pairwise["pairs"]] == [
        {
            "requested_plan_differed": True,
            "effective_search_plan_differed": True,
            "generated_candidate_space_differed": True,
            "schedule_equal": False,
            "score_equal": False,
        },
        {
            "requested_plan_differed": True,
            "effective_search_plan_differed": True,
            "generated_candidate_space_differed": False,
            "schedule_equal": True,
            "score_equal": True,
        },
        {
            "requested_plan_differed": True,
            "effective_search_plan_differed": True,
            "generated_candidate_space_differed": False,
            "schedule_equal": True,
            "score_equal": True,
        },
    ]
    assert pairwise["claim_matrix"] == {
        "MAS_FUNCTIONAL": True,
        "MAS_CHANGES_REQUESTED_PLAN": True,
        "MAS_CHANGES_EFFECTIVE_SEARCH_SPACE": True,
        "MAS_CHANGES_GENERATED_CANDIDATES": True,
        "MAS_CHANGES_SELECTED_SCHEDULE": True,
        "MAS_IMPROVES_PREDICTED_OBJECTIVE": False,
        "MAS_CONFIRMED_BENEFICIAL": False,
    }
    for required in ("103 x 224", "--artifact-path", "HYP-007", "HYP-010", "Autonomous Campaign #2"):
        assert required in contract


def test_scenario_catalog_marks_four_month_demo_as_nonphysical():
    manifest = json.loads((PACKAGE_ROOT / "manifest.json").read_text(encoding="utf-8"))
    catalog = manifest["scenario_catalog_audit"]
    demo = next(item for item in catalog["visible_scenarios"] if item["scenario_id"] == "kt2-surrogate-demo")
    canonical = next(item for item in catalog["visible_scenarios"] if item["scenario_id"] == "baseline-real-initial-state-v1")

    assert demo["horizon_months"] == 4
    assert demo["initial_state_source"] == "schedule_modes"
    assert "zero" in demo["initial_state_note"]
    assert canonical["classification"] == "CANONICAL/EVIDENCE"
    assert manifest["evidence"]["four_month_demo_only"] is True
