# Surrogate vNext rerun contract

This is the exact product-side gate for comparing a delivered surrogate vNext
with the frozen reference `wellst-v1-ec95df7f7c95`. It is not a campaign plan.

## Inputs that must remain fixed

Use the canonical scenario
`experiments/campaign/configs/baseline_real_initial_state_v1.json` and a new
isolated artifact directory. Do not overwrite the current artifact or modify
organizer files. Keep:

- real initial state `2007-01-01`, 103 wells;
- 224-month horizon and the same baseline schedule;
- constraints, risk configuration, CHDD configuration, and `normal` profile;
- seeds `42`, `43`, `44`;
- total evaluation budget `2` and `max_discrete_candidates=2` for this frozen
  diagnostic protocol;
- MAS OFF and MAS ON ordering and the same output schema.

The low budget is intentional: it is the recorded bounded diagnostic, not a
claim of campaign-scale optimization. A different budget must receive a new
protocol ID and must not overwrite this evidence.

## Gate sequence

Stop and report on the first failed gate:

1. Validate the vNext artifact manifest, artifact/checkpoint hashes, feature and
   target schemas, dataset/split metadata, well inventory, and runtime context.
2. Verify compatibility with the real initial state and its recorded hashes.
3. Run direct inference for `103 x 224` monthly points; require expected shape,
   finite outputs, valid units, and `TrajectoryValidator` acceptance.
4. Run the exact MAS OFF benchmark for seeds `42/43/44`.
5. Run the exact MAS ON benchmark for seeds `42/43/44`.
6. Run the same MAS OFF horizon sensitivity at `12/48/120/224` months.
7. Evaluate Phase 9 hard-negative families (`HYP-007`, `HYP-008`, `HYP-009`,
   and `HYP-010`) through the existing screening/replay evidence path. Do not
   broaden this into a new campaign.
8. Compare ec95 and vNext under identical inputs for ranking, uplift sign,
   false positives, selected schedules, schedule hashes, runtime, and
   candidates/sec.
9. Record provider provenance, constraints, rejection counts, MAS traces, and
   all validation statuses. Never include secrets, model weights, or large
   transient outputs in the package.
10. Make an explicit `PROMOTE` or `REJECT` decision and preserve the evidence.
11. Only after promotion may a bounded strict OPM validation be considered.
12. Only after that validation may Autonomous Campaign #2 be considered.

## Executable runner

The current frozen reference can be regenerated with:

```powershell
.\.venv\Scripts\python.exe experiments/surrogate_benchmark/phase10_pre_vnext/run_benchmark.py `
  --scenario-path experiments/campaign/configs/baseline_real_initial_state_v1.json `
  --output-dir outputs/phase10_pre_vnext_reference
```

For a staged vNext artifact, pass its isolated directory without changing the
canonical scenario contract:

```powershell
.\.venv\Scripts\python.exe experiments/surrogate_benchmark/phase10_pre_vnext/run_benchmark.py `
  --scenario-path experiments/campaign/configs/baseline_real_initial_state_v1.json `
  --artifact-path artifacts/team_surrogate/<vnext-artifact-directory> `
  --output-dir outputs/phase10_pre_vnext_vnext
```

The resulting JSONL must be reviewed against this package, not silently merged
over it. Strict OPM is not invoked by this runner.
