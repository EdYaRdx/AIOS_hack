# Phase 14: physical search and NPV evidence

This directory is the evidence package for the bounded Phase 14 research pass.
It is research-only: no production optimizer default, surrogate implementation,
CHDD implementation, organizer original, or BLIND file was changed.

## Question

Can the current canonical search produce a reproducible physically better
schedule, and what search or model policy should be retained for the next
surrogate iteration?

## Method

- Canonical scenario: `experiments/campaign/configs/baseline_real_initial_state_v1.json`.
- Horizon: 224 months from `2007-01-01`; seed 42.
- Structural screen: existing `HierarchicalCandidateGenerator`, four admission
  policies, scopes 2/5/8/12, raw cap 512 and evaluation budget 16.
- Physical screen: four sequential candidates, using the pinned Docker OPM
  image and the existing local strict-OPM compatibility boundary.
- Economics: `OfficialChddAdapter` and the existing Official CHDD implementation.
- Physical budget: four new replays in this pass, followed by a stop-and-learn
  decision. No full optimizer campaign or strict OPM run was started after the
  batch.

The strict-OPM records are stored under ignored `outputs/phase14/physical_replays/`.
The tracked manifests below preserve their identities and conclusions without
committing large simulator outputs.

## Results

The baseline Official CHDD is `11773.948156824054` M RUB. All four new replays
completed with zero reported CHDD diagnostics. The best new result is
`H14-001-consensus-injector-6-rate-200`: `11918.286708230084` M RUB, or
`+144.3385514060301` M RUB (`+1.2259146166052466%`).

This is a provisional physical uplift in the pinned local strict-OPM
compatibility lane. It is not organizer-native high-fidelity Model Z evidence
and is not submission NPV.

## Evidence index

- `state_reconstruction.json`: environment, protected inputs and baseline.
- `workbook_audit.json`: read-only organizer workbook audit.
- `search_policy_screen.json`: deterministic structural admission/scope screen.
- `physical_batch_manifest.json`: candidate identities and replay inputs.
- `physical_results.json`: four replay results and diagnostics.
- `model_policy_screen.json`: prior surrogate-policy comparison and HOLD decision.
- `npv_sensitivity.json`: Official CHDD decomposition and limitations.
- `timing_analysis.json`: annual timing of the best physical delta.
- `ledger.jsonl`: append-only hypotheses and decisions for this pass.
- `final_status.md`: flags and completion report.

The policy result is evidence, not a production promotion: the current order
is increasingly stop-heavy as scope grows, while the model committee remains
`HOLD` until vNext evidence is available.
