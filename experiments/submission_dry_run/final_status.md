# Submission-day black-box dry run

Date: 2026-09-08

## Verdict

SUBMISSION_DRY_RUN_PASS=false

The product was reproduced from a fresh archive extraction, including the
offline demo, canonical provisional-surrogate screening, API/UI execution,
artifact onboarding, package acceptance, and Docker build. The final submission
gate remains closed because no defensible tracker schedule/NPV was identified,
organizer-native parity is unavailable, and the current source worktree is
uncommitted.

## Release identity

- Source HEAD during rehearsal: d73d35127d270ab807f92ae78fd5f7384d3f77fa
- Branch: main
- Package: outputs/release-candidate/submission.zip
- Package digest: reported by the final package command and external release record; not embedded here to avoid a self-referential receipt
- Package contents: source, approved configs, docs, evidence, Docker files, manifest and checksums
- .env, virtual environments, tests, caches, BLIND and model weights were absent from the package
- Approved organizer reference files were retained unchanged
- The package was rebuilt from a dirty worktree; the package manifest records this explicitly

## Clean-environment reproduction

The archive was extracted into a new temporary directory with no checkout,
virtual environment, outputs or absolute project paths. The following steps
passed:

1. Python 3.11 virtual environment creation.
2. pip install -e .[dev,surrogate].
3. aios-track2 status.
4. Missing-artifact State A verification.
5. Offline known-stub optimization.
6. External team-surrogate onboarding and manifest/checkpoint verification.
7. Canonical CLI optimization.
8. Canonical API run through a fresh host UI/API process.
9. Fresh package extraction, content/hash audit and Docker build.

## State A: no external artifact

The package intentionally excludes model weights. Without the separately
delivered artifact, team_surrogate is unavailable and the provider catalog
reports artifact_ready=false. The offline known-stub lane remains usable:

- Scenario: phase1-known-stub
- Provider: known_stub
- Horizon: 1 month
- Budget: 2
- Search width: 2
- Baseline and optimized CHDD: 1.07525
- Delta: 0.0
- Model Z verification: false

## State B: canonical provisional screening

External artifact:

- Provider: team_surrogate
- Artifact ID: wellst-v1-ec95df7f7c95
- Dataset: model-z-opm-reconciled-plus-pilot-20260902-unique01-04
- Fidelity: provisional_pretrain
- Checkpoint SHA-256:
  ec95df7f7c9564f1b72623d45f2f15f58a8200428140355e7e1d168dcc05d444
- Checkpoint size: 1117761 bytes

Canonical narrow reproduction:

- Scenario: baseline-real-initial-state-v1
- Horizon: 224 monthly points, 2007-01-01 through 2025-08-01
- Wells: 103
- MAS: OFF
- Seed: 42
- Preset: custom CLI/API override
- Evaluation budget: 2
- Search width / discrete cap: 2
- Generated candidates: 9
- Selected candidate: baseline-real-initial-state-v1-seed-n0001
- Selected well: 6
- Candidate change rows: 224
- Predicted baseline CHDD: 5185.243088568884 M RUB
- Predicted best CHDD: 5233.225587624789 M RUB
- Predicted delta: 47.982499055905464 M RUB
- Validation status: NOT_VALIDATION_READY

The same result was reproduced through CLI and API. The generated schedule
was read back by ModelZScheduleParser:

- Relative path:
  outputs/campaign/baseline_real_initial_state_v1/BASELINE_REAL_INITIAL_STATE_V1/wells_schedule.inc
- SHA-256:
  c12d817f712c23e49a3e29b8ad9d86eb54b76df595fc170926cdb1f21c6ebf16
- Size: 1024787 bytes
- Dates: 224
- Controls: 23072
- Command events: 23072
- Overwritten same-date commands: 0
- CLI/API schedule bytes: identical
- Supported-subset parse-back: true

This is an evaluator reproduction artifact, not a tracker submission claim.
The schedule differs from the baseline Model Z schedule and has not been
validated against organizer-native Model Z execution.

