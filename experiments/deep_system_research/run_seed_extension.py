"""Extend the deterministic MAS comparison to two additional seeds.

This is a research-only extension. It compares the existing deterministic OFF
path with the existing evidence-fixed typed policy under the same bounded
configuration; it does not call the live LLM and does not change defaults.
"""

from __future__ import annotations

import json

from run_deep_research import ARTIFACT_ID, OUT, now, fresh_run


def main() -> int:
    rows = []
    for seed in (45, 46):
        off = fresh_run(
            f"seed-extension-off-{seed}",
            width=16,
            budget=16,
            scope=8,
            seed=seed,
        )
        fixed = fresh_run(
            f"seed-extension-fixed-mas-{seed}",
            width=16,
            budget=16,
            scope=8,
            seed=seed,
            preset="evidence_fixed_mas",
        )
        rows.extend(
            [
                {"seed": seed, "lane": "MAS_OFF", "result": off},
                {"seed": seed, "lane": "FIXED_MAS", "result": fixed},
            ]
        )
    payload = {
        "schema_version": "aios.track2.deep-research.mas-seed-extension.v1",
        "status": "COMPLETED_DETERMINISTIC_SEED_EXTENSION",
        "generated_at": now(),
        "artifact_id": ARTIFACT_ID,
        "fixed_inputs": {
            "scenario_id": "baseline-real-initial-state-v1",
            "provider": "team_surrogate",
            "search_profile": "normal",
            "width": 16,
            "total_evaluation_budget": 16,
            "max_selected_wells": 8,
            "seeds": [45, 46],
            "external_llm_calls": 0,
            "strict_opm_runs": 0,
        },
        "rows": rows,
        "interpretation": "Additional deterministic seeds extend the offline comparison only; they do not validate a live LLM MAS contract or physical benefit.",
        "limitations": [
            "The legacy live MAS records remain the historical 42/43/44 cohort.",
            "The fixed lane is the existing evidence-backed typed policy, not a production promotion.",
            "Predicted CHDD is provisional surrogate evidence.",
        ],
    }
    (OUT / "mas_seed_extension.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"status": payload["status"], "rows": rows}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
