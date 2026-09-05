# CHDD parity register

This directory is an evidence register, not a second economic calculator.
`golden_references.json` keeps the known organizer and local strict-OPM
numbers with their simulator and start-basis labels. Missing physical totals
are deliberately `null`: the source evidence is not included in this checkout
and must not be reconstructed from memory.

The project-owned `OfficialChddAdapter` remains the only economic authority
for runtime candidate ranking. A predicted trajectory can produce a predicted
CHDD decomposition, but it cannot produce a physical uplift claim. The local
strict-OPM baseline `11773.948156824054` is a separate provisional reference.

The 2026-09-05 audit is split into two machine-readable records:

- `workbook_audit_20260905.json` independently records Model Y OPM versus
  tNavigator physical/event/economic differences and the Model Z 2007 rebase.
- `well49_evidence_audit_20260905.json` records the public upstream well49
  summaries, missing artifact chain, and the conservative `EVIDENCE_INCOMPLETE`
  classification.

Model Y workbook arithmetic is audited, but its simulator-causal attribution is
not inferred. The Model Z rebase residual remains open. The upstream `+137.66`
well49 CHDD summaries are not accepted as an independently verified physical
uplift claim because the referenced schedules, replay records, packages, and
trajectory outputs are absent from the audited checkout.
