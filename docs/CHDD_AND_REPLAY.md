# CHDD, provenance, and replay

## Authority

All runtime candidate ranking goes through `OfficialChddAdapter`, which calls
the immutable organizer CHDD implementation shipped under
`external/organizer/chdd/original`. The adapter does not reimplement the
economics. Its `ChddResult` exposes the exact organizer value plus a compact
`basis` and `decomposition` extracted from the calculator output.

`basis` records the calculator version, calculation period, discount origin,
economic basis, and trajectory identity when the runtime has it. `decomposition`
contains organizer-produced discounted inflow/outflow, revenue, costs, FCF,
CHDD, event counts, and excluded-negative-row diagnostics. These are audit
fields, not an alternative formula.

## Verification levels

The API and UI keep three levels separate:

| Level | Meaning |
|---|---|
| `PREDICTED_SURROGATE` | Official CHDD applied to a provider-predicted trajectory. |
| `STRICT_OPM_REPLAY` | Local pinned OPM replay, still provisional until organizer parity is established. |
| `ORGANIZER_REFERENCE` | A labeled external/reference number, not silently recomputed here. |

The canonical predicted wide-16 evidence is `5185.243089 -> 5235.051104`.
The separate local strict-OPM baseline reference is `11773.948156824054`.
Those numbers use different trajectory surfaces and must not be combined into
one uplift claim.

## Replay semantics

Product replay writes a derived schedule and records source/product/replay
SHA-256 hashes. It rejects duplicate date segments and duplicate management
blocks instead of silently overwriting same-date commands. The optimization
runtime performs supported-subset writer/parser validation and reports
`SUPPORTED_SUBSET_PARSED_NOT_PHYSICALLY_REPLAYED` until an actual physical
replay has been completed.

The replay report includes the realized parsed controls, logical and byte
hashes, source boundary, and any overwritten-command diagnostics. The strict
OPM lane remains explicit and does not change the Official CHDD authority.

## Parity register

`experiments/chdd_parity/golden_references.json` stores known Model Y, Model Z,
tNavigator, and local strict-OPM references with their start bases and source
limitations. Unknown physical totals are `null` by design. The register is
evidence for comparison, not production hardcoding and not a substitute for a
reproducible organizer-native run.

`parity_report.json` records only arithmetic comparisons between explicitly
labeled evidence rows. Its open Model Z rebase residual is a documented
blocker, not a correction factor.

The detailed 2026-09-05 workbook calculations are in
`workbook_audit_20260905.json`; they include Model Y physical, event, annual
FCF, and CHDD components plus the independently recalculated Model Z rebase.
The Model Z residual remains a documented blocker, not a correction factor.
The well49 evidence audit is separate and remains `EVIDENCE_INCOMPLETE` while
the referenced upstream schedules and replay bundles are absent.

## Claim gate

`aios-track2 chdd-audit --report <run_report.json>` checks that the report has
explicit economic and replay contracts and emits a conservative submission
claim. A predicted result without verified replay remains blocked from a
physical submission claim.
