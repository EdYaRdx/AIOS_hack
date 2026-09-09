# Final MAS / Search Evidence Status

## Decision

The identified MAS failure mode was planner/SearchPlan behavior: the old
seed-42 MAS path requested non-executable regional families and admitted a
rate candidate instead of the useful STOP prefix. The fixed policy now uses
bounded typed intents and deterministic balanced admission. Legacy remains the
production default until live A/B and physical replay gates pass.

## Results

- Old MAS OFF, width 2: `5233.225588`, delta `47.982499`.
- Old MAS ON, seed 42, width 2: `5185.562178`, delta `0.319090`.
- Fixed typed policy, canonical surrogate, budget 256, cap 16: `5235.051104`, delta `49.808016`, uplift `0.96057%`.
- Best observed bounded multi-well candidate: `5218.564469`, wells `6, 66`, not physically replayed.

## Physical Boundary

- Physical baseline: `11773.948156824054` M RUB.
- H14-001 incumbent: `11918.286708230084` M RUB, delta `144.3385514060301`, reproduced twice with absolute difference `0.0`.
- No new Strict OPM replay was run. Predicted surrogate CHDD is not a physical winner.

## Flags

- `MAS_ROOT_CAUSE_FIXED=true`
- `MAS_SEARCH_INTENT_IMPROVED=true`
- `MAS_PHYSICAL_BENEFIT_CONFIRMED=false`
- `H14_RECALL_SUPPORTED=false`
- `MULTIWELL_GENERATION_READY=true`
- `MULTIWELL_PHYSICAL_BENEFIT_CONFIRMED=false`
- `SEARCH_DIVERSITY_READY=true`
- `ACTION_FAMILY_BIAS_FIXED=true`
- `NEW_PHYSICAL_WINNER_FOUND=false`
- `PHYSICAL_BASELINE_CHDD=11773.948156824054`
- `OLD_H14_CHDD=11918.286708230084`
- `BEST_NEW_CHDD=5235.051104321841`
- `BEST_NEW_DELTA=49.808015752957544`
- `BEST_NEW_UPLIFT=0.9605724341595807`
- `FINAL_PHYSICAL_INCUMBENT=H14-001`
- `REPLAY_REPEATABLE=true`
- `OFFICIAL_CHDD_AUTHORITY_PRESERVED=true`
- `TESTS_PASS=true`
- `DOCKER_PASS=true`
- `ORGANIZER_ORIGINALS_CHANGED=false`
- `BLIND_TOUCHED=false`
- `PUSHED=false`
- `PRODUCTION_SEARCH_POLICY_READY=false`
- `PREPRODUCTION_READY=false`

## Artifacts

- `mas_fix_evidence.json`
- `search_policy_comparison.json`
- `multiwell_evidence.json`
- `strict_opm_finalists.json`
- `physical_incumbent.json`
