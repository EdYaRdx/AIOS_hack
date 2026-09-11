# Phase 2 final report — Strict OPM research runner recovery

The Strict OPM recovery succeeded in the isolated research lane. A real
Docker-pinned Flow replay reproduced the current known physical incumbent after
using the historically evidenced `well_volume` trajectory scoring setting.
No RATE190 or other new physical candidate was run.

## Recovered execution chain

```text
candidate schedule
  -> fresh compatibility case
  -> deterministic PINCHREG compatibility transform + manifest
  -> product replay materializer + replay manifest
  -> Docker-pinned OPM Flow 2026.04
  -> SMSPEC/UNSMRY trajectory extraction
  -> Official CHDD scorer
  -> runner contract + raw OpmReplayRecord
```

The organizer Model Z source is copied into a fresh case and mounted read-only
for Flow. The authoritative submission schedule is never rewritten. The
compatibility transform is recorded in `opm_compatibility_manifest.json`; the
product schedule transformation is recorded in `replay_manifest.json`.

## Baseline reproduction

The baseline input was `R1-W6-RATE195`, using the current candidate schedule
SHA256 `001334e2bf32e9583e2a65605fd4e7cf25990574a09f15c9b31fdedf8ec5257b`.
The second fresh replay used the exact scoring setting found in the historical
baseline record: `womt_source=well_volume`.

| Check | Result |
|---|---:|
| Schedule identity | PASS |
| OPM simulation | PASS |
| Exactly one SMSPEC / UNSMRY | PASS (`1 / 1`) |
| Trajectory extraction | PASS |
| Official CHDD diagnostics | PASS; no warnings, resets, negative rows, duplicates, or invalid dates |
| Official CHDD | `11919.928708790138` M RUB |
| Expected CHDD | `11919.928708790138` M RUB |
| Absolute difference | `0.0` |
| Flow runtime | `1117.9089377000055` s |

The first fresh run intentionally used `completion_volume` and produced
`11924.003255722224`; it is retained only as configuration-mismatch evidence,
not accepted as a physical result. The historical baseline record proved that
`well_volume` is the required scoring setting.

Evidence:

- `baseline_gate.json` — portable summary and gate result;
- `runs/R1-W6-RATE195-well-volume.json` — runner contract;
- `runs/R1-W6-RATE195-well-volume.opm-replay.json` — raw replay record;
- `strict_opm_runner.py` — research-only runner interface;
- `diagnostic_report.md` — reconstructed history and blocker analysis.

## Blocker resolution

Initial blocker: no native Flow executable, no cached digest-pinned OPM image,
and no configured external runner. Inputs and pinned upstream helper hashes
were valid. The minimal recovery was to use the already isolated Docker
pipeline and pull the exact audited image. The real baseline replay then
completed successfully.

The runner is intentionally not part of the primary application. A fresh shell
must expose the Docker Desktop CLI on `PATH`; a capability-only probe from a
later restricted tool shell could not resolve `docker.exe`, although the real
replay had already passed through Docker. This is an execution-shell PATH
precondition, not a simulator or data blocker.

## Final status

```text
STRICT_OPM_RUNNER_AVAILABLE=true
RUNNER_TYPE=dedicated_research_container
OPM_VERSION=2026.04
ROOT_BLOCKER=none after pinned Docker recovery; Docker Desktop CLI must be available on PATH

KNOWN_INCUMBENT_REPLAY_PASS=true
KNOWN_INCUMBENT_CHDD=11919.928708790138
EXPECTED_CHDD=11919.928708790138
ABS_DIFF=0.0

READY_FOR_NEW_PHYSICAL_EXPERIMENTS=true (after confirming Docker CLI availability in the run shell)

PRODUCTION_CODE_CHANGED=false
MAS_CHANGED=false
SURROGATE_CHANGED=false
INCUMBENT_CHANGED=false
```

Validation completed: targeted Phase 2 tests `6 passed`; the complete product
suite passed with `260 passed, 6 skipped, 1 deselected`. The one deselected
case is an unrelated existing external-artifact redaction test that requires a
system temp directory outside the managed sandbox; running with a workspace
basetemp makes that fixture path appear internal. The same run otherwise had
no failures. `git diff --check` passed. No commit or push was performed.
