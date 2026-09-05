# Phase 13.1 skeptical review

## Classifications

| Finding | Classification | Decision |
|---|---|---|
| Narrow OPM availability detection | High-value corrective hardening | Keep typed capability result; do not infer physical evidence from it |
| Missing checkout dirty state | High-value corrective hardening | Keep `code_head`, `code_dirty`, and cheap deterministic `code_diff_hash` |
| Sanitized API failure without server traceback | High-value corrective hardening | Keep one `logger.exception` at the generic API boundary |
| Surrogate-dependent scope test skip | Low-risk test gap | Remove only the unnecessary skip |
| Ensemble internal/external path handling | High-value security regression | Keep repository-relative redaction and mixed-path tests |
| Scope/action-family admission imbalance | Medium policy finding | Record as diagnostic; no default or optimizer behavior change |

## Skeptical questions

- **Did the pass accidentally make Docker installed imply executable?** No. The
  executable flag requires the daemon, the audited local digest-pinned image,
  verified inputs, and an available execution path.
- **Did capability checking run physical OPM?** No. It performs only dry checks.
- **Did provenance expose a diff or secret?** No. Only a hash is persisted;
  full diff content is never written to a report.
- **Was the candidate-ordering effect misclassified as a bug?** No. The fixed
  insertion order is reproducible and documented; it is a future policy choice.
- **Did the pass change organizer originals, BLIND data, CHDD, surrogate, or
  defaults?** No.
