# Phase 13 requirement matrix

| Area | Result | Evidence | Decision |
|---|---|---|---|
| Phase 12 re-verification | PASS | `phase12_verification.json` | Frozen values and boundaries are internally consistent |
| Production readiness contract | PASS | `production_readiness.json` | Gates are independent and machine-readable |
| Strict OPM availability | BLOCKED | `physical_validation.json` | Zero new OPM runs |
| Prepared Top-K review | PASS WITH LIMITATION | `topk_review.json` | Retain as prepared batch; no winner claim |
| Selected-well scope audit | PASS | `search_scope_experiment.json` | Bottleneck is `max_selected_wells` |
| Search policy promotion | NOT PROMOTED | `search_scope_experiment.json` | No optimizer default change |
| Action-family coverage | PASS | `runtime_audit.json` | Rate and stop remain supported; no stop-only fallback in canonical probe |
| Timing coverage | PASS | `search_scope_experiment.json` | Existing full-horizon window is 224 months |
| Committee policy | HOLD | `committee_policy.json` | No calibration claim |
| Economic authority | PASS | `runtime_audit.json` | Official CHDD only |
| Provider provenance | PASS | Phase 12 provider evidence | Artifact identity and metadata retained |
| API/UI boundary | PASS | `portability_audit.json`, `security_audit.json` | Catalog and safe run paths enforced |
| Docker/portability | PASS AFTER FINAL SMOKE | `portability_audit.json` | Rebuild from current snapshot required |
| Security | PASS WITH RESIDUAL RISK | `security_audit.json` | No secret/path exposure in public surfaces |
| Submission readiness | OPEN | `production_readiness.json` | Blocked by search-quality and physical gates |

## Research facts retained as priors

Monthly chronology, 98.69% same-mode control stability, historical producer and
injector ranges, and sparse conversions remain search priors and diagnostics.
They are not silently converted into hard constraints in Phase 13.
