# Final UI / documentation polish report

Date: 2026-09-10
Scope: presentation, evaluator/operator documentation and a read-only physical
view-model addition.
Numerical optimizer, candidate generation, surrogate, MAS core, Official CHDD,
constraints, schedule semantics and strict OPM replay were not changed.

## What changed

- Root `README.md` now leads with the product story, authority chain, current
  incumbent and explicit predicted/physical separation.
- Active UI presentation resolves the current physical registry entry
  `R1-W6-RATE195` and exposes well 6, injector `RATE 195`,
  `2007-01-01..2025-08-01`, schedule SHA-256, fidelity and Official CHDD
  authority. H14-001 is labelled historical.
- `/api/status` now exposes only presentation-safe current schedule identity and
  fidelity fields needed by the UI; no host path or secret is added.
- MAS copy now states `OPTIONAL / ADVISORY`: agents plan bounded search intent,
  while the numerical optimizer remains authoritative.
- Updated architecture, physical verification, API, evaluator, operator,
  reproducibility, user guide and demo documents.
- Added production-facing entry points:
  `docs/EVALUATOR_BRIEF.md`, `docs/JUDGE_QA.md`, `docs/DEMO_5_MIN.md`.
- Replaced the old requirements snapshot with an evidence matrix using PASS,
  PARTIAL and EXTERNAL BLOCKER, including MAS, LLM agents, 103 wells, 224
  months, autonomous run, constraints, surrogate, CHDD, schedule, UI,
  interpretability and reproducibility.
- Added machine-readable `ui_audit.json`, `docs_audit.json` and
  `stale_claims.json`.

## Current evidence shown in the product

### Physical lane

```text
incumbent = R1-W6-RATE195
control   = well 6 / injector / RATE 195
baseline  = 11773.948156824054 M RUB
candidate = 11919.928708790138 M RUB
delta     = +145.98055196608402 M RUB
uplift    = +1.2398606654427577%
replays   = 2 / 2
diff      = 0.0
fidelity  = provisional_strict_opm
```

Schedule hash: `001334e2bf32e9583e2a65605fd4e7cf25990574a09f15c9b31fdedf8ec5257b`.
The local environment still reports Strict OPM replay blockers; the UI says the
environment is unavailable and does not downgrade the stored candidate to
failed. H14-001 remains historical evidence.

### Predicted lane

```text
canonical = 103 wells / 224 months / initial state 2007-01-01
artifact  = wellst-v1-ec95df7f7c95
baseline  = 5185.243089 Predicted CHDD
best      = 5235.051104 Predicted CHDD
delta     = 49.808016 Predicted CHDD
```

These values are not physical replay values and are not submission NPV.

## Verification

- targeted UI/operational/production tests: `31 passed`;
- full test suite: `235 passed`;
- `python -m compileall -q src tests`: passed;
- `python -m pip check`: passed;
- `git diff --check`: passed; only expected Windows line-ending warnings;
- API smoke: root HTTP `200`, approved catalog has Smoke, Quick Demo and
  Canonical, current physical registry fields are present;
- fresh Docker build `aios-track2:ui-polish-20260910`: passed; temporary
  container `/` and `/api/status` both returned `200`, catalog count `3`, and
  the container was removed after smoke;
- browser-level desktop/mobile and screen-reader smoke: unavailable because no
  browser connector is present in this environment.

## Final flags

```text
UI_PRODUCTION_READY=false
DOCUMENTATION_PRODUCTION_READY=true
CURRENT_INCUMBENT_UI_CORRECT=true
PREDICTED_PHYSICAL_SEPARATION_CLEAR=true
MAS_UI_CLAIMS_CORRECT=true
PHYSICAL_UI_CLAIMS_CORRECT=true
RESPONSIVE_READY=false
ACCESSIBILITY_SMOKE_PASS=false
EVALUATOR_BRIEF_READY=true
JUDGE_QA_READY=true
DEMO_READY=true
REQUIREMENTS_MATRIX_READY=true
HIGH_CRITICAL_UI_DOC_DEFECTS=0
PUSHED=false
COMMITTED=false
```

`UI_PRODUCTION_READY=false` is an evidence boundary, not an implementation
failure: live browser viewport/focus acceptance remains to be run in an
environment with a browser connector. No commit or push was performed.
