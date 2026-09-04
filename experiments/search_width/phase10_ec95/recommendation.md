# Recommendation

## Recommended width: 16

`WIDTH_16` is the smallest tested generator widening that changes the
selected schedule and improves the provisional predicted CHDD beyond the
frozen current run:

| Run | Best predicted CHDD | Delta | Selected well(s) | Provider calls | Official CHDD calls |
| --- | ---: | ---: | --- | ---: | ---: |
| Current | 5233.225588 | 47.982499 | 6 | 3 | 3 |
| Full current pool | 5233.225588 | 47.982499 | 6 | 10 | 10 |
| Width 16 | **5235.051104** | **49.808016** | **76** | 17 | 17 |
| Width 32 | 5235.051104 | 49.808016 | 76 | 33 | 33 |

Width 32 reproduces width 16 exactly, including schedule SHA-256
`1a5f46e80ea12ec957156916e7c87ad7291f261bb6b2deb8a54298014825223c`, while
doubling the candidate and economic evaluation cost. Recommend width 16 as a
campaign experiment setting, not as an automatic production default until a
separate policy decision accepts the additional provisional-model exposure.

## Bottleneck classification

The primary current bottleneck is **E / MAS SearchPlan overly restrictive**
only in the broad diagnostic sense that the current scenario caps
`max_selected_wells=1` and `max_discrete_candidates=2`. More precisely:

- Stage 1 found no better candidate in the nine-candidate current pool. The
  evaluation cap is therefore not the source of the observed improvement.
- Stage 2 showed the current pool is narrow: one injector well (`6`), one
  STOP, and eight injector rate deltas over all 224 months.
- Stage 3 widened the existing selected-well cap. Width 16 admitted two
  wells (`6`, `76`) and found the new winner; width 32 admitted four wells
  (`6`, `76`, `65`, `13`) and found no further improvement.
- There is no evidence of hard-constraint rejection, trajectory rejection,
  duplicate schedules, budget exhaustion, or CHDD authority bypass in these
  runs.

## Exploitation warning

The width result is a predicted-CHDD search-quality signal only. The artifact
has no uncertainty/OOD estimate, and every accepted action is applied for all
224 months. The selected well changes from `6` to `76`, so this evidence must
not be presented as physical NPV or strict OPM validation. Keep the existing
warning and high-fidelity flags unchanged. No strict OPM run was performed.
