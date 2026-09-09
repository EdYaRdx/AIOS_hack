# MAS / Search Policy

## Authority boundaries

The MAS produces bounded typed search intents. It does not emit final rates,
materialized schedules, trajectories, or economic values. `SearchPlanCompiler`
validates those intents; the numerical optimizer generates rates; constraints
decide feasibility; the trajectory provider predicts a trajectory; and
`OfficialChddAdapter` remains the economic authority. Strict OPM remains a
separate physical-verification lane.

## Evidence-backed policy

The policy is derived from `experiments/mas_h14_research/`:

- MAS ON changed the plan but seed 42 admitted a rate-160 candidate instead of
  the STOP family that deterministic search found.
- Width 16 reached the well-76 STOP candidate and improved predicted CHDD over
  width 2; width 32 added no better predicted result.
- The current generator had no pair/triplet candidates, so multi-well synergy
  was unknown rather than disproved.

The default remains `legacy`. The opt-in `evidence_fixed_mas` preset enables:

- bounded intent types: `production_adjustment`, `injection_balance`,
  `explore`, and `shut_test`;
- a separate selected-well scope and evaluation budget;
- deterministic family-balanced admission;
- configurable single/pair/triplet/exploration shares;
- distinct-well pair and triplet composition with schedule fingerprints.

The preset uses a discrete cap of 16 and eight selected wells. Its current
admission shares are `40% single`, `35% pair`, `15% triplet`, and `10%
exploration`. These values are configuration, not hidden optimizer constants.

## Measured canonical run

With the canonical 224-month scenario, seed `42`, Normal profile, evaluation
budget `256`, and the fixed policy, the offline typed-intent path produced:

| Metric | Value |
|---|---:|
| Baseline predicted CHDD | `5185.243089` |
| Best predicted CHDD | `5235.051104` |
| Predicted delta | `49.808016` |
| Predicted uplift | `0.96057%` |
| Generated / unique / admitted | `50 / 50 / 16` |
| Stage contribution | `6 single / 6 pair / 2 triplet / 2 exploration` |
| Surrogate / Official CHDD calls | `17 / 17` |

The selected predicted winner is a well-76 STOP candidate, matching the
previous width-16 evidence. The best observed pair candidate reached
`5218.564469` predicted CHDD and has not been physically replayed. This is
surrogate screening evidence, not a Strict OPM result.

## Safety and evidence level

The preset is experimental until fair MAS OFF / old MAS ON / fixed MAS ON A/B
and physical replay are complete. In this pass fixed MAS was exercised with
deterministic offline typed intents; a live fixed-MAS A/B remains open.
Candidate diagnostics expose intent types,
selected scope, stage counts, raw/unique/admitted counts, provider calls,
constraint results, and budget exhaustion. Predicted CHDD is not Strict OPM
evidence and cannot replace the physical incumbent.

H14-001 remains the physical incumbent from the existing evidence packet:
`11918.286708230084` M RUB, reproduced twice with zero absolute difference.
No new physical winner is promoted by this redesign.
