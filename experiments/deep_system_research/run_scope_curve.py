"""Research-only well-scope score curve.

The production optimizer is called unchanged.  Every row uses the same
scenario, provider, seed, search profile, discrete width, and evaluation
budget; only max_selected_wells changes.  Outputs stay in this research
packet and are deliberately not used to change production defaults.
"""

from __future__ import annotations

import json

from run_deep_research import OUT, fresh_run, now


def main() -> int:
    rows = []
    for scope in (2, 5, 8, 12, 16, 24):
        row = fresh_run(
            f"scope-curve-scope{scope}-width16-budget16",
            width=16,
            budget=16,
            scope=scope,
            seed=42,
        )
        accounting = row["optimizer_diagnostics"]["budget_accounting"]
        rows.append({
            **row,
            "scope": scope,
            "generated_candidates": row["optimizer_diagnostics"]["generated_candidates"],
            "unique_candidates": row["optimizer_diagnostics"]["unique_candidates_after_dedup"],
            "admitted_candidates": row["optimizer_diagnostics"]["candidates_admitted_to_evaluation"],
            "evaluated_challengers": accounting.get("evaluated_challengers"),
        })
    payload = {
        "schema_version": "aios.track2.deep-research.well-scope-score-curve.v1",
        "status": "COMPLETED_MATCHED_SCOPE_SCORE_CURVE",
        "generated_at": now(),
        "fixed_inputs": {
            "scenario_id": "baseline-real-initial-state-v1",
            "provider": "team_surrogate",
            "seed": 42,
            "search_profile": "normal",
            "max_discrete_candidates": 16,
            "total_evaluation_budget": 16,
            "beam_width": 1,
            "iterations": 1,
            "scope_points": [2, 5, 8, 12, 16, 24],
        },
        "rows": rows,
        "interpretation": (
            "This is a matched predicted-CHDD scope curve. It measures the "
            "existing optimizer boundary only; it is not physical evidence "
            "and does not authorize a production scope change."
        ),
        "limitations": [
            "One seed and one provisional team-surrogate artifact.",
            "The current finite candidate generator and one-step beam are held fixed.",
            "No Strict OPM replay was attempted.",
        ],
    }
    (OUT / "well_scope_score_curve.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": payload["status"],
        "rows": [
            {
                "scope": row["optimizer_diagnostics"]["budget_accounting"]["max_selected_wells"],
                "best_predicted_chdd_m": row["best_predicted_chdd_m"],
                "delta_predicted_chdd_m": row["delta_predicted_chdd_m"],
                "selected_wells": row["selected_wells"],
                "generated_candidates": row["optimizer_diagnostics"]["generated_candidates"],
                "unique_candidates": row["optimizer_diagnostics"]["unique_candidates_after_dedup"],
                "admitted_candidates": row["optimizer_diagnostics"]["candidates_admitted_to_evaluation"],
                "evaluated_challengers": row["optimizer_diagnostics"]["budget_accounting"].get("evaluated_challengers"),
            }
            for row in rows
        ],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
