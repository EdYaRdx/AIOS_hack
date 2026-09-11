# Phase 1 diagnostic — verified reference candidate

The report was produced before implementation changes on repository HEAD
`a4df28b` for the canonical `baseline-real-initial-state-v1` scenario.

## Authoritative physical reference

- Candidate: `R1-W6-RATE195`
- Physical Official CHDD: `11919.928708790138` M RUB
- Physical delta: `145.98055196608402` M RUB
- Physical uplift: `1.2398606654427577%`
- Schedule: `experiments/physical_optimization_campaign/schedules/R1-W6-RATE195.inc`
- Schedule SHA-256: `001334e2bf32e9583e2a65605fd4e7cf25990574a09f15c9b31fdedf8ec5257b`
- Independent reproductions: `2`

The values were loaded from the existing physical incumbent registry and
materialization evidence. The schedule hash was recomputed and matched.

## Actual current path

```text
MAS or offline typed MAS
  -> SearchPlanCompiler
  -> HierarchicalCandidateGenerator
  -> BeamSearchOptimizer
  -> ConstraintEngine
  -> TrajectoryProvider
  -> OfficialChddAdapter
  -> RunResult
```

The current candidate pool contains the baseline and generated challengers,
but not `R1-W6-RATE195`. With the canonical plan, the first selected control is
well 6 injector at RATE180. The generator emits stop and rate-down coverage;
RATE195 is not an independently generated candidate. The pool is then capped
by `max_discrete_candidates=2` and `total_evaluation_budget=2`.

The current predicted winner is
`baseline-real-initial-state-v1-seed-n0001` at predicted CHDD
`5233.225587624793` M RUB, against predicted baseline
`5185.24308865211` M RUB. It is a surrogate-predicted, unverified result.

Direct evaluation of the authoritative RATE195 schedule by the current
canonical surrogate is unavailable because the surrogate reports
`ProviderSchemaError: schedule well inventory does not match surrogate
artifact`. This does not change or invalidate the separate physical Official
CHDD evidence.

## Required integration boundary

The next implementation step must add the verified physical incumbent as an
immutable reference entry in the ordinary run result/candidate pool, while
keeping it outside challenger budget, selected-well slots, beam ranking, and
automatic promotion. Predicted surrogate score and verified physical score
must remain separate fields.
