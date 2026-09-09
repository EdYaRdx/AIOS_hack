"""Research-only canonical budget curve.

This script measures the existing optimizer with a fixed two-well candidate
scope and width 16. It changes no production defaults and writes only to the
deep-system-research packet.
"""

from __future__ import annotations

from run_deep_research import dump, fresh_run, now


def main() -> int:
    budgets = (16, 32, 64, 128, 256, 512)
    rows = []
    for budget in budgets:
        rows.append(
            fresh_run(
                f"budget_curve_scope2_width16_budget{budget}",
                width=16,
                budget=budget,
                scope=2,
            )
        )
    dump(
        "budget_curve.json",
        {
            "schema_version": "aios.track2.deep-research.budget-curve.v1",
            "status": "COMPLETED_BUDGET_CURVE",
            "generated_at": now(),
            "scenario_id": "baseline-real-initial-state-v1",
            "fixed_configuration": {
                "max_selected_wells": 2,
                "max_discrete_candidates": 16,
                "seed": 42,
                "search_profile": "normal",
                "provider": "team_surrogate",
                "evidence_kind": "fresh_predicted_chdd",
            },
            "requested_budgets": list(budgets),
            "rows": rows,
            "interpretation": "The curve isolates total evaluation budget after fixing candidate scope and discrete width. It is a surrogate diagnostic, not physical or submission evidence.",
        },
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
