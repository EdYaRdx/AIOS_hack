# Pre-model-integration self-audit

Snapshot: 2026-09-05. Starting head: `3c97e57865d19cd4b109807880add4b54a2dffab`, clean `main` worktree.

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
exclusion, and the WLPR limit. The public well49 checkout was inspected at
commit `2bf49f3918e06732190b5d50b5418b408c7b9f17`. Its summaries identify
`unique01_10` as a semantic no-op and describe `unique01_09` and corrected
`unique01_11` as near-neutral responses, but the referenced schedules, replay
records, package files, and trajectory outputs are not committed. The evidence
classification is therefore `EVIDENCE_INCOMPLETE`; no `+137.66` physical uplift
claim is accepted.

### Software and reproducibility

Replay source/product/derived hashes, parsed realized controls, duplicate-date
rejection, scenario hashes, and deterministic run artifacts are recorded.
`chdd-audit` fails closed for physical claims without verified replay. The
organizer tree and blind material are untouched. The full suite is the final
source of truth for this snapshot: 154 tests pass.

## Workbook audit

The two Model Y workbooks were independently compared on the primary annual
calculation sheets. OPM CHDD is `5326.453465501771`, tNavigator CHDD is
`5261.15880309625`, and the relative difference is `1.241069978102422%` of
tNavigator. Cumulative oil/liquid/injection deltas, ESP/stop-start/conversion
counts, annual FCF deltas, and economic component deltas are stored in
`experiments/chdd_parity/workbook_audit_20260905.json`.

The Model Z workbook covers 1991-2025. Recalculating 2007-2025 as
`sum(FCF[year] / 1.1 ** (year - 2007))` gives `11869.58637373553`. Against the
local strict-OPM baseline `11773.948156824054`, the residual is
`95.63821691147677 M RUB` (`0.812286716720813%` of the local value). It remains
unexplained and is not corrected in runtime.

## Residual blockers

1. Explain and reproduce Model Z full-history versus 2007-rebased parity.
2. Restore the hash-verified well49 artifact chain before declaring its
   semantic/replay audit complete.

See `experiments/chdd_parity/` for machine-readable evidence. These blockers
are documented rather than hidden behind a correction factor.
