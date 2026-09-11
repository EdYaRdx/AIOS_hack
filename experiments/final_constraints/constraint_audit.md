# Final Track 2 constraint audit (pre-change)

Audit basis: tracked tree at `7b73100`, the published Track 2 case, and the
actual runtime call path. This snapshot was written before production-code
changes. Track 1 constraints were not used.

| CONSTRAINT | CURRENT_SUPPORT | ACTUAL_CODE_PATH | GAP | REQUIRED_CHANGE | SEVERITY |
|---|---|---|---|---|---|
| AIOS-only schedule (`2007-01-01` to `2025-09-01` exclusive; 224 months) | PARTIAL | `runtime.scenario` materializes 224 months; `runtime.optimize` writes the selected schedule; `ModelZScheduleWriter`/`Parser` round-trip it | The invariant is implicit in one scenario and is not a final gate; arbitrary candidates can contain history or omit months | Add one authoritative final profile, deterministic period validation, post-write parse-back diagnostics, and submission gating | CRITICAL |
| AIOS-only CHDD input | PARTIAL | `CandidateEvaluator._evaluation_schedule` filters the provider input; `OfficialChddAdapter.records_from_trajectory` consumes the resulting trajectory | No explicit CHDD-period audit or binding to the exact emitted `.inc` bytes | Audit record boundaries/count/history and bind candidate, schedule SHA-256, and CHDD basis in a manifest | CRITICAL |
| Total water injection `<=600 m3/day` at every step | POST_TRAJECTORY_ONLY | `TrajectoryConstraintEngine` has `field_injection_cap` | Existing code sums `monthly_injection`, not daily `WWIR`; canonical profile does not configure the cap; no max/date/count diagnostics | Validate proposal totals for efficiency and trajectory `WWIR` totals as final authority; report max/date/violations | HIGH |
| Total liquid production `<=600 m3/day` at every step | POST_TRAJECTORY_ONLY | `TrajectoryConstraintEngine` has `field_production_cap` | Existing code sums `monthly_liquid`, not daily `WLPR`; canonical profile does not configure the cap; no max/date/count diagnostics | Validate trajectory `WLPR` totals and report max/date/violations | HIGH |
| 3-month rolling compensation, preferred `0.85..1.15` | NOT_SUPPORTED | No production implementation found in constraints, provider, ranking, or reports | Formula, rolling semantics, metrics, and warning state are absent | Compute field injection/liquid-withdrawal ratio, trailing expanding window for months 1-2 then 3 months, expose metrics as warning/diagnostic only | HIGH |
| Average reservoir pressure `>=108 atm` | UNAVAILABLE_AT_CURRENT_FIDELITY | `TrajectoryPoint` and team-surrogate required targets have no reservoir-pressure field | Cannot truthfully validate at surrogate fidelity | Consume provider metadata when available; otherwise emit `UNVALIDATED_AT_SURROGATE_FIDELITY`/UNKNOWN and block final verification/submission | HIGH |
| Producer BHP `>=50 atm` | PARTIAL | `TrajectoryPoint.bhp`; generic `bhp_range` in `TrajectoryConstraintEngine`; writer emits a 50 limit | Generic range does not distinguish well role, diagnostics do not expose fidelity, and canonical profile does not configure the rule | Add producer-specific hard check and honest availability/status reporting | HIGH |
| Injector BHP `<=300 atm` | PARTIAL | `TrajectoryPoint.bhp`; generic `bhp_range` in `TrajectoryConstraintEngine`; writer emits a 300 limit | Same role/visibility/configuration gap as producer BHP | Add injector-specific hard check and status reporting | HIGH |
| Mandatory 16-window repair calendar `[start,end)` | NOT_SUPPORTED | No repair overlay in `ConstraintEngine`, SearchPlan compiler, candidate generator, optimizer, writer, or parser | MAS/optimizer/manual schedule can operate a well during organizer repair, including well 6 | Add one `FinalConstraintProfile`/`RepairWindow` source and overlay after every arbitrary proposal, plus independent validation after parse-back | CRITICAL |
| Repairs override MAS/SearchPlan/optimizer | NOT_SUPPORTED | `scenario -> MAS -> SearchPlanCompiler -> HierarchicalCandidateGenerator -> BeamSearchOptimizer -> CandidateEvaluator` | Deterministic boundary has no organizer repair authority | Apply overlay inside `ConstraintEngine.evaluate_and_repair`, downstream of candidate generation and upstream of provider | CRITICAL |
| Predicted / physical reference / final submission states | PARTIAL | `runtime.reference`, `runtime.physical`, run report, API/UI | Historical `R1-W6-RATE195` is still called incumbent/submission and served from `experiments/final_submission/wells_schedule.inc` despite missing the well-6 repair | Reclassify as immutable `PRE_FINAL_CONSTRAINTS_PHYSICAL_REFERENCE`, keep evidence visible, make submission eligibility false, and separate downloads | CRITICAL |
| Exact schedule/CHDD cryptographic binding | PARTIAL | Logical schedule hash is added to CHDD basis; run manifest stores it | Hash is of an in-memory logical payload rather than exact emitted bytes; no authoritative final manifest contract | Hash exact file bytes after write and record candidate, CHDD period/value/method, profile, and constraint states together | CRITICAL |
| Reference surrogate RATE195 schema mismatch | PARTIAL | `_build_reference_payload` calls the canonical evaluator and records failures | Optional reference scoring can fail with well-inventory mismatch, but normal provider path uses the canonical scenario inventory | Keep failure graceful and visible; do not alter surrogate/training merely to force a reference score | MEDIUM |
| Repository-owned config/model artifacts | ALREADY_SUPPORTED | Scenario resolves paths relative to its file; artifact weights and Model Z source files are tracked | Must be guarded against regression and absolute developer paths | Add portability tests/audit and document offline startup | HIGH |
| Fresh evaluator Docker workflow | PARTIAL | `Dockerfile`, Compose config, API/UI, canonical offline scenario | This host currently has no Docker CLI, so build/runtime acceptance cannot be executed here | Keep repository-relative runtime; run full Docker gate where Docker is available; do not claim PASS locally | HIGH |
| Final download safety | NOT_SUPPORTED | Run download endpoint and `/api/physical-incumbent/schedule`; UI labels current R1 as physical submission artifact | No gated final-submission endpoint; labels conflate reference and submission | Keep predicted and reference endpoints explicit; expose final download only when a validated `SUBMISSION_APPROVED` manifest exists | CRITICAL |

Enforcement path after the change remains within the accepted ADR boundary:

`scenario -> MAS -> typed SearchPlan -> numerical generation -> deterministic
control validation -> mandatory repair overlay -> provider -> trajectory
validation -> trajectory constraints -> Official CHDD -> ranking -> candidate
state -> final submission gate`.

The MAS architecture, optimizer algorithm, surrogate weights/training,
Official CHDD implementation, organizer originals, and historical physical
evidence are out of scope and must remain unchanged.
