# Zero-loss migration commit record

The migration scope was explicit. Unrelated dirty or untracked research files
remain untouched. The final submission snapshot is tracked under
`experiments/final_submission/` so the current handoff packet is present in a
fresh clone; the ignored generated `outputs/` tree is not staged.

Primary commit message:

```text
Make AIOS Track 2 self-contained for deployment
```

Proposed explicit staging command:

```powershell
git add -- .dockerignore .gitattributes .gitignore Dockerfile README.md `
  docs/artifacts.md docs/final_status.md docs/getting-started.md `
  docs/limitations.md docs/operator-guide.md docs/release-candidate-runbook.md `
  docs/release-readiness.md docs/reproducibility.md docs/surrogate_integration.md `
  docs/troubleshooting.md experiments/final_claim_manifest.json `
  experiments/phase17/artifact_manifest.json src/aios_track2/runtime/artifacts.py `
  tests/test_self_contained_portability.py `
  artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/manifest.json `
  artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/metrics.json `
  artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/model_config.json `
  artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/model_state_dict.pt `
  artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/normalization.json `
  artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/runtime_context.json `
  artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/runtime_context.npz `
  experiments/final_self_contained_portability/dependency_inventory.json `
  experiments/final_self_contained_portability/artifact_inventory.json `
  experiments/final_self_contained_portability/artifact_integrity.json `
  experiments/final_self_contained_portability/gitignore_changes.json `
  experiments/final_self_contained_portability/docker_portability.json `
  experiments/final_self_contained_portability/fresh_checkout_acceptance.json `
  experiments/final_self_contained_portability/fresh_clone_acceptance.json `
  experiments/final_self_contained_portability/remote_clone_acceptance.json `
  experiments/final_self_contained_portability/secret_scan.json `
  experiments/final_self_contained_portability/validation.json `
  experiments/final_self_contained_portability/final_report.md `
  experiments/final_self_contained_portability/final_report.json `
  experiments/final_self_contained_portability/git_commit_plan.md `
  experiments/final_submission/
git commit -m "Make AIOS Track 2 self-contained for deployment"
```

The seven artifact files are explicitly listed so a future staging operation is
reviewable. Do not use `git add .` for this worktree because unrelated research
and local staging files are present.

Executed commits:

- `c19a98dbbd9e2ff19c0d277445a7510dd8c28868` — `Make AIOS Track 2 self-contained for deployment`
- `9079812a1f5806b70d5eba3401b5c71e0bea5038` — `Preserve canonical artifact bytes across clones`

The corrective commit is present on GitHub. Official GitLab accepted the first
commit but closed SSH access before the corrective push; this is recorded as
the sole remote parity blocker.
