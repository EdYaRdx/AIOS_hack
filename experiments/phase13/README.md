# Phase 13 evidence package

This package is the local production-candidate hardening snapshot for 2026-09-06.
It separates engineering readiness, model-runtime readiness, search readiness,
physical evidence, and submission readiness. It does not promote a surrogate
model or claim organizer-native Model Z parity.

## Reproduce

Run from the repository root after installing the project in the active
environment:

```powershell
python experiments/phase13/verify_phase12.py
python experiments/phase13/search_scope_experiment.py
```

The scope experiment is generation-only. It does not invoke strict OPM, a
surrogate, Official CHDD, or external services. The Phase 12 predicted values
come from the frozen same-schedule evidence package and remain explicitly
predicted/unverified.

## Evidence map

| File | Purpose |
|---|---|
| `production_readiness.json` | independent machine-readable readiness gates |
| `phase12_verification.json` | re-verification of frozen Phase 12 claims |
| `search_scope_experiment.py` / `.json` | fixed-budget selected-well scope and action-family admission probe |
| `physical_validation.json` | OPM availability and physical gate |
| `topk_review.json` | review of the prepared Top-K lane |
| `committee_policy.json` | committee decision and calibration limits |
| `runtime_audit.json` | authority, provenance, and failure-boundary audit |
| `portability_audit.json` | checkout, artifact, Docker, and path audit |
| `security_audit.json` | secret and API-boundary audit |
| `performance_profile.json` | bounded performance observations |
| `requirements_matrix.md` | Phase 13 requirement-to-evidence matrix |
| `review_pass1.md` | first review and corrective decisions |
| `skeptical_review.md` | skeptical evidence review |
| `adversarial_review.json` | five-perspective adversarial review |
| `corrective_pass.md` | corrective pass after reviews |
| `second_full_review.md` | second full project review |
| `improvement_review.md` | final improvement review |
| `final_status.md` | Phase 13 decision and flags |

## Decision

The current runtime is an engineering-ready provisional integration. The
selected-well bottleneck is confirmed as a search-quality backlog: increasing
`max_selected_wells` broadens the generated scope, while width remains an
admission cap whose deterministic insertion order changes action-family
composition as scope grows. No new default was promoted; this is a policy
diagnostic, not an optimizer bug claim. The targeted corrective evidence is in
`corrective_13_1/`.

`OfficialChddAdapter` remains the only economic authority. MAS remains a
bounded planning input and has no authority over final numeric controls,
trajectory generation, or economics.
