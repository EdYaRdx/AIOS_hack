# Search ordering diagnostic

## Finding

The canonical generation-only probe keeps `max_selected_wells` as the
upstream scope control. With fixed `max_discrete_candidates=16`,
`total_evaluation_budget=16`, `beam_width=1`, `iterations=1`, and seed `42`,
the scope probe produced:

| Selected-well scope | Raw candidates | Unique | Generator-admitted families | Fixed-budget challenger families |
|---:|---:|---:|---|---|
| 2 | 18 | 18 | `stop=2, rate_plateau_change=14` | `stop=2, rate_plateau_change=13` |
| 5 | 45 | 45 | `stop=5, rate_plateau_change=11` | `stop=5, rate_plateau_change=10` |
| 8 | 72 | 72 | `stop=8, rate_plateau_change=8` | `stop=8, rate_plateau_change=7` |
| 12 | 108 | 108 | `stop=12, rate_plateau_change=4` | `stop=12, rate_plateau_change=3` |

Raw well-event counts are balanced at nine events per selected well. The
admitted well distribution becomes increasingly stop-heavy as scope grows:
the generator emits one `STOP` per selected active well before rate changes,
deduplicates while preserving first insertion order, then applies the first
`max_discrete_candidates` unique schedules. The optimizer then admits the
first `total_evaluation_budget - 1` challengers after the baseline.

## Interpretation

This is an observable policy effect, not evidence of a numerical optimizer bug:
the code order is deterministic and the cap is documented. It means
`max_selected_wells` controls upstream scope, while fixed-width admission and
candidate ordering materially affect action-family composition. No production
default is changed in Phase 13.1. A future search-policy change requires a
separate evidence-backed optimizer decision.

The probe remains generation-only: no surrogate, Official CHDD, strict OPM, or
external service was invoked.
