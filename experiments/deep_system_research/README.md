# Deep system research packet

This directory is a research-only evidence packet for AIOS Track 2. It does
not change production defaults, organizer originals, BLIND, surrogate weights,
Strict OPM, or submission claims.

Run the reproducible collector from the repository root:

```powershell
.venv\Scripts\python.exe experiments/deep_system_research/run_deep_research.py
```

The initial bounded response/interaction sweep is a separate, deliberately
expensive research run:

```powershell
.venv\Scripts\python.exe experiments/deep_system_research/run_response_map_sweep.py
```

It evaluates 20 fixed wells on an initial three-point matched grid, then scores
10 pairs and 10 triplets from the top five single-well responses. Complete the
finite normal-profile generator grid for the same fixed scope with:

```powershell
.venv\Scripts\python.exe experiments/deep_system_research/complete_response_map.py
```

The completion currently records 164 finite single-well proposals across the
20-well scope, including full H14 well6 and EC95 well76 neighborhoods. This is
complete for the emitted finite generator grid, not an all-103-well or
continuous-control map. Its outputs are `single_well_response_map.json`,
`h14_neighborhood.json`, `well76_neighborhood.json`, and
`multiwell_interactions.json`. These are provisional surrogate/Official CHDD
measurements; they are not strict-OPM evidence and are not production search
defaults.

Run the fixed-scope total-budget curve separately:

```powershell
.venv\Scripts\python.exe experiments/deep_system_research/run_budget_curve.py
```

It measures budgets 16, 32, 64, 128, 256, and 512 at width 16 and a fixed
two-well scope. Width, candidate scope, and evaluation budget remain separate
factors in the interpretation.

Fill the matched width/scope mini-factorial with:

```powershell
.venv\Scripts\python.exe experiments/deep_system_research/run_width_scope_factorial.py
```

This compares widths 2, 16, and 32 at budget 16 for scopes 1 and 2.

Run the offline typed MAS contract matrix with:

```powershell
.venv\Scripts\python.exe experiments/deep_system_research/run_offline_mas_ablation.py
```

It is an A-H compiler-boundary control with zero external LLM calls. It does
not replace the live role-ablation requirement and therefore does not raise
`MAS_ABLATIONS_COMPLETE`.

The packet separates:

- fresh local surrogate/Official CHDD measurements;
- historical Phase 10 MAS records;
- current API/UI/CLI path smoke;
- stored provisional H14 physical evidence;
- current Strict OPM capability and blockers.

Start with `final_research_report.md`, then inspect `hypothesis_register.json`,
`product_path_parity.json`, `mas_root_cause.json`, and
`strict_opm_capability.json`, and the four required adversarial reviews
(`adversarial_review_optimization.md`, `adversarial_review_physics.md`,
`adversarial_review_ml.md`, `adversarial_review_judge.md`). `BLOCKED` and
`INCONCLUSIVE` are intentional evidence states, not failures hidden by a
summary.
