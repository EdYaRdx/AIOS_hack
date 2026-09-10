# AIOS Track 2 requirements matrix

Snapshot: 2026-09-10. This is the evaluator-facing matrix for the current
production-candidate runtime. `PASS` describes an implemented and evidenced
surface; `PARTIAL` marks a real boundary; `EXTERNAL BLOCKER` means the next
proof depends on organizer or environment inputs.

| Requirement | Status | Evidence |
|---|---|---|
| MAS | PASS / advisory | Typed planner/coordinator path, `SearchPlanCompiler`, trace and repairs; objective benefit over MAS OFF is not confirmed. [`docs/mas-search-policy.md`](mas-search-policy.md) |
| LLM agents | PASS / environment-sensitive | Polza boundary, structured outputs, fallback provenance and fail-closed errors. [`docs/llm_runtime.md`](llm_runtime.md) |
| 103 wells | PASS | Canonical scenario inspector and `experiments/campaign/configs/baseline_real_initial_state_v1.json`. |
| Forecast horizon | PASS / predicted | 224-month optimization and evaluation horizons from `2007-01-01`. [`docs/reproducibility.md`](reproducibility.md) |
| Autonomous run | PARTIAL | Offline predicted run is automated; physical replay remains an explicit separate lane. [`docs/operator-guide.md`](operator-guide.md) |
| Constraints | PASS / bounded | Constraint engine, trajectory validation and repair/rejection diagnostics are recorded; unknown organizer limits remain unknown. [`docs/constraints.md`](constraints.md) |
| Surrogate | PASS / provisional | `team_surrogate`, artifact `wellst-v1-ec95df7f7c95`, `provisional_pretrain`; organizer-native fidelity is not verified. [`docs/artifacts.md`](artifacts.md) |
| CHDD | PASS / authority preserved | `OfficialChddAdapter/Official CHDD` scores baseline and candidates on the selected trajectory surface. [`docs/economics-and-chdd.md`](economics-and-chdd.md) |
| Schedule | PASS / supported subset | `wells_schedule.inc` writer, semantic validation and parse-back; this is not a strict-OPM acceptance claim. [`docs/data_contracts.md`](data_contracts.md) |
| Web UI | PASS / provisional workflow | Scenario catalog, provider preflight, MAS ON/OFF, seed, budget, search width/profile, result, history, traces, diagnostics and download. [`EVALUATOR_BRIEF.md`](EVALUATOR_BRIEF.md) |
| Interpretability | PASS | Candidate changes, constraints, MAS trace, provenance, evidence level and optimizer accounting are visible in the report/UI. [`docs/api.md`](api.md) |
| Compute efficiency | PARTIAL | Surrogate screening and bounded search reduce evaluation cost; this is not a claim of physical-model accuracy or production throughput. [`docs/optimizer_search.md`](optimizer_search.md) |
| Reproducibility | PASS / predicted lane | Canonical narrow and Wide-16 values are recorded with scenario, artifact, seed, budget and width. [`docs/reproducibility.md`](reproducibility.md) |
| Physical verification | EXTERNAL BLOCKER | Current R1 is stored and locally replayed 2/2 at `PROVISIONAL_STRICT_OPM`; organizer-native parity and current executable availability remain environment-dependent. [`docs/physical-verification.md`](physical-verification.md) |
| Submission NPV | EXTERNAL BLOCKER | Protected labels and organizer-native validation are unavailable; no predicted CHDD is submission NPV. [`docs/limitations.md`](limitations.md) |
| Multiwell production | PARTIAL | Coordinated candidate diagnostics exist, but `MULTIWELL_PRODUCTION_READY=false`; no production promotion claim. [`docs/mas-search-policy.md`](mas-search-policy.md) |

## Interpretation

Predicted surrogate CHDD and physical Strict OPM CHDD use different trajectory
surfaces and must not be compared as one uplift metric. MAS is a planning and
prioritization layer; the numerical optimizer remains the authority for concrete
controls. The current physical incumbent is `R1-W6-RATE195`; historical
`H14-001` is retained as evidence, not as the active product winner.
