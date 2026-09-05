# Phase 12 self-audit pass 1

The audit tried to falsify the integration rather than accept green software
tests as model evidence.

## Findings

- **Critical:** none.
- **High:** no positive physical uplift was confirmed; the historical sample is
  only six compatible, non-independent, all-negative strict-OPM cases; neither
  new package can be promoted from predicted CHDD.
- **Medium:** the generator's effective well diversity is concentrated on wells
  `6` and `76`; the conservative package documents a DEV metric that differs
  from its machine-readable metric; the full candidate set is a generated
  ignored artifact and must be regenerated from the tracked replay script.
- **Not a problem:** absolute CHDD values are not compared across calibrated
  surfaces; ensemble disagreement is explicitly not calibrated uncertainty.

The machine-readable classification is in `self_audit_pass1.json`.
