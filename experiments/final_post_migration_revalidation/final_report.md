OVERALL CURRENT STATE

The repository is self-contained for its tracked artifact and local submission packet, but the current canonical runtime is not valid. The 224-month real scenario fails before optimization because the checked-out initial-state CSV is CRLF while its metadata pins the LF hash. The UI/API consequently omits the canonical scenario. Strict OPM is not run by instruction; Docker and fresh clone acceptance are externally blocked by unavailable TLS/daemon paths.

LOCAL_HEAD_SHA=f130a557c06c7c55dd04ec46311f3d1eec165752
GITHUB_MAIN_SHA=f130a557c06c7c55dd04ec46311f3d1eec165752
GITLAB_MAIN_SHA=UNVERIFIED
REMOTE_PARITY=PARTIAL_UNVERIFIED

WORKTREE_CLEAN=true before audit; after the allowed audit report was created, the only non-ignored untracked path is `experiments/final_post_migration_revalidation/`

CANONICAL_ARTIFACT_TRACKED=true
CANONICAL_ARTIFACT_ID=wellst-v1-ec95df7f7c95
ARTIFACT_VERIFY_PASS=true
MANUAL_MODEL_DOWNLOAD_REQUIRED=false

PROJECT_SPECIFIC_EXTERNAL_RUNTIME_FILES=0

CURRENT_PHYSICAL_INCUMBENT=R1-W6-RATE195
PHYSICAL_BASELINE_CHDD=11773.948156824054 M RUB
PHYSICAL_INCUMBENT_CHDD=11919.928708790138 M RUB

SUBMITTED_CHDD=11919.928708790138 M RUB in the tracked local tracker_receipt.json
TRACKER_CHDD=UNVERIFIED externally; no official tracker/GitLab receipt was queryable

FINAL_SCHEDULE_SHA256=001334e2bf32e9583e2a65605fd4e7cf25990574a09b31fdedf8ec5257b

TRACKER_SCHEDULE_CHDD_SAME_CANDIDATE=true in the local packet proof

SUBMITTED_SCHEDULE_AIOS_PERIOD_ONLY=true for the local packet
SUBMITTED_CHDD_AIOS_PERIOD_ONLY=true for the local packet; external tracker not verified

AIOS_MANAGEMENT_START=2007-01-01
AIOS_MANAGEMENT_END=2025-08-01 inclusive; economic boundary 2025-09-01 exclusive

REPOSITORY_HAS_SOURCE=true
REPOSITORY_HAS_BUILD=true
REPOSITORY_HAS_CONFIG=true
REPOSITORY_HAS_README=true
REPOSITORY_HAS_RUN_INSTRUCTIONS=true
REPOSITORY_HAS_RUN_RESULTS=true

DOCKER_COMPOSE_PRESENT=false
PRIMARY_DOCKER_COMMAND=docker build -t aios-track2:release .; docker run --rm -p 8000:8000 ... aios-track2:release
DOCKER_ONE_COMMAND_READY=UNVERIFIED_DAEMON_BLOCKED

NATIVE_CANONICAL_PASS=false
DOCKER_CANONICAL_PASS=NOT_RUN_DAEMON_UNAVAILABLE
UI_API_PASS=PARTIAL: root/status/providers returned 200; canonical scenario catalog/inspector failed

TEST_COUNT=243
TESTS_PASS=false
TEST_RESULT=219 passed, 18 failed, 6 skipped

HISTORICAL_STAGING_5_FAILURES_STATUS=CURRENTLY_REPRODUCED

SECRETS_FOUND=0

README_CURRENT=PARTIAL
DOCUMENTATION_CURRENT=PARTIAL
OLD_GITLAB_BLOCKER_CLAIMS_STALE=true as historical claims; current GitLab reachability is UNVERIFIED

RELEASE_PACKAGE_STATUS=REBUILT_IN_TEMP_PASS; the historical checkout ZIP is absent and the default package excludes the artifact and final_submission packet

CRITICAL_OPEN=1
HIGH_OPEN=4
MEDIUM_OPEN=5

HACKATHON_PRODUCTION_READY=false
RELEASE_CANDIDATE_READY=false
CODE_FREEZE_READY=false
TRACKER_HANDOFF_READY=false

READY_FOR_FINAL_CORRECTIVE_PASS=true

Key current findings:

- Critical: `initial_state_2007-01-01.csv` metadata/Git LF hash is `7416bdf...`, current CRLF working-tree hash is `72d05e...`; native canonical CLI raises `InitialStateValidationError`.
- High: pinned Strict OPM source hash for `prepare_opm_product_replay.py` expects `F21028...`, while the current LF-normalized source is `5E510F...`.
- High: `experiments/final_submission` is tracked and locally consistent, but its release metadata contains stale HEAD/worktree/package fields and points the final schedule to missing `outputs/final_submission/wells_schedule.inc`.
- High/external: GitLab `git ls-remote` and GitHub fresh clone both failed with Schannel TLS handshake errors; GitHub ref query itself succeeded and matched local HEAD.
- Medium: active `docs/release-readiness.md` still describes the older uncommitted `09f21df` state; README `Submission=false` wording is ambiguous.

The exact evidence and corrective actions are recorded in the JSON files in this directory. No production source, optimizer, economics, Official CHDD, physical incumbent, surrogate weights, MAS policy, constraints, submission schedule, README/docs, Docker files, Git config, commits, organizer originals or BLIND inputs were changed. No expensive Strict OPM run was performed.

STOP.
