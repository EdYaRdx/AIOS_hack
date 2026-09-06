# Final Release Seal

**Status:** CURRENT

This seal records the authoritative local release candidate for the AIOS Track
2 repository. It is release metadata, not a runtime feature. No push was
performed during this seal.

## Heads and Package

- Starting head: `ea816b15825f49d5093372a10886f1e341bd0338`
- Final product/source head: `345428908d2896246911a65e6a5f5206598dd3a2`
- Package: `outputs/phase20/submission_candidate_final.zip`
- Raw package SHA-256: `078a8f041d339d4001f147a2df5268a19ed7adfe121749b5e75f9892f74c042d`
- Canonical package SHA-256: `43037a956be371bed1ff5aec9482ae7f29d4f0aeaf413d108517508579f9eb72`
- Package contents: 216 source files and 218 ZIP entries
- Package source tree: `src/aios_track2`

The package was rebuilt from the clean product commit above. The final seal
files and the updated Phase 20 receipt are post-package release metadata and
are intentionally outside the package allowlist, so they do not change the
package bytes or create a self-referential commit/hash.

The package excludes `.env`, virtual environments, caches, generated outputs,
and external surrogate weights. Organizer originals and Official CHDD were
not modified.

## Evidence Preserved

### H14 physical incumbent

- Baseline Official CHDD: `11773.948156824054 M RUB`
- Candidate Official CHDD: `11918.286708230084 M RUB`
- Delta: `+144.3385514060301 M RUB`
- Uplift: `+1.2259146166052466%`
- Verification: `PROVISIONAL_STRICT_OPM`
- Reproductions: 2, absolute difference `0.0`
- Organizer-native Model Z parity: **NOT CONFIRMED**

The golden evidence and product reproduction remain in
`experiments/phase17/golden_physical_incumbent.json` and
`experiments/phase17/product_reproduction.json`. Official CHDD remains the
economic authority.

### Canonical predicted benchmark

- Scenario: `baseline-real-initial-state-v1`
- Provider: `team_surrogate`
- Artifact: `wellst-v1-ec95df7f7c95`
- Baseline Predicted CHDD: `5185.243088568884`
- Best Predicted CHDD: `5233.225587624789`
- Delta: `47.982499055905464`
- Status: development-only, provisional surrogate prediction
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
`SUBMISSION_FREEZE_READY=true`, `SUBMISSION_READY_NOW=false`, and
`DEVELOPMENT_FREEZE_RECOMMENDED=true`.

For a later explicit push, use:

```powershell
git push origin main
git push gitlab main
```

