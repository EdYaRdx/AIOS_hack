# MAS / Search Policy

> **Earlier campaign snapshot.** The physical incumbent and CHDD below refer to the prior R1 campaign; they are not the final CANDIDATE_SAFE result. For the current final-defense description and remaining validation gate, see [the defense pack](defense/README.md) and [audit](defense/10_DOCUMENTATION_FINAL_AUDIT.md).

## Current production boundary

The current physical campaign does not support MAS as a physically better
default. MAS is therefore optional/advisory: it proposes typed scope, while
the deterministic optimizer preserves a bounded coverage floor and remains the
source of numerical controls. The runtime records requested and resolved LLM
provider routes, fallback reason, intent validation, and the compiled
`SearchPlan`.

The production acquisition boundary uses within-model rank and delta sign for
same-candidate committee diagnostics. It never averages absolute CHDD across
model families, never promotes a challenger artifact to the trajectory path,
and never treats EC95 as a sole selector. Multiwell composition remains an
experimental, physical-verification-gated preset.

The current physical incumbent is `R1-W6-RATE195` at
`11919.928708790138` M RUB (`+145.98055196608402` M RUB, `+1.2398606654427577%`)
with independent replay absolute difference `0.0`. This does not promote the
surrogate or establish organizer-native high-fidelity parity.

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

The active physical incumbent is `R1-W6-RATE195` from the current campaign:
`11919.928708790138` M RUB, independently replayed with zero absolute
difference. Historical H14-001 remains stored evidence; no surrogate or
challenger is promoted by this redesign.
