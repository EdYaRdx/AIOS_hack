# Overnight NPV challenger campaign

Campaign status: **screening_complete_physical_runner_unavailable**
Started: `2026-09-11T01:55:25.350329+00:00`
Finished: `2026-09-11T02:17:58.713534+00:00`

## Safety and authority

- Rollback reference HEAD: `fe1fe4298a8d50495f15a460164cf94664f2a5fe`
- Current physical incumbent: `R1-W6-RATE195`
- Current Official CHDD: `11919.928708790138` M RUB
- Current uplift: `1.2398606654427577`%
- Incumbent schedule SHA256: `001334e2bf32e9583e2a65605fd4e7cf25990574a09f15c9b31fdedf8ec5257b`
- Independent reproductions: `2`, absolute diff `0.0`
- `PHYSICAL_RUNNER_AVAILABLE=false`; reasons: `native_flow_or_opm_missing; pinned_opm_image_not_present; project_runner_not_configured; no_executable_strict_opm_path`
- No incumbent, submission schedule, surrogate artifact, or Official CHDD source was modified.
- No physical CHDD is inferred from surrogate output.

## Campaign result

- Physical runs: **0** (blocked before execution).
- Physical failures: **0**; no fictitious physical result recorded.
- Surrogate/MAS screening runs completed: **9**.
- Unique screen schedules: **4**.
- Screening values are provisional ranking signals only; promotion requires two identical Strict OPM replays.

## Surrogate shortlist

| Rank | Candidate | Source | Predicted CHDD | Delta | Uplift | Schedule |
|---:|---|---|---:|---:|---:|---|
| 1 | `overnight-A-local-refinement-seed42-seed-n0001` | `DETERMINISTIC` | 5233.225587624793 | 47.98249897268306 | 0.9253664322448572% | `outputs/overnight_npv_campaign/overnight-A-local-refinement-seed42/wells_schedule.inc` |
| 2 | `overnight-A-local-refinement-seed43-seed-n0001` | `DETERMINISTIC` | 5233.225587624793 | 47.98249897268306 | 0.9253664322448572% | `outputs/overnight_npv_campaign/overnight-A-local-refinement-seed43/wells_schedule.inc` |
| 3 | `overnight-B-single-well-wide-seed-n0001` | `DETERMINISTIC` | 5233.225587624793 | 47.98249897268306 | 0.9253664322448572% | `outputs/overnight_npv_campaign/overnight-B-single-well-wide/wells_schedule.inc` |
| 4 | `overnight-D-pairs-balanced-seed48-seed-n0004` | `DETERMINISTIC` | 5233.225587624793 | 47.98249897268306 | 0.9253664322448572% | `outputs/overnight_npv_campaign/overnight-D-pairs-balanced-seed48/wells_schedule.inc` |
| 5 | `overnight-E-offline-mas-balanced-seed-n0004` | `OFFLINE_MAS` | 5233.225587624793 | 47.98249897268306 | 0.9253664322448572% | `outputs/overnight_npv_campaign/overnight-E-offline-mas-balanced/wells_schedule.inc` |
| 6 | `overnight-E-live-mas-balanced-seed-n0004` | `LIVE_MAS` | 5233.225587624793 | 47.98249897268306 | 0.9253664322448572% | `outputs/overnight_npv_campaign/overnight-E-live-mas-balanced/wells_schedule.inc` |
| 7 | `overnight-C-time-window-early-seed-n0001` | `DETERMINISTIC` | 5205.10312742908 | 19.860038776970214 | 0.3830107564375112% | `outputs/overnight_npv_campaign/overnight-C-time-window-early/wells_schedule.inc` |
| 8 | `overnight-C-time-window-mid-seed-n0001` | `DETERMINISTIC` | 5189.401136644146 | 4.1580479920367 | 0.0801900300708481% | `outputs/overnight_npv_campaign/overnight-C-time-window-mid/wells_schedule.inc` |
| 9 | `overnight-C-time-window-late-seed-n0001` | `DETERMINISTIC` | 5187.856067992136 | 2.6129793400259587 | 0.0503926102470385% | `outputs/overnight_npv_campaign/overnight-C-time-window-late/wells_schedule.inc` |

## Existing physical leaderboard

