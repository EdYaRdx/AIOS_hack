# Git Commit Plan

This pass intentionally performs no commit and no push. The plan below is
explicit so local research and staging material cannot enter the release by
accident.

## COMMIT_TO_OFFICIAL_GITLAB

The intended commit contains the active source/docs, corrective packet, current
physical evidence needed by the runtime, and the approved incumbent schedule:

```text
README.md
docs/release-readiness.md
docs/RELEASE_READINESS.md
experiments/final_claim_manifest.json
experiments/final_release_seal.json
experiments/final_release_seal.md
experiments/phase20/release_receipt.json
experiments/final_corrective_pass/
src/aios_track2/api/ui.py
tests/test_ui_corrective.py
experiments/physical_optimization_campaign/physical_incumbent.json
experiments/physical_optimization_campaign/candidate_materialization.json
experiments/physical_optimization_campaign/schedules/R1-W6-RATE195.inc
```

Use explicit paths only:

```powershell
git add -- README.md docs/release-readiness.md docs/RELEASE_READINESS.md experiments/final_claim_manifest.json experiments/final_release_seal.json experiments/final_release_seal.md experiments/phase20/release_receipt.json experiments/final_corrective_pass src/aios_track2/api/ui.py tests/test_ui_corrective.py experiments/physical_optimization_campaign/physical_incumbent.json experiments/physical_optimization_campaign/candidate_materialization.json experiments/physical_optimization_campaign/schedules/R1-W6-RATE195.inc
git diff --cached --check
git commit -m "Finalize production release evidence and UI preflight"
git push gitlab main
git push origin main
```

After the commit, regenerate the release ZIP once more so its `source_head`
is the commit hash, then verify the final raw and canonical hashes before any
push or handoff.

## KEEP_LOCAL_EVIDENCE

Keep as review evidence unless a later release policy explicitly promotes it:

```text
experiments/final_full_audit/
experiments/physical_calibration/
experiments/physical_optimization_campaign/*.json
experiments/physical_optimization_campaign/*.md
experiments/physical_optimization_campaign/*.py
experiments/physical_optimization_campaign/round1_results/
experiments/physical_optimization_campaign/R1-*.json
experiments/physical_optimization_campaign/*.opm_case/
```

## TRACKER_ONLY

The ignored local handoff packet remains separate from the source commit:

```text
outputs/final_submission/
```

It is ready for the agreed tracker delivery channel and is not silently
presented as GitLab content.

## RELEASE_ARTIFACT_ONLY

```text
outputs/aios-track2-release-candidate-20260910.zip
release_staging/
release_staging_clean2/
release_staging_final/
```

## IGNORE

Do not stage `.env`, `.venv`, caches, `tmp-corrective-api/`, `production_search_redesign.zip`,
`artifacts/` model weights, `_incoming_model_package/`, `_adapted_challengers/`,
`_work/`, or any other local/private research payload. Do not use `git add .`.
