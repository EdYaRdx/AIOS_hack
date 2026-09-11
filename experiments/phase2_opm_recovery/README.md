# Phase 2 Strict OPM recovery lane

`strict_opm_runner.py` is a research-only wrapper around the audited
`run_upstream_strict_opm_replay` pipeline. It does not participate in normal
optimization or application runtime.

The runner accepts a candidate product schedule and writes two artifacts:

- a raw `OpmReplayRecord` (`--record-output`), produced by the existing
  compatibility → product replay → pinned Flow → trajectory → Official CHDD
  pipeline;
- a small runner contract (`--output`) with simulation status, physical output,
  Official CHDD status, hashes, runtime, and Flow log summaries.

Example baseline gate, using the known physical incumbent:

```powershell
python experiments/phase2_opm_recovery/strict_opm_runner.py `
  --schedule experiments/physical_optimization_campaign/schedules/R1-W6-RATE195.inc `
  --output experiments/phase2_opm_recovery/runs/R1-W6-RATE195.json `
  --record-output experiments/phase2_opm_recovery/runs/R1-W6-RATE195.opm-replay.json `
  --working-root outputs/phase2_opm_recovery/R1-W6-RATE195.opm_case `
  --source-root external/organizer/model_z/original/extracted/Model_Z `
  --base-schedule external/organizer/model_z/original/extracted/Model_Z/Model_Z_sch.inc `
  --baseline-record experiments/campaign/replays/baseline_local_strict_opm.json `
  --candidate-id R1-W6-RATE195 `
  --womt-source well_volume `
  --months 224 `
  --timeout-seconds 1800
```

The command fails closed for missing schedules, stale/non-fresh run roots,
invalid records, and hash-mismatched resume attempts. `--resume` verifies the
existing raw record against the input schedule without rerunning Flow.
`--cleanup` removes only the explicitly named `.opm_case` directory after its
contract has been written.

The authoritative submission schedule remains
`experiments/final_submission/wells_schedule.inc`; this lane never rewrites it.
