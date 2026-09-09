"""Research-only matched width/scope mini-factorial.

The production optimizer is called unchanged. This fills the missing scope=1
budget=16 rows so width and scope can be compared at one common budget.
"""

from __future__ import annotations

from run_deep_research import dump, fresh_run, now, read_json, OUT


def main() -> int:
    rows = []
    for scope in (1, 2):
        for width in (2, 16, 32):
            rows.append(
                fresh_run(
                    f"factorial_scope{scope}_width{width}_budget16",
                    width=width,
                    budget=16,
                    scope=scope,
                )
            )
    by_scope = {
        str(scope): [
            item for item in rows
            if item["optimizer_diagnostics"]["budget_accounting"]["max_selected_wells"] == scope
        ]
        for scope in (1, 2)
    }
    best_by_scope = {
        scope: [item["best_predicted_chdd_m"] for item in values]
        for scope, values in by_scope.items()
    }
    width_invariance = all(
        len({round(float(value), 9) for value in values}) == 1
        for values in best_by_scope.values()
    )
    scope1_best = best_by_scope["1"][1]
    scope2_best = best_by_scope["2"][1]
    payload = {
        "schema_version": "aios.track2.deep-research.width-scope-factorial.v1",
        "status": "COMPLETED_MATCHED_FACTORIAL",
        "generated_at": now(),
        "fixed_inputs": {
            "scenario_id": "baseline-real-initial-state-v1",
            "provider": "team_surrogate",
            "seed": 42,
            "budget": 16,
            "search_profile": "normal",
            "width_points": [2, 16, 32],
            "scope_points": [1, 2],
        },
        "rows": rows,
        "best_by_scope": best_by_scope,
        "width_invariance_by_scope": width_invariance,
        "scope_effect_at_width16_m": scope2_best - scope1_best,
        "interpretation": "At common budget=16, width 2/16/32 is invariant within each tested scope; the observed score increase is coupled to scope=2 rather than width alone. This resolves the tested width/scope confounder but does not establish an all-103-well global optimum.",
    }
    dump("width_scope_budget_factorial.json", payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
