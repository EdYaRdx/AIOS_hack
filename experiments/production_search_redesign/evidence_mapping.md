# Physical evidence to production policy

This note is the implementation boundary for the current physical campaign.
It records what is productionized and what remains provisional. Official CHDD
continues to be the only economic authority; surrogate CHDD is screening
evidence and Strict OPM replay is a separate verification lane.

## 1. Local rate neighbourhoods

- **PHYSICAL FINDING:** `R1-W6-RATE195` is the current physical incumbent at
  `11919.928708790138` M RUB, delta `+145.98055196608402`, with an independent
  replay absolute difference of `0.0`.
- **SEARCH FAILURE:** a narrow or single-model selector can miss a valuable
  local rate neighbourhood.
- **CHANGE:** keep bounded positive and negative rate proposals in the
  coverage-first admission policy; do not hardcode well 6 or its rate.
- **EXPECTED EFFECT:** the search keeps a deterministic local exploration
  floor while preserving optimizer-owned rates and constraints.
- **RISK:** the physical corpus is selected and provisional, not iid evidence.
- **TEST:** candidate generation checks STOP, RATE DOWN, and RATE UP coverage;
  the incumbent integrity test checks the recorded replay and hash fields.

## 2. Same-candidate surrogate committee

- **PHYSICAL FINDING:** EC95 has negative physical ranking correlation
  (`Spearman -0.6470065139413554`) and the five-well EC95 proposal is a known
  physical negative (`10461.290215460125` M RUB).
- **SEARCH FAILURE:** absolute CHDD values are not comparable across model
  families, and EC95 is unsafe as a sole acquisition selector.
- **CHANGE:** the production boundary exposes a same-candidate committee
  helper based on within-model normalized rank, delta sign, and agreement.
  EC95 is excluded as a sole selector; challengers are voters only.
- **EXPECTED EFFECT:** acquisition diagnostics can compare disagreement
  without cross-family scale leakage.
- **RISK:** the 15-candidate corpus is small and selected; this is advisory
  evidence, not a promoted trajectory ensemble.
- **TEST:** same-candidate ranking tests prove absolute-scale changes do not
  change the policy ordering and physical-positive recall is measurable.

## 3. Physical multiwell interaction

- **PHYSICAL FINDING:** `R1-W6-W65-RATE200-135` is positive at
  `11915.112954068012` M RUB, but its interaction is
  `-132.57994290302122` M RUB relative to the individual deltas.
- **SEARCH FAILURE:** additive surrogate composition can overstate coordinated
  value when only one pair has been physically replayed.
- **CHANGE:** retain bounded multiwell composition as an experimental preset;
  production search keeps the single-well coverage floor and does not promote
  multiwell candidates without physical evidence.
- **EXPECTED EFFECT:** preserve exploration capability without claiming
  multiwell production readiness.
- **RISK:** promising nonlinear combinations may be deferred.
- **TEST:** balanced admission and schedule parse-back tests cover pair/triplet
  construction; the readiness flag remains false.

## 4. MAS planning and provider provenance

- **PHYSICAL FINDING:** the current corpus does not show that MAS improves
  physical-positive recall over deterministic search; prior MAS and non-MAS
  runs can produce the same selected result.
- **SEARCH FAILURE:** an invalid horizon, role/action mismatch, or provider
  fallback could silently collapse the agent plan into an OFF-like run.
- **CHANGE:** validate typed MAS intents before SearchPlan compilation, perform
  only safe horizon/default repairs, preserve a coverage floor, and record
  requested provider, resolved provider, fallback reason, role, intent
  validation, and compiled SearchPlan in every MAS trace.
- **EXPECTED EFFECT:** MAS remains optional/advisory and becomes explainable
  when it changes scope or when routing falls back.
- **RISK:** fail-closed validation rejects malformed provider output instead of
  producing a misleading run.
- **TEST:** horizon/action-family validation, fallback transparency, and MAS
  trace contract tests.

## Production flags

| Flag | Current value | Meaning |
|---|---:|---|
| `MAS_PHYSICAL_VALUE_SUPPORTED` | `false` | No physical A/B benefit is established. |
| `MULTIWELL_PRODUCTION_READY` | `false` | One positive pair is insufficient for promotion. |
| `PHYSICALLY_CALIBRATED_ACQUISITION_READY` | `false` | Committee evidence is advisory and small-sample. |
| `PRODUCTION_SEARCH_READY` | `true` | The bounded numerical path, constraints, Official CHDD, provenance, and schedule parse-back are productionized. |