## Separate physical evidence

H14-001 was reproduced twice in the existing pinned local strict-OPM lane:

- Baseline Official CHDD: 11773.948156824054 M RUB
- Candidate Official CHDD: 11918.286708230084 M RUB
- Delta: 144.3385514060301 M RUB
- Uplift: 1.2259146166052466%
- Verification level: PROVISIONAL_STRICT_OPM
- Absolute difference between reproductions: 0.0 M RUB
- Organizer-native parity: not confirmed

This physical lane is separate from the provisional team-surrogate screening
and does not turn the latter into submission NPV.

## Package, Docker and UI

- Fresh package extraction passed the allowlist/content audit.
- Package manifest hashes matched all extracted allowlisted files.
- No secrets, .env, tests, weights, caches or BLIND files were present.
- Approved organizer reference files were retained unchanged.
- Fresh Docker build passed from the extracted package.
- No-artifact Docker container started and returned HTTP 200.
- Fresh host UI/API exposed exactly the approved scenario catalog, including
  experiments/campaign/configs/baseline_real_initial_state_v1.json.
- Canonical inspector showed 103 wells, 224-month optimization/evaluation
  horizons, initial state 2007-01-01, team surrogate and artifact identity.
- API run returned HTTP 200 and schedule download returned HTTP 200.
- HTML and status responses contained no POLZA_API_KEY.

## Failure recovery

| Fault | Observed behavior | Assessment |
|---|---|---|
| Missing artifact | Provider disabled; canonical run returned HTTP 503 | PASS |
| Wrong checkpoint hash | hash_mismatch; required_ready=false | PASS |
| Wrong artifact folder | Artifact reported missing; provider disabled | PASS |
| Occupied port | Bind error; recovery on port 8766 succeeded | PASS |
| Docker unavailable | Capability reported docker_daemon_unavailable | PASS |
| Invalid scenario path | API returned HTTP 404 | PASS |
| Unavailable model_z | API returned HTTP 503 | PASS |
| Non-writable output root | Raw FileExistsError; writable output root is documented | MEDIUM usability issue |

## NPV and tracker decision

| Evidence | Period / authority | Tracker use |
|---|---|---|
| Canonical narrow | 2007-01 through 2025-08; Official CHDD over provisional team surrogate | Not suitable |
| Wide-16 screening | Same AIOS-managed period; predicted surrogate trajectory | Not suitable |
| H14 | Separate PROVISIONAL_STRICT_OPM local physical lane | Not organizer-native |
| Model Z full-history | Historical organizer reference, 1991-2025 | Not an AIOS candidate |
| Model Z rebased | Historical/rebased evidence from 2007 | Not a current product candidate |

Recommendation: HOLD. No exact tracker NPV period and no defensible tracker
schedule were identified. Do not invent a tracker label from predicted CHDD,
historical Model Z evidence or local strict-OPM evidence.

## Final flags

BLACK_BOX_REPRODUCED=true
CLEAN_ENVIRONMENT_PASS=true
CANONICAL_RUN_REPRODUCED=true
FINAL_SCHEDULE_IDENTIFIED=false
TRACKER_NPV_IDENTIFIED=false
TRACKER_NPV_PERIOD_VERIFIED=false
PACKAGE_ACCEPTANCE_PASS=true
ARTIFACT_ONBOARDING_PASS=true
FAILURE_RECOVERY_ACCEPTABLE=true
INTERNAL_SUBMISSION_BLOCKERS=1
EXTERNAL_SUBMISSION_BLOCKERS=3
TESTS_PASS=true
PUSHED=false
SUBMISSION_DRY_RUN_PASS=false

Internal blocker: the release candidate was evaluated from an uncommitted
worktree and therefore needs a final sealed commit/package cycle. External
blockers: organizer-native/high-fidelity execution, protected tracker labels
and parity, and external artifact/redistribution handoff as applicable.
