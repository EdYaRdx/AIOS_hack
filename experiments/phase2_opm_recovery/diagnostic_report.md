# Phase 2 — Strict OPM research runner recovery

Status: baseline reproduction pending. This document records the recovery
diagnostics before any new physical candidate experiment.

## Scope and safety boundary

- Lane: isolated research/validation runner only.
- Strategy selected: **B — dedicated research container**, using the existing
  `run_upstream_strict_opm_replay` path and the pinned OPM Flow image.
- The primary application, MAS, surrogate, optimizer, Official CHDD logic,
  physical incumbent, and final submission files are outside this change.
- Organizer Model Z originals remain hash-checked and untouched.
- `RATE190` is forbidden until the known incumbent baseline replay passes all
  identity, simulation, trajectory extraction, and Official CHDD checks.

## History reconstructed from scripts and evidence

The current reproducible chain is:

1. `prepare_opm_compat_experiment.py` copies the immutable organizer Model Z
   deck into a fresh working directory, removes only the audited inactive
   `PINCHREG` block in the working copy, and adds an observation-only summary
   overlay. It writes `opm_compatibility_manifest.json` with source,
   transformed, overlay, include-graph, and PINCHREG hashes.
2. `prepare_opm_product_replay.py` applies a candidate product schedule to an
   immutable base schedule. It rejects duplicate date segments and writes a
   `replay_manifest.json` containing base/product/replay hashes and the
   replaced dated blocks.
3. The pinned `flow` command runs in an isolated Docker container over the
   prepared case. The runner requires exactly one `.SMSPEC` and `.UNSMRY`.
4. `export_opm_summary.py` extracts the simulator trajectory and records the
   schedule, compatibility manifest, image digest, and trajectory hashes.
5. `score_opm_replay_chdd.py` calculates the provisional strict-OPM physical
   CHDD from the extracted labels. Official CHDD remains the scoring authority;
   the result is not promoted to the optimizer or submission artifact.

Evidence for the historical runs:

- H14 RATE200: `experiments/phase17/product_reproduction.json` and
  `experiments/phase17/golden_physical_incumbent.json`. The second independent
  replay passed with CHDD `11918.286708230084` and absolute difference `0.0`.
- R1-W6-RATE195: `experiments/physical_optimization_campaign/physical_incumbent.json`,
  `candidate_materialization.json`, and
  `experiments/final_submission/release_manifest.json`. The authoritative
  submission schedule hash is
  `001334e2bf32e9583e2a65605fd4e7cf25990574a09f15c9b31fdedf8ec5257b` and the
  registered physical CHDD is `11919.928708790138`.
- replay2: the current physical registry points to the independent replay2
  record and marks independent reproduction passed with absolute difference
  `0.0`; the two-reproduction count is also recorded in the final release
  manifest.

The vendored upstream helper provenance is recorded in
`src/aios_track2/runtime/upstream_opm/__init__.py`: upstream commit
`1221e3cdfc40e02d3d8e601e22ce8a9ecb5e4eab`, with the local duplicate-date
guard explicitly listed as the only local patch.

## Blocker classification

Initial capability check, before recovery:

```text
STRICT_OPM_NATIVE_AVAILABLE=false
STRICT_OPM_DOCKER_AVAILABLE=false
STRICT_OPM_PROJECT_RUNNER_AVAILABLE=false
STRICT_OPM_INPUTS_AVAILABLE=true
STRICT_OPM_EXECUTABLE=false
docker_available=true
docker_image_present=false
project_runner_configured=false
project_runner_valid=false
reasons=native_flow_or_opm_missing; pinned_opm_image_not_present;
        project_runner_not_configured; no_executable_strict_opm_path
```

Classification: native executable/PATH was absent, the pinned Docker image was
not cached, and no external command runner was configured. Inputs, source
files, compatibility helpers, PINCHREG audit, and vendored helper hashes were
available and valid. This was an environment/availability blocker, not a
physical simulation result.

Recovery action: pull the exact digest-pinned image
`openporousmedia/opmreleases@sha256:18c497f6a918c160cd290081d4163abf6e2c349797e18e3b5669c9095044adff`
into the local Docker cache. The post-recovery capability check reports
`STRICT_OPM_DOCKER_AVAILABLE=true` and
`STRICT_OPM_EXECUTABLE=true`; native Flow and an optional project runner are
still absent but are not required by the selected isolated Docker path.

## Baseline gate

The first run is the current known incumbent:

- candidate: `R1-W6-RATE195`
- input: `experiments/physical_optimization_campaign/schedules/R1-W6-RATE195.inc`
- expected physical CHDD: `11919.928708790138` M RUB
- months: `224`
- required checks: schedule identity, simulation, trajectory extraction, and
  Official CHDD.

The first replay was intentionally run with `womt_source=completion_volume` and
produced `11924.003255722224`, which did not match the registered result. The
historical baseline record explicitly uses `womt_source=well_volume`, so this
was classified as a scoring-configuration mismatch rather than accepted as a
physical result. A fresh second replay with the historical `well_volume`
setting completed successfully and matched the registered value exactly. The
full result is recorded in `baseline_gate.json`.

Current status: **PASS**. No new physical candidate, including RATE190, was
run in this phase; the baseline gate is satisfied for future research runs.
