# Phase 9A surrogate handoff

This package closes the current autonomous NPV campaign and prepares an
error-driven iteration for the provisional surrogate artifact
`wellst-v1-ec95df7f7c95`.

## Current conclusion

- Strict incumbent: `STRICT_OPM_INCUMBENT_V0`, Official CHDD
  `11773.948156824054`.
- Best surrogate screen: HYP-007, predicted CHDD
  `5280.50295254361`, not promoted.
- Durable registry pointer: HYP-010, the latest screening KEEP; it is not the
  best score and was not promoted.
- Six challengers were replayed with strict OPM. Every replay completed and
  scored below the strict incumbent.
- HYP-004, HYP-005, and HYP-008 are screening-only. Their product schedule
  signatures are equivalent to the baseline, so they are
  `UNKNOWN_NOT_REPLAYED`, not false-positive OPM labels.
- The protected blind set was not touched. No physical optimum, high-fidelity
  verification, organizer parity, or submission readiness is claimed.

Do not continue search tuning on the current surrogate without a new
evidence-backed hypothesis. The next critical path is targeted strict-OPM data
acquisition followed by surrogate retraining/evaluation under the contract in
`next_surrogate_acceptance_contract.json`.

## Observed versus unproven

Observed: the replayed injector STOP/rate and regional-scale candidates were
optimistic under the surrogate and negative under strict OPM; product-level
semantic collapse affected HYP-004/005/008; no same-date overwrite was found
in the supported parser subset.

Hypothesized: the current model may misrepresent counterfactual injection
reduction/shutdown responses, and large regional perturbations may be outside
the learned distribution. The sample is too small to claim a calibrated error
law, uncertainty behavior, or family-wide physical conclusion.

HYP-002 has a baseline-source mismatch: its strict materialization changes
wells `6` and `76`, while `76` was the intended candidate well. The difference
comes from the screening source and canonical strict baseline disagreeing on
the initial state of well `6`; harmonize baseline identity before using this
case for supervised training.

## Files

- `manifest.json`: provenance, versions, hashes, scope and blockers.
- `campaign_candidates.jsonl`: one normalized row per screening/replay case.
- `strict_opm_replays.jsonl`: strict replay results and labels.
- `semantic_collapse_audit.json`: product and OPM schedule equivalence audit.
- `failure_modes.json`: observed, hypothesized and unsupported conclusions.
- `split_recommendation.json`: conservative train/evaluation proposal.
- `targeted_data_request.json`: next strict-OPM acquisition request.
- `next_surrogate_acceptance_contract.json`: required artifact and metric
  contract.
- `teammate_message.md`: ready-to-send handoff summary.

The source campaign configs are intentionally not copied into this package.
The campaign branch remains preserved separately for reproducibility.
