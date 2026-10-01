# Evaluator UI runbook

> **UI snapshot notice (2026-10-02).** This runbook describes the older UI/product registry. The committed ui branch has not received the local UI review fixes; its R1 labels do not identify the final CANDIDATE_SAFE packet. Follow [the defense demo script](defense/05_DEMO_SCRIPT.md) and verify the exact build before presenting.

This is the short path through the current evaluator-facing workspace. It
does not replace the API or change the numerical runtime.

## Read the first screen

The top snapshot separates three claims:

- `PREDICTED_SURROGATE`: Official CHDD applied to a provider trajectory for
  search and ranking. It is not a strict OPM result.
- `PROVISIONAL_STRICT_OPM`: stored current R1-W6-RATE195 physical evidence,
  reproduced twice with zero absolute difference in the approved evidence
  package. H14-001 is historical evidence.
- `ORGANIZER_REFERENCE`: the physical reference and organizer-native parity
  boundary. `NOT_CONFIRMED` is an honest release state, not a UI failure.

The readiness gates and Strict OPM panel are independent. A working API, an
available team artifact, stored physical evidence and current replay capability
are different facts and are shown separately.

## Run a smoke

1. Select `phase1-known-stub` (Smoke, 1 month, demo initial state).
2. Select `known_stub` or `synthetic_mock`.
3. Keep MAS `OFF` for a deterministic offline run.
4. Keep the default seed and use a small evaluation budget.
5. Press `Run experiment`.

Inspect the result cards, verification badges, top candidates, runtime
diagnostics and the `wells_schedule.inc` download.

## Run the canonical benchmark

1. Select `baseline-real-initial-state-v1` (Canonical, 224 months, 103 wells,
   initial state `2007-01-01`).
2. Select `team_surrogate` only when the approved artifact is available.
3. Use MAS `OFF` for the reproducible benchmark path.
4. Keep `Optimization budget` and `Search width / max discrete candidates`
   separate. The evidence-backed canonical preset is `Recommended Wide-16`;
   it sets width `16` without changing the evaluation budget, and its tested
   preset also raises `max_selected_wells` from `1` to `2`.
5. Review the scenario inspector before running: provider, artifact identity,
   predicted status and the separate physical Strict OPM reference.

The canonical product evidence is predicted CHDD, approximately
`5185.243089 -> 5235.051104` for the recommended width-16 configuration.
This is a surrogate-backed product result, not submission NPV. It is evidence
for the expanded preset, not a width-only causal experiment.

## Read the result

The result area is ordered for review:

1. predicted baseline, best candidate, delta, uplift and runtime;
2. provenance and verification badges;
3. search accounting: budget, width, raw/unique/admitted candidates,
   challenger evaluations, surrogate/Official CHDD calls, beam, iterations and
   budget exhaustion;
4. selected candidate, changed wells and Official CHDD decomposition;
5. top candidates, MAS/agent trace and optimizer diagnostics.

Technical JSON stays in expandable panels. The agent trace is an audit trace,
not a chain-of-thought transcript.

## Handoff boundary

The run download is the generated `wells_schedule.inc`. Economic reporting
must use the AIOS-controlled period and the authority shown in the report.
Do not rename predicted surrogate values as strict OPM, and do not rename
provisional R1 evidence as organizer-native parity. The Handoff section in the
UI repeats these release boundaries and current external blockers.

## Unavailable states

An unavailable provider remains disabled in the approved catalog. For
`team_surrogate`, check the artifact status panel and install the approved
artifact under the documented local path. MAS `ON` requires the configured live
LLM route; MAS `OFF` remains the offline fallback for evaluator smoke.

## Run lifecycle and recovery

The UI sends a safe `requested_run_id`, disables the Run button while that run
is active, and polls `GET /api/runs/{run_id}/status`. The status record is
durable in the run directory and uses `running`, `completed`, or `failed`
states. A failed run leaves the form available for a new attempt; its error
response contains a short typed message, while detailed diagnostics remain in
server logs.

The browser-facing run report exposes download URLs rather than host
filesystem paths. The CLI and internal report files retain their existing
artifact paths because those are runtime packaging details, not evaluator API
data. `GET /api/runs?limit=100` is the bounded history surface used by the UI.
