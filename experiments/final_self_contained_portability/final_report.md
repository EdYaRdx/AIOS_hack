# Zero-loss migration report

Date: 2026-09-10

## Scope

This migration packages the current AIOS Track 2 runtime for a fresh laptop.
It does not change optimizer logic, economics, Official CHDD, physical
incumbent, surrogate weights or normalization, MAS policy, constraints, or
physical evidence. Organizer originals and BLIND inputs were not changed.

## Self-contained runtime

The canonical `team_surrogate` artifact is repository-owned at
`artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42`.
It is `wellst-v1-ec95df7f7c95`, contains exactly seven files, and totals
1,117,761 bytes. The largest file is `model_state_dict.pt` at 1,105,746 bytes.
All seven files match the authoritative comparison copy byte-for-byte and
`aios-track2 artifacts verify` passes.

The canonical scenario, initial-state CSV and metadata, baseline Model Z
schedule, and official CHDD runtime inputs are repository-owned and use
repository-relative paths. Native and Docker runs do not require a manual
project-specific model download or a host artifact mount.

## Acceptance evidence

The root worktree passed `243 tests`, compileall, pip check, and diff check.
Native and freshly rebuilt Docker runs passed for known-stub and canonical
`team_surrogate`. The canonical offline smoke reproduced:

```text
baseline Predicted CHDD = 5185.243088568884
best Predicted CHDD     = 5233.225587624793
delta                   = 47.9824990559051
```

The Docker API/UI smoke returned HTTP 200, listed the canonical scenario, and
showed 103 wells, 224/224 months, initial state 2007-01-01,
`team_surrogate`, and artifact `wellst-v1-ec95df7f7c95`. The canonical API run
completed successfully.

A clean staging equivalent also passed artifact verification and both runtime
smokes. Its complete historical pytest suite was not green on this Windows
checkout (`232 passed, 5 failed, 6 skipped`) because existing byte-sensitive
pre-vnext and pinned Strict OPM checks depend on checkout line endings/source
availability. This remains explicitly recorded rather than hidden; it is
outside the canonical runtime path.

Strict OPM was not run. The authoritative physical state is unchanged:
`R1-W6-RATE195`, schedule SHA256
`001334e2bf32e9583e2a65605fd4e7cf25990574a09f15c9b31fdedf8ec5257b`, physical
CHDD `11919.928708790138 M RUB`, and submitted Official CHDD
`11773.948156824054 M RUB`. Organizer-native parity and high-fidelity Model Z
verification remain separate gates.

## Transfer package

The current final submission snapshot is tracked under
`experiments/final_submission/`, including the approved `wells_schedule.inc`,
tracker receipt, release state, candidate inventory, release manifest, and
packet README. The ignored `outputs/final_submission/` source was verified
byte-identical before copying the packet; the physical schedule hash was
unchanged.

`outputs/laptop_migration/` contains `LAPTOP_START_HERE.md`,
`SECRETS_TO_TRANSFER.md`, a generated file manifest, checksums, and the
portable offline bundle. The bundle excludes `.git`, virtual environments,
caches, Docker images/cache, temporary runs, raw unnecessary OPM outputs, and
actual secrets. Its final path, size, and SHA256 are recorded in
`outputs/laptop_migration/transfer_manifest.json`.

## Git state

The required migration commit is prepared from an explicit path list. GitLab
SSH reachability was checked and the server closed the connection before
repository access; GitHub remote read access is available. Push results and
remote clone acceptance are recorded in `remote_clone_acceptance.json` after
the commit/push attempt. No force push is permitted.