| Rank | Candidate | Source | Official CHDD | Delta vs incumbent | Status |
|---:|---|---|---:|---:|---|
| 1 | `R1-W6-RATE195` | `CURRENT_AUTHORITATIVE_INCUMBENT` | 11919.928708790138 | 0.0 | `CURRENT_PHYSICAL_INCUMBENT` |
| 2 | `H14-001-consensus-injector-6-rate-200` | `EXISTING_PHASE14_PHYSICAL` | 11918.286708230084 | -1.6420005600539298 | `PHYSICAL_REPLAY_RECORDED` |
| 3 | `H14-003-rate-refinement-injector-65-rate-135` | `EXISTING_PHASE14_PHYSICAL` | 11903.354345565003 | -16.57436322513422 | `PHYSICAL_REPLAY_RECORDED` |
| 4 | `H14-004-producer-stop-well-1` | `EXISTING_PHASE14_PHYSICAL` | 11783.424108649822 | -136.50460014031523 | `PHYSICAL_REPLAY_RECORDED` |
| 5 | `H14-002-diverse-injector-13-stop` | `EXISTING_PHASE14_PHYSICAL` | 11777.580236044127 | -142.34847274601088 | `PHYSICAL_REPLAY_RECORDED` |
| 6 | `BASELINE_REAL_INITIAL_STATE_V1` | `EXISTING_CAMPAIGN_REPLAY` | 11773.948156824054 | -145.98055196608402 | `PHYSICAL_REPLAY_RECORDED` |
| 7 | `n0015` | `EXISTING_CAMPAIGN_REPLAY` | 1646.526837 | -10273.401871790138 | `PHYSICAL_REPLAY_RECORDED` |
| 8 | `n0007` | `EXISTING_CAMPAIGN_REPLAY` | 1639.265076 | -10280.663632790138 | `PHYSICAL_REPLAY_RECORDED` |
| 9 | `n0017` | `EXISTING_CAMPAIGN_REPLAY` | 1638.935416 | -10280.993292790137 | `PHYSICAL_REPLAY_RECORDED` |
| 10 | `wells_schedule` | `EXISTING_CAMPAIGN_REPLAY` | None | None | `PHYSICAL_REPLAY_FAILED` |

## Physical queue and morning action

The top screening schedules are exact parse-back schedules under `outputs/overnight_npv_campaign/` and are listed in `predicted_shortlist.csv`. They are **not** physical winners.

1. Install or configure the pinned Strict OPM runner and verify capability.
2. Re-check candidate syntax, known constraints, horizon, and schedule identity before each replay.
3. Replay only the strongest diversified candidates; append results after every run.
4. Require Replay #1 and Replay #2 identity before any human promotion review.

## Final variables

```text
PHYSICAL_RUNNER_AVAILABLE=false
CAMPAIGN_WALL_TIME=1336.2120035999978 seconds
PHYSICAL_RUN_COUNT=0
PHYSICAL_FAILED_COUNT=0
CURRENT_INCUMBENT=R1-W6-RATE195
CURRENT_CHDD=11919.928708790138
CURRENT_UPLIFT=1.2398606654427577
BEST_PHYSICAL_CANDIDATE=R1-W6-RATE195
BEST_PHYSICAL_CHDD=11919.928708790138
BEST_PHYSICAL_UPLIFT=1.2398606654427577
BEST_VERIFIED_CHALLENGER=NONE
BEST_VERIFIED_CHDD=NONE
BEST_VERIFIED_UPLIFT=NONE
ADDITIONAL_CHDD_VS_CURRENT=0.0
ADDITIONAL_UPLIFT_VS_CURRENT=0.0
BEST_DETERMINISTIC_CHDD=5233.225587624793 (PREDICTED_ONLY)
BEST_SURROGATE_SOURCED_CHDD=5233.225587624793 (PREDICTED_ONLY)
BEST_OFFLINE_MAS_SOURCED_CHDD=5233.225587624793 (PREDICTED_ONLY)
BEST_LIVE_MAS_SOURCED_CHDD=5233.225587624793 (PREDICTED_ONLY)
MAS_GENERATED_UNIQUE_PHYSICAL_IMPROVEMENT=UNVERIFIED
REPLAY_1=NOT_RUN
REPLAY_2=NOT_RUN
SCHEDULE_SHA_STABLE=NOT_APPLICABLE
AIOS_WINDOW_PASS=SCREENING_ONLY
CONSTRAINTS_PASS=SCREENING_ONLY
OFFICIAL_CHDD_PASS=NOT_RUN
PROMOTION_RECOMMENDED=false
TOP_10_UNTESTED_CHALLENGERS=overnight-A-local-refinement-seed42-seed-n0001,overnight-A-local-refinement-seed43-seed-n0001,overnight-B-single-well-wide-seed-n0001,overnight-D-pairs-balanced-seed48-seed-n0004,overnight-E-offline-mas-balanced-seed-n0004,overnight-E-live-mas-balanced-seed-n0004,overnight-C-time-window-early-seed-n0001,overnight-C-time-window-mid-seed-n0001,overnight-C-time-window-late-seed-n0001
TOP_10_TESTED_CHALLENGERS=NONE_PHYSICAL_RUNNER_UNAVAILABLE
PRODUCTION_SOURCE_CHANGED=false
SURROGATE_ARTIFACT_CHANGED=false
OFFICIAL_CHDD_CHANGED=false
CURRENT_INCUMBENT_CHANGED=false
LOCAL_COMMIT_CREATED=False
LOCAL_COMMIT_SHA=None
```
