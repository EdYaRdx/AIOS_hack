# Phase 13 final status

Snapshot date: 2026-09-06. This is a local production-candidate hardening
snapshot. It does not claim organizer-native Model Z verification or submission
NPV.

## Results

- Phase 12 tracked evidence re-verification: PASS.
- Canonical scenario: 103 wells, 224 months, initial state `2007-01-01`.
- Frozen ec95 wide-16 predicted CHDD: `5185.243089 -> 5235.051104`, delta
  `49.808016`; this remains surrogate-predicted.
- MAS A/B remains functional but not confirmed beneficial: OFF delta
  `47.982499`, ON delta `0.319090` in the Phase 12 reference.
- Scope experiment at fixed width 16 and total budget 16: selected wells
  `2 -> 5 -> 8 -> 12` as `max_selected_wells` changes `2 -> 5 -> 8 -> 12`;
  generated candidates `18 -> 45 -> 72 -> 108`; fixed-budget challenger
  slots remain 15. The corrective pass records raw/admitted action-family and
  well distributions; deterministic ordering makes admission increasingly
  stop-heavy as scope grows, with no optimizer bug found.
- Search-policy promotion: rejected. No optimizer default changed.
- Strict OPM new runs: 0. Physical incumbent remains `11773.948156824054 M RUB`
  with confirmed uplift `0.0%`.

## Readiness flags

```text
ENGINEERING_READY=true
MODEL_RUNTIME_READY=true
SEARCH_READY=false
PHYSICAL_EVIDENCE_READY=false
SUBMISSION_READY=false
MAS_CONFIRMED_BENEFICIAL=false
HIGH_FIDELITY_MODEL_Z_VERIFIED=false
ORGANIZER_ORIGINALS_CHANGED=false
BLIND_TOUCHED=false
PUSHED=false
```

## Final decision

Keep the runtime hardening, diagnostics, and evidence package. Keep the current
search policy and committee policy on HOLD. The next justified work is a new
physical validation cycle with an executable strict-OPM environment and fresh
independent labels; no next phase is started automatically.

Phase 13.1 corrective evidence is in
[`corrective_13_1/`](corrective_13_1/). Its typed dry capability check reports
Docker OPM prerequisites as executable in the current environment, but this
does not promote `PHYSICAL_EVIDENCE_READY`: no new Flow replay was run.
