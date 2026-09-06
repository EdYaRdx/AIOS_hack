# Phase 14 final status

Snapshot: 2026-09-06. This is a research closeout, not a production-default
promotion. All four new replays used the existing pinned local strict-OPM
compatibility lane and the same Official CHDD authority.

## Findings

- Physical baseline: `11773.948156824054` M RUB.
- New replay count: `4`.
- All four new candidates were positive versus baseline; the incumbent is
  `H14-001-consensus-injector-6-rate-200` at `11918.286708230084` M RUB,
  delta `+144.3385514060301` M RUB (`+1.2259146166052466%`).
- The structural screen evaluated scopes 2/5/8/12 and all four experimental
  admission policies. The current order becomes stop-heavy as scope expands.
- The surrogate committee remains `HOLD`; no model policy or production default
  was promoted.
- Official CHDD decomposition is complete. Counterfactual component sensitivity
  was not run, so no causal component claim is made. Timing analysis is complete.

## Required flags

```text
STRICT_OPM_EXECUTED=true
NEW_PHYSICAL_RUN_COUNT=4
PHYSICAL_UPLIFT_CONFIRMED=true
PHYSICAL_UPLIFT_M_RUB=144.3385514060301
PHYSICAL_UPLIFT_PERCENT=1.2259146166052466
PHYSICAL_SCHEDULE_INCUMBENT=H14-001-consensus-injector-6-rate-200
ADMISSION_POLICIES_EVALUATED=true
SEARCH_SCOPE_PHYSICALLY_EVALUATED=true
SEARCH_POLICY_PROMOTED=false
SURROGATE_POLICY_CHAMPION=HOLD
NPV_DECOMPOSITION_RESEARCH_COMPLETE=true
NPV_SENSITIVITY_RESEARCH_COMPLETE=false
NPV_TIMING_RESEARCH_COMPLETE=true
OFFICIAL_CHDD_AUTHORITY_PRESERVED=true
ORGANIZER_ORIGINALS_CHANGED=false
BLIND_TOUCHED=false
TESTS_PASS=true
DOCKER_PASS=true
SELF_REVIEW_COMPLETED=true
CORRECTIVE_PASS_COMPLETED=true
PUSHED=false
READY_FOR_PRODUCT_EXPERIENCE_PASS=true
```

`PHYSICAL_UPLIFT_CONFIRMED=true` means confirmed within this provisional
strict-OPM replay lane only. `HIGH_FIDELITY_MODEL_Z_VERIFIED` and submission
NPV remain false.

## Decision

Stop the physical batch here. Keep H14-001 as a research incumbent and pass
the evidence to the surrogate team. The next product-experience pass may use
the existing UI/runtime, but Phase 14 does not alter its defaults, the CHDD
authority, or the surrogate implementation.
