# Release-candidate runbook

This is the shortest supported path for a fresh checkout, an evaluator demo
and a release handoff. It is intentionally separate from historical Phase
status files.

For the evaluator-facing sequence, evidence labels and tracker handoff, use
[evaluator-briefing.md](evaluator-briefing.md).

## 1. Install and check the checkout

Run from the repository root with Python 3.11 or 3.12:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,surrogate]"
.\.venv\Scripts\aios-track2.exe status
```

`status` is a non-secret readiness snapshot. It does not prove live Polza
availability and it does not run Strict OPM.

## 2. Run the offline smoke

This path needs no API key, Docker daemon or external model artifact:

```powershell
.\.venv\Scripts\aios-track2.exe optimize `
  --scenario configs/phase1.known_stub.json `
  --optimization-budget 2 `
  --search-width 2
```

The command writes a run directory under `outputs/runs/<run_id>/`, including a
stable report, manifest and `wells_schedule.inc`. The result is development
evidence, not Model Z physical truth.

## 3. Start the UI/API

Host process:

```powershell
.\.venv\Scripts\aios-track2.exe serve --host 127.0.0.1 --port 8000 --output-root outputs
```

Open <http://127.0.0.1:8000>. The approved catalog contains Smoke, Quick Demo
and the canonical 224-month scenario. The browser submits scenario IDs, never
arbitrary filesystem paths.

Docker Compose, offline (primary evaluator path):

```powershell
docker compose up --build
```

Stop it with:

```powershell
docker compose down
```

The image contains source, configuration, approved scenarios, organizer
reference files and the seven-file canonical inference artifact. It does not
contain `.env`; `./outputs` is the relative writable volume. No host Python or
host artifact mount is needed. MAS is present in this path as offline/typed MAS
when no `POLZA_API_KEY` is configured. Compose forwards optional `POLZA_*`
settings from an ignored root `.env`; with a non-empty key the same Compose
runtime exposes the live Polza provider for MAS ON.

## 4. Verify the canonical artifact

Before selecting `team_surrogate`:

```powershell
.\.venv\Scripts\aios-track2.exe artifacts status
.\.venv\Scripts\aios-track2.exe artifacts verify
```

Expected state for the declared artifact is `ready` and `required_ready=true`.
Missing files, an invalid manifest, a wrong checkpoint hash or an unsafe
delivery-manifest path are blocked. The UI disables an unavailable provider
and the API rejects a run before the optimizer starts.

The release package does not include weights by default. An opt-in artifact
package must point to a real, complete directory:

```powershell
.\.venv\Scripts\aios-track2.exe package `
  --output outputs/submission_with_artifact.zip `
  --include-artifact artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42
```

This option is subject to artifact ownership and redistribution permission. The
standard checkout and Docker image do not depend on that extra package step.

## 5. Run the canonical predicted benchmark

Use the UI or the equivalent API request. For the frozen narrow evidence:

```powershell
.\.venv\Scripts\aios-track2.exe optimize `
  --scenario experiments/campaign/configs/baseline_real_initial_state_v1.json `
  --optimization-budget 2 `
  --search-width 2
```

For the recommended expanded search evidence, use the UI preset
`recommended_wide_16` or the equivalent API fields:

```json
{
  "scenario": "baseline-real-initial-state-v1",
  "trajectory_provider": "team_surrogate",
  "mas_enabled": false,
  "seed": 42,
  "optimization_budget": 256,
  "search_preset": "recommended_wide_16",
  "search_width": 16,
  "search_profile": "normal"
}
```

The current predicted wide-16 evidence is approximately
`5185.243089 -> 5235.051104 M RUB`, delta `49.808016`. This is Official CHDD
applied to a provisional surrogate trajectory. It is not strict OPM and is not
organizer submission NPV. The preset also sets `max_selected_wells=2`; the
frozen narrow benchmark uses `max_selected_wells=1`. This is an expanded preset,
not a width-only causal experiment.

## 6. Read the result and hand off the schedule

Open the run result in the UI or fetch:

```text
GET /api/runs/<run_id>
GET /api/runs/<run_id>/trace
GET /api/runs/<run_id>/schedule
```

Download `/api/runs/<run_id>/schedule` as `wells_schedule.inc`. Report the
AIOS-controlled period only. Keep the following evidence lanes separate:

| Lane | Meaning | Allowed claim |
|---|---|---|
| Predicted surrogate | Search/ranking trajectory plus Official CHDD | provisional predicted CHDD |
| Current R1 physical evidence | Stored/replayed local Strict OPM incumbent; H14 is historical | `PROVISIONAL_STRICT_OPM` |
| Organizer reference | Native organizer parity and protected labels | not confirmed locally |

The strongest predicted schedule is the selected schedule from the canonical
run whose report, seed, budget, search preset, provider artifact and schedule
hash are retained together. Do not substitute the stored R1 physical schedule
or historical H14 schedule for the predicted canonical schedule, or vice versa.

## 7. Release package and final checks

Build the secret-safe deterministic package only after source changes are
complete:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall -q src tests experiments
.\.venv\Scripts\python.exe -m pip check
git diff --check
.\.venv\Scripts\aios-track2.exe package --output outputs/submission.zip
```

The package contains source, active documentation, accepted ADRs, approved
scenarios, release evidence and `package_manifest.json`/`checksums.sha256`.
It excludes tests, `.env`, caches, `.venv`, generated outputs and weights
unless an artifact is explicitly supplied.

The package receipt is evidence for a particular source snapshot. Rebuild it
after any source or documentation change; do not reuse a stale ZIP digest.

## 8. Physical verification boundary

Inspect prerequisites without running Flow:

```powershell
.\.venv\Scripts\aios-track2.exe opm-capability
```

Run `verify-golden-physical` only when the pinned Strict OPM lane is explicitly
intended. A blocked or unavailable replay is a typed external blocker, not a
predicted result. Organizer-native Model Z parity and protected submission NPV
remain separate release gates.
