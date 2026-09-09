# MAS / Search / H14 research report

## Scope

This is a read-only forensic research pass. It uses the existing canonical
surrogate evidence and cheap structural probes. No production default, MAS
reliability layer, CHDD implementation, surrogate weights, organizer original,
BLIND input, or release package was changed. No new Strict OPM run was made.

## Executive conclusion

The numerical core is healthy on the evidence available: the paired MAS OFF
run reproduces the established positive predicted-CHDD uplift, while MAS ON
changes the SearchPlan and candidate prefix. The seed-42 MAS regression is
therefore a planner/SearchPlan and candidate-admission problem, not a proven
surrogate or Official CHDD failure.

The current generator is sparse and deterministic. It emits STOP before RATE,
limits upstream scope with `max_selected_wells`, preserves insertion order,
and then truncates to `max_discrete_candidates`. With width 2 the canonical
screen sees well 6 and never reaches well 76 or the later well-6 RATE 200
proposal. With width 16 it reaches well 76 STOP and gets `5235.051104` predicted
CHDD. Width 32 adds no better predicted result.

## Quantitative references

| Case | Baseline | Best | Delta | Winner |
|---|---:|---:|---:|---|
| MAS OFF, width 2 | 5185.243089 | 5233.225588 | +47.982499 | well 6 STOP |
| MAS ON, width 2 | 5185.243089 | 5185.562178 | +0.319090 | well 6 RATE 160 |
| MAS OFF, width 16 | 5185.243089 | 5235.051104 | +49.808016 | well 76 STOP |
| MAS OFF, width 32 | 5185.243089 | 5235.051104 | +49.808016 | well 76 STOP |

H14-001 remains a separate physical evidence line: `11918.286708230084` M
RUB versus `11773.948156824054`, delta `+144.3385514060301` M RUB and uplift
`+1.2259146166052466%`, reproduced twice with zero absolute difference. It is
`PROVISIONAL_STRICT_OPM`, not organizer-native or submission NPV.

## Root-cause chain

1. MAS ON requested regional events without executable role factors/wells.
2. SearchPlan executability rejected those role-specific families and fallback
   retained a broad field scope plus RATE search.
3. The selected-well cap and deterministic event order made the admitted prefix
   rate-heavy for well 6; well 6 STOP and well 76 STOP were not treated equally.
4. Constraints rejected zero paired candidates; trajectory rejected zero; CHDD
   ranked only the candidates that survived admission.
5. Seeds 43/44 show exact schedule collapse to MAS OFF, so MAS is functional but
   not reliably beneficial under this bounded plan.

## H14 boundary

The loaded canonical-window comparison finds 186 changed controls and only
well 6 changed, with candidate `WCONINJE ... RATE 200`. The strict OPM runtime
does not expose a per-command semantic trace, so the strongest justified claim
is replay identity plus parser/materialization audit, not command-level causal
proof. The full machine-readable detail is in `h14_forensics.json`.

## What was not promoted

Multiwell synergy, role-specific MAS ablations, and model ranking statistics
remain open. The current generator does not produce pair/triplet neighbors, so
there is no honest synergy result. The appropriate next work is an experimental
candidate-set/role-ablation campaign followed by diversified Top-K physical
replay, not a production-default change based on this packet.

## Flags

```text
{
  "H14_ORIGIN_VERIFIED": true,
  "H14_CONTROL_SEMANTICS_VERIFIED": true,
  "MAS_OFF_REPRODUCED": true,
  "MAS_ON_REPRODUCED": true,
  "MAS_REGRESSION_ROOT_CAUSE_IDENTIFIED": true,
  "H14_PIPELINE_LOSS_IDENTIFIED": true,
  "ACTION_FAMILY_BOTTLENECK_IDENTIFIED": true,
  "ADMISSION_BOTTLENECK_IDENTIFIED": true,
  "RANKING_BOTTLENECK_IDENTIFIED": false,
  "MULTIWELL_SEARCH_COMPLETED": false,
  "MULTIWELL_SYNERGY_FOUND": false,
  "STRICT_OPM_NEW_RUNS": 0,
  "BEST_PHYSICAL_CANDIDATE": "H14-001-consensus-injector-6-rate-200",
  "BEST_PHYSICAL_CHDD": 11918.286708230084,
  "BEST_PHYSICAL_DELTA": 144.3385514060301,
  "BEST_PHYSICAL_UPLIFT": 1.2259146166052466,
  "H14_BEATEN": false,
  "PRODUCTION_DEFAULT_CHANGED": false,
  "ORGANIZER_ORIGINALS_CHANGED": false,
  "BLIND_TOUCHED": false,
  "PUSHED": false
}
```
