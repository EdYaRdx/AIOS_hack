# Phase 10 canonical search-width audit

This package records a deterministic offline audit of the canonical
`baseline-real-initial-state-v1` run. It uses the existing
`team_surrogate` artifact only as a provisional trajectory predictor. It does
not change the artifact, optimizer semantics, Official CHDD, or organizer
originals, and it contains no model weights.

## Frozen input

| Item | Value |
| --- | --- |
| Scenario | `experiments/campaign/configs/baseline_real_initial_state_v1.json` |
| Scenario SHA-256 | `e983c85955907a5e60c85bda5f428fb62666de8016277a2e4c39c9c8f074d0e0` |
| Wells / horizon | 103 wells / 224 months from `2007-01-01` |
| Provider | `team_surrogate`, artifact `wellst-v1-ec95df7f7c95` |
| Dataset | `model-z-opm-reconciled-plus-pilot-20260902-unique01-04` |
| Seed | 42 |
| Economics | `OfficialChddAdapter` / `official-organizer-python` |
| Physical reference | strict OPM + Official CHDD `11773.948156824054`, separately tracked |

## Current search formula

For the canonical scenario, `SearchPlanCompiler` supplies a field-wide plan
with no explicit candidate-well list, no target regions, and a 224-month
window beginning on `2007-01-01`. The generator then:

1. selects all controls allowed by the plan, sorts by priority, mode, current
   rate and well id, and keeps `max_selected_wells`;
2. emits one `STOP` proposal per selected active control;
3. emits `RATE_PLATEAU_CHANGE` proposals for both signs of each role-specific
   delta. The current injector deltas are `5, 10, 15, 20`; the current
   producer deltas are `5, 10`;
4. applies each proposal across the plan window;
5. deduplicates by schedule fingerprint and admits only the first
   `max_discrete_candidates` schedules;
6. evaluates the baseline first, then admitted challengers, subject to
   `total_evaluation_budget`.

The current canonical values are `beam_width=1`, `iterations=1`,
`max_selected_wells=1`, `max_discrete_candidates=2`, and requested evaluation
budget `256`. The selected control is injector well `6`, so the raw pool is
one stop plus eight rate changes: nine candidates. Only two challengers are
admitted; the baseline is a separate evaluation. The requested evaluation
budget is therefore not a candidate-pool width.

## Sweep design

Stage 1 keeps generation unchanged and raises only the discrete admission cap
to evaluate 2, 4, 8, or all 9 current-pool challengers. Stage 3 uses existing
knobs only: `max_selected_wells=2` and cap 16, then `max_selected_wells=4`
and cap 32. `beam_width`, `iterations`, horizon, seed, role deltas and
provider artifact remain unchanged. Width 64 was not run because width 32
already reproduced the width-16 winner and no further width was justified by
the evidence.

All values in `width_sweep.jsonl` are predicted CHDD, not physical NPV. A
provider call is a trajectory-provider invocation and an Official CHDD call is
the economic evaluation; the latter remains the ranking authority. The
`top_candidates.json` file is diagnostic evidence and does not alter
production top-K ranking.

## Reproduction

The sweep was run from repository root with the project virtual environment.
Each row used a fresh output root under the ignored
`outputs/search_width_audit/` directory and the following dataclass overrides:

```python
replace(base.optimizer,
        max_selected_wells=<width-specific value>,
        max_discrete_candidates=<cap>,
        total_evaluation_budget=<effective budget>)
```

The current exact baseline used the scenario's requested budget `256` and
kept `max_discrete_candidates=2`; cap sweeps used effective budgets of
`cap + 1` so the baseline plus the requested number of challengers could be
evaluated. Width 16 and 32 used effective budgets `17` and `33` respectively.

## Interpretation boundary

The wider search improves the provisional model's predicted CHDD and changes
the selected schedule from well `6` to well `76`. The artifact reports no
uncertainty/OOD score (`uncertainty_available=false`,
`ood_status=not_available_in_single_artifact`), so this is a search-quality
signal, not evidence of physical correctness. The 224-month plateau action
and absence of uncertainty are explicit surrogate-exploitation warnings.
No strict OPM run was performed.
