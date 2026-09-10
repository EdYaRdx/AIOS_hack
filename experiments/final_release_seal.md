# Final Release Seal

**Status:** CURRENT LOCAL CORRECTIVE PASS

This seal records the authoritative local release candidate for the AIOS Track
2 repository. It is release metadata, not a runtime feature. No push was
performed during this seal.

## Heads and Package

- Starting head: `ea816b15825f49d5093372a10886f1e341bd0338`
- Final product/source head at corrective-pass start: `09f21df5a21ffaf5ab520d6387a13d829cff46ac`
- Package: `outputs/aios-track2-release-candidate-20260910.zip`
- Raw package SHA-256: `de2bfb47646e00143932a0b5899b8c622241b41755de720a16ef7964937a9423`
- Canonical package SHA-256: `e53a51ffa03f6f4c8774fa76479cdb79bfb142d97492234219fa48e80494db20`
- Package contents: 240 source files, 242 ZIP entries, 18268173 bytes
- Package source tree: `src/aios_track2`

The package is a generated local release artifact. This corrective pass is
uncommitted, so the release state retains the dirty-worktree boundary and the
ZIP must be rebuilt again after the intended source commit.

The package excludes `.env`, virtual environments, caches, generated outputs,
and external surrogate weights. Organizer originals and Official CHDD were
not modified.

## Evidence Preserved

### Current physical incumbent

- Candidate: `R1-W6-RATE195`
- Control: well `6`, injector, `RATE195`
- AIOS management period: `2007-01-01` through `2025-08-01`
- Baseline Official CHDD: `11773.948156824054 M RUB`
- Candidate Official CHDD: `11919.928708790138 M RUB`
- Delta: `+145.98055196608402 M RUB`
- Uplift: `+1.2398606654427577%`
- Verification: `PROVISIONAL_STRICT_OPM`, two reproductions, absolute difference `0.0`
- Schedule SHA-256: `001334e2bf32e9583e2a65605fd4e7cf25990574a09f15c9b31fdedf8ec5257b`
- Official CHDD authority: `OfficialChddAdapter/Official CHDD`
- Organizer-native validation: **NOT CONFIRMED**

The physical lane is separate from the predicted surrogate lane. MAS is
optional/advisory, and no MAS physical benefit or multiwell production result
is claimed.

### Historical H14 physical evidence

- Baseline Official CHDD: `11773.948156824054 M RUB`
- Candidate Official CHDD: `11918.286708230084 M RUB` (historical only)
- Delta: `+144.3385514060301 M RUB`
- Uplift: `+1.2259146166052466%`
- Verification: `PROVISIONAL_STRICT_OPM`
- Reproductions: 2, absolute difference `0.0`
- Organizer-native Model Z parity: **NOT CONFIRMED**

The golden evidence and product reproduction remain in
`experiments/phase17/golden_physical_incumbent.json` and
`experiments/phase17/product_reproduction.json`. Official CHDD remains the
economic authority.

### Canonical predicted benchmark (recommended Wide-16)

- Scenario: `baseline-real-initial-state-v1`
- Provider: `team_surrogate`
- Artifact: `wellst-v1-ec95df7f7c95`
- Baseline Predicted CHDD: `5185.243088568884`
- Best Predicted CHDD: `5235.051104321841`
- Delta: `49.808015752957544`
- Search width: `16`; evaluation budget: `256`; selected well: `76`
- Status: predicted, unverified by Model Z; provisional surrogate screening
- Schedule supported-subset parse-back: passed

This is not a strict-OPM or submission-NPV claim.

## Artifact Delivery

The required checkpoint is intentionally delivered outside Git and outside the
release ZIP. The declared identity is:

- Artifact ID: `wellst-v1-ec95df7f7c95`
- Checkpoint SHA-256: `ec95df7f7c9564f1b72623d45f2f15f58a8200428140355e7e1d168dcc05d444`
- Install path: `artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42`

Fail-closed checks were reproduced in a clean temporary copy: missing artifact
returns `missing`, wrong identity returns `hash_mismatch`, and the correct
artifact returns `ready`. `known_stub` and `synthetic_mock` do not require it.

## Release Checks

- Extracted package: passed; package manifest, source head, file count and
  exclusions verified
- Docker release image: passed; package image built and HTTP smoke passed for
  `/`, `/api/status` and `/api/scenarios`
- Scenario catalog: passed; three approved entries are exposed, including
  `experiments/campaign/configs/baseline_real_initial_state_v1.json`
- Canonical inspector: passed; 103 wells, 224-month optimization/evaluation
  horizons, real initial state `2007-01-01`, `team_surrogate`, and recommended
  search width 16 are present
- Canonical run and schedule parse-back: passed in the local artifact-enabled
  checkout
- No new OPM replay was required: the seal changes do not touch the physical
  runner, schedule serializer, or CHDD implementation
- CI precheck: ready; `.gitlab-ci.yml` installs the project and runs tests,
  compileall and `pip check`

## Remaining External Conditions

There are no internal engineering or documentation blockers identified in this
seal. External conditions remain:

1. The required surrogate artifact must be delivered and installed separately.
2. Organizer-native Model Z parity, protected labels, and official submission
   NPV remain unavailable in the current environment.

Recommended local tag: `v0.1.0-phase20-release-candidate`.

Freeze recommendation: `PREPRODUCTION_READY=true`,
`SUBMISSION_FREEZE_READY=false` until the corrective changes are committed,
`SUBMISSION_READY_NOW=false`, and `DEVELOPMENT_FREEZE_RECOMMENDED=true`.

For a later explicit push, use:

```powershell
git push origin main
git push gitlab main
```
