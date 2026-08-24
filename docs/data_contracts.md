# Data contracts

## Model Z schedule input

| Keyword | Project interpretation |
|---|---|
| `WELSPECS` | Well identifier, group, and grid `i/j` location |
| `DATES` | Effective schedule date |
| `WCONPROD` | Producer status, control mode, and liquid target |
| `WCONINJE` | Injector status and water injection target |
| `WELOPEN` | Explicit shut state |

Unsupported deck physics remain in the immutable original and are not rewritten by the schedule parser.

## Trajectory point

| Field | Meaning | Economic use |
|---|---|---|
| `wlpr` | Liquid production rate | Official `WLPR` and pump/rate validation |
| `womr` | Oil production rate | Official `WOMR` |
| `wwir` | Water injection rate | Official `WWIR` |
| `bhp`, `thp` | Bottom-hole/tubing-head pressure | Diagnostics and future configured constraints |
| `monthly_liquid` | Explicit monthly liquid quantity | `WLPT_Diff` |
| `monthly_oil` | Explicit monthly oil quantity | `WOMT_Diff` |
| `monthly_injection` | Explicit monthly injection quantity | `WWIT_Diff` |
| `weff` | Operating efficiency | Official `WEFF` |

The CHDD adapter accumulates explicit monthly quantities into `WLPT`, `WOMT`, and `WWIT`. It does not infer monthly volumes from rates. A trajectory provider must supply quantities with units compatible with the organizer methodology.

## Official CHDD boundary

Required columns are read from the organizer module at runtime:

```text
DATA, well, WLPT, WLPR, WOMT, WOMR, WWIR, WWIT,
THP, BHP, WEFF, WLPT_Diff, WOMT_Diff, WWIT_Diff
```

The adapter returns total CHDD, annual rows, diagnostics, organizer version, and `official-organizer-python` provenance. The authority of the calculation does not imply that the input trajectory is high-fidelity.

## Constraint result

Each violation has a constraint name, kind, status, message, optional well, observed value, limit, and margin. Each repair records date, well, before, and after. `feasible` means no hard rejection; `validation_ready` additionally requires no unknown/unconfigured validation constraint.

## Candidate evaluation

The stable evaluator exposes predicted trajectory/provider, official deterministic CHDD, feasibility, hard violations, visible repairs, constraint margins, ensemble disagreement, OOD score/threshold, trust-region distance, risk-adjusted score, economic value status, and typed failure text.

## Generated schedule policy

`outputs/schedules/provisional_synthetic_wells_schedule.inc` is generated only by the explicit synthetic demo and includes provenance comments. It is not organizer-validation-ready and must not be renamed as a final schedule without verified Model Z execution and validation.
