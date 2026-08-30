# Optimizer Search Contract

Phase 4D adds a small, typed control layer around the existing sparse
hierarchical optimizer.

## SearchPlan executability

`SearchPlan` validation answers whether the JSON and identifiers are valid.
`assess_search_plan_executability` answers a second question: whether the
plan has at least one supported local candidate family for a mutable well.
For example, a producer regional event with no producer regional factors is a
valid intent but is not executable.

`optimize_scenario` keeps the original compiled plan and MAS provenance. If it
is not executable, it applies one deterministic `rate_plateau_change`
fallback, preserving selected wells when possible and otherwise selecting
mutable baseline wells. There is no second LLM call. Both plans, the reason,
and the final typed diagnostic are written to the run report and trace.

## Historical priors

`HistoricalSearchPriors` is based on the supported `ModelZScheduleParser`
view of `Model_Z_sch.inc`. The reproducible calculation is:

```text
python experiments/analyze_model_z_control_history.py
```

The source period starts at `2007-01-01` and currently ends at `2025-08-01`:
224 monthly steps, 103 declared wells, producer changes of `5/10/15`, and
injector changes of `5/10/15/20/25` in the period-specific changed samples.
The complete same-mode audit contains 31,197 pairs, of which 30,788 are
unchanged and 409 changed. The utility reports both scopes explicitly.

These observations are search evidence only. They do not constrain rates,
well modes, physics, or CHDD validation.

## Profiles

The default profile is `normal`. Deltas are magnitudes; the generator proposes
both signs when the resulting rate is valid.

| Profile | Producer deltas | Injector deltas |
|---|---|---|
| `conservative` | `+/-5` | `+/-5, +/-10` |
| `normal` | `+/-5, +/-10` | `+/-5, +/-10, +/-15, +/-20` |
| `wide` | `+/-5, +/-10` | `+/-5, +/-10, +/-15, +/-20, +/-25` |

Profiles and optional custom delta lists are scenario configuration. The
legacy `rate_step` remains accepted and is preferred in ordering when it is
already part of the selected profile.

Technical feasibility remains owned by `ConstraintEngine`; official economic
 scoring remains owned by `OfficialChddAdapter`.
