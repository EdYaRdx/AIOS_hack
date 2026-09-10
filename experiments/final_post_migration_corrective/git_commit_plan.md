# Explicit staging plan

No commit or push was performed. The current branch is `main` at
`f130a557c06c7c55dd04ec46311f3d1eec165752`; the worktree is intentionally
dirty with corrective changes.

When commit authority is granted, stage only this explicit set:

```text
.gitattributes
README.md
compose.yaml
docs/getting-started.md
docs/artifacts.md
docs/operator-guide.md
docs/release-candidate-runbook.md
docs/release-readiness.md
experiments/final_submission/release_manifest.json
experiments/final_submission/release_state.json
experiments/final_submission/tracker_receipt.json
experiments/surrogate_benchmark/phase10_pre_vnext/manifest.json
src/aios_track2/runtime/initial_state.py
src/aios_track2/runtime/opm.py
src/aios_track2/runtime/packaging.py
src/aios_track2/runtime/upstream_opm/__init__.py
tests/test_phase8_campaign.py
experiments/final_post_migration_corrective/triage.json
experiments/final_post_migration_corrective/fixes.json
experiments/final_post_migration_corrective/test_failures_resolution.json
experiments/final_post_migration_corrective/line_ending_fix.json
experiments/final_post_migration_corrective/docker_compose_acceptance.json
experiments/final_post_migration_corrective/release_metadata_validation.json
experiments/final_post_migration_corrective/final_report.md
experiments/final_post_migration_corrective/final_report.json
experiments/final_post_migration_corrective/git_commit_plan.md
```

Use explicit path arguments; do not use `git add .`. Review the diff, rerun the
full validation suite, rebuild the release ZIP after the intended commit, then
query both GitHub and the official GitLab HTTPS remote before pushing. Leave the
pre-existing `experiments/final_post_migration_revalidation/` audit directory
outside this corrective staging set unless separately approved.
