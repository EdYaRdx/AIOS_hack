# Pre-model-integration self-audit

Snapshot: 2026-09-05. Starting head: `1320a97`, clean `main` worktree.

## Adversarial review

### Organizer and judge

The runtime preserves `OfficialChddAdapter/Official CHDD` as the sole
economic authority. Predicted CHDD, local strict-OPM replay, and organizer
reference values are labeled separately. No physical submission claim is
allowed from a predicted-only run. The open Model Z parity residual remains a
release blocker.

### Reservoir and economics

The adapter forwards trajectories to the organizer calculator and exposes its
monthly decomposition and event output. Tests cover start/stop, rate change,
conversion, pump transition, active/inactive behavior, negative-row
exclusion, and the WLPR limit. The fresh well49 evidence is absent, so its
semantic and physical uplift gates remain false.

### Software and reproducibility

Replay source/product/derived hashes, parsed realized controls, duplicate-date
rejection, scenario hashes, and deterministic run artifacts are recorded.
`chdd-audit` fails closed for physical claims without verified replay. The
organizer tree and blind material are untouched. The full suite is the final
source of truth for this snapshot: 151 tests pass.

## Residual blockers

1. Explain and reproduce Model Z full-history versus 2007-rebased parity.
2. Restore the well49 evidence and complete its semantic/replay audit.
3. Add the missing source-level Model Y/tNavigator physical and annual metric
   tables before declaring cross-simulator parity.

See `experiments/chdd_parity/` for machine-readable evidence. These blockers
are documented rather than hidden behind a correction factor.
