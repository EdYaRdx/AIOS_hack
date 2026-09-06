# Phase 16 requirements matrix

Snapshot: 2026-09-06. This matrix distinguishes an executable product path
from a verified physical or submission claim.

| Requirement | Status | Evidence and boundary |
|---|---|---|
| MAS | PASS / benefit unconfirmed | Typed planner/coordinator path, SearchPlanCompiler and trace work; no proven objective uplift. |
| Live LLM policy | PASS / environment-sensitive | Shared Polza boundary, typed outputs and fail-closed provenance; current readiness remains dependent on local credentials and route. |
| Surrogate | PARTIAL | `team_surrogate` runs with artifact `wellst-v1-ec95df7f7c95`; fidelity is `provisional_pretrain`. |
| 103 wells | PASS | Canonical scenario and baseline contain 103 wells. |
| 224-month forecast | PASS / predicted | Canonical optimization and evaluation horizons both cover 224 months from `2007-01-01`. |
| NPV / CHDD | PASS / predicted or provisional | `OfficialChddAdapter` is the economic authority; predicted CHDD and strict-OPM values remain separate surfaces. |
| Constraints | PARTIAL | Runtime hard/trajectory checks and audit diagnostics are present; unknown organizer limits remain unknown. |
| Action space | PASS for supported subset | Producer/injector rate, stop, start and schedule semantics are typed; full Eclipse semantics are not claimed. |
| Interpretability | PASS | Candidate summaries, changed wells, constraints, MAS trace, provenance and optimizer diagnostics are exposed. |
| UI | PASS for offline product workflow | Scenario catalog, run controls, result, history, trace, diagnostics and schedule download are available. |
| No manual intervention | PARTIAL | Offline predicted run is automated; physical replay is a separate CLI lane and not a product-path provider. |
| Scalability | PARTIAL | 103 x 224 predicted run completes locally; no production throughput or multi-case capacity claim is made. |
| Physical fidelity | BLOCKED | Unchanged organizer-native high-fidelity Model Z and organizer parity are not verified. |
| `wells_schedule.inc` | PASS for supported subset | Writer, parser semantic validation and parse-back agree; parse-back explicitly does not mean physical replay. |
| Source and originals | PASS | Editable runtime source is under `src/aios_track2`; organizer originals and `BLIND` were not changed. |
| Reproducibility | PASS for canonical predicted run | Two identical product runs selected the same candidate, scores and schedule byte/logical hashes. |

## Release interpretation

The project is engineering-ready for the current provisional runtime and
experiment UI. It is not submission-ready: physical fidelity, organizer parity,
protected labels and a product-path physical replay gate remain open.
