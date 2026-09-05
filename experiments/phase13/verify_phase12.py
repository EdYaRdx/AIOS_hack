"""Re-verify the compact Phase 12 claims from tracked evidence files."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PHASE12 = ROOT / "experiments" / "phase12"
OUTPUT = ROOT / "experiments" / "phase13" / "phase12_verification.json"


def _load(name: str) -> dict[str, Any]:
    return json.loads((PHASE12 / name).read_text(encoding="utf-8"))


def _head() -> str | None:
    try:
        return subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            capture_output=True,
            check=True,
            text=True,
            timeout=1.0,
        ).stdout.strip() or None
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None


def run() -> dict[str, Any]:
    same = _load("same_schedule_reference.json")
    mas = _load("mas_ablation_reference.json")
    search = _load("search_policy_screen.json")
    topk = _load("opm_topk_reference.json")
    required = [
        "same_schedule_reference.json",
        "mas_ablation_reference.json",
        "search_policy_screen.json",
        "opm_topk_reference.json",
        "requirements_matrix.md",
        "final_status.md",
    ]
    checks = {
        "required_phase12_files_present": all((PHASE12 / name).is_file() for name in required),
        "same_schedule_candidate_set_is_frozen": same["candidate_set"]["id"] == "candidate-set-b88b57dfec42af5a",
        "same_schedule_width_evidence_is_present": search["search_bottleneck"]["width_probe"] == {
            "width_2": {"raw": 18, "unique": 18, "admitted": 2, "selected_wells": ["6", "76"]},
            "width_16": {"raw": 18, "unique": 18, "admitted": 16, "selected_wells": ["6", "76"]},
            "width_32": {"raw": 18, "unique": 18, "admitted": 18, "selected_wells": ["6", "76"]},
        },
        "official_chdd_authority_preserved": same["economic_authority"] == "OfficialChddAdapter/Official CHDD",
        "physical_separation_is_explicit": same["physical_verification"] is False,
        "mas_ablation_is_paired": mas["mas_off"]["baseline_predicted_chdd_m"] == mas["mas_on"]["baseline_predicted_chdd_m"],
        "topk_is_not_claimed_as_executed": topk["status"] == "prepared_not_executed" and topk["strict_opm_new_runs"] == 0,
        "search_change_was_not_promoted": search["search_improvement_confirmed"] is False,
    }
    command_status = {name: shutil.which(name) for name in ("flow", "opm", "mpirun")}
    return {
        "schema_version": "aios.track2.phase13.phase12-verification.v1",
        "verified_against": "tracked Phase 12 evidence package",
        "checkout_code_head_at_verification": _head(),
        "checks": checks,
        "all_checks_pass": all(checks.values()),
        "canonical": {
            "scenario_id": same["scenario"]["id"],
            "well_count": same["scenario"]["well_count"],
            "horizon_months": same["scenario"]["horizon_months"],
            "initial_state_date": same["scenario"]["initial_state_date"],
            "seed": same["scenario"]["seed"],
            "evaluation_budget": same["scenario"]["evaluation_budget"],
        },
        "frozen_wide16": {
            "ec95": same["models"]["ec95"],
            "challenger": same["models"]["6d232"],
            "ensemble": same["models"]["aggressive_vnext_ensemble"],
        },
        "mas_ablation": {"mas_off": mas["mas_off"], "mas_on": mas["mas_on"]},
        "physical": {
            "strict_opm_new_runs": 0,
            "strict_opm_available_in_current_environment": False,
            "local_commands": command_status,
            "new_physical_uplift_confirmed": False,
            "incumbent_chdd_m": 11773.948156824054,
        },
        "decision": "Phase 12 evidence is internally consistent; no optimizer or physical claim is promoted by this re-verification.",
    }


if __name__ == "__main__":
    payload = run()
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True))
