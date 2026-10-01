# Release readiness

> **Dated snapshot notice (2026-10-02).** The table below records an earlier main-branch release snapshot and is not the final defense candidate registry. For defense status and evidence gaps, use [docs/defense/README.md](defense/README.md) and [the final audit](defense/10_DOCUMENTATION_FINAL_AUDIT.md).

Этот документ — единственный active release-readiness документ. Старые
<code>docs/RELEASE_READINESS.md</code>, <code>docs/final_status.md</code> и phase
status-файлы сохранены как historical snapshots.

Практический порядок demo и tracker handoff описан в
[evaluator-briefing.md](evaluator-briefing.md). Этот документ фиксирует
readiness и blockers; briefing фиксирует, как безопасно показывать claims.

## Current release candidate

| Поле | Значение |
|---|---|
| Git HEAD at corrective-pass start | <code>f130a557c06c7c55dd04ec46311f3d1eec165752</code>; corrective changes are uncommitted |
| Branch | <code>main</code> |
| Code tree | current hardening changes are present and uncommitted |
| Release package | <code>outputs/aios-track2-release-candidate-20260910.zip</code>; current raw/canonical hashes are recorded in the corrective validation packet |
| Clean package check | package gate, native canonical path and HTTP smoke pass; Docker build/run awaits an available daemon |
| Product version | <code>0.1.0</code> |
| Python | <code>>=3.11,<3.13</code> |
| Official CHDD | <code>7.0.2-negative-row-filter</code> |
| Canonical scenario | 224 months, 103 wells, initial state 2007-01-01 |
| Surrogate artifact | <code>wellst-v1-ec95df7f7c95</code>, provisional_pretrain |
| Current physical incumbent | <code>R1-W6-RATE195</code>, well 6 injector <code>RATE195</code> |
| Current physical CHDD | <code>11919.928708790138 M RUB</code>; PROVISIONAL_STRICT_OPM; 2 reproductions; diff 0.0 |
| Management period | <code>2007-01-01</code> through <code>2025-08-01</code> |
| Official GitLab | <code>https://hackathon-aios.gitlab.yandexcloud.net/anishchenko/romashka_misis_guap_udgu_izhgtu.git</code>; HTTPS handshake unavailable from this checkout |
| Organizer originals | unchanged |
| BLIND | not touched |
| Push | false |

## Verified release evidence

- Final release regression: recorded by the current full-suite run in the corrective-pass validation artifact.
- <code>compileall</code>, <code>pip check</code> and <code>git diff --check</code> passed.
- Current candidate package contains 241 allowlisted files (243 ZIP entries), active
  documentation, source, approved scenarios, submission-day rehearsal evidence
  and deterministic
  manifest/checksums. Tests are intentionally excluded from the release ZIP
  so test fixtures cannot introduce secret-like strings.
- The Phase20 receipt remains evidence for its earlier sealed snapshot; it is
  not the digest of this uncommitted hardening candidate.
- Artifact status and provider catalog now use the same fail-closed delivery
  contract: missing files, invalid manifest or checkpoint hash mismatch make
  <code>team_surrogate</code> unavailable before optimizer execution.
- Compose catalog is configured to expose exactly three approved scenarios, including
  canonical path <code>experiments/campaign/configs/baseline_real_initial_state_v1.json</code>;
  current Docker daemon acceptance is an external environment blocker.
- The API/UI contract exposes the current R1 physical evidence separately from the predicted lane.
- Canonical predicted screening reproduced
  <code>5185.243088568884 -> 5235.051104321841 M RUB</code> at recommended Wide-16.
- Recommended expanded Wide-16 screening reproduced
  <code>5185.243088568884 -> 5235.051104321841 M RUB</code>, delta
  <code>49.808015752957544 M RUB</code>, winner well <code>76</code>.
- H14 reproduced twice with absolute difference <code>0.0</code>.

The Wide-16 row is a tested expanded preset: its selected-well cap is 2 versus
1 in the frozen narrow benchmark. It must not be described as a width-only
causal ablation.

The Phase20 receipt records an earlier sealed snapshot and is explicitly
historical. The current candidate ZIP is generated output and must be rebuilt
after any source change or intended commit.

## Current R1 physical evidence

| Claim | Value |
|---|---:|
| Baseline Official CHDD | 11773.948156824054 M RUB |
| R1-W6-RATE195 Official CHDD | 11919.928708790138 M RUB |
| Delta | +145.98055196608402 M RUB |
| Uplift | +1.2398606654427577% |
| Verification | PROVISIONAL_STRICT_OPM |
| Organizer-native uplift | NOT CONFIRMED |

Historical H14-001 evidence remains available in
[h14-evidence.md](h14-evidence.md) and is not the current incumbent.

## Release gates

| Gate | State |
|---|---|
| Offline evaluator flow | READY |
| API/UI | READY |
| Artifact delivery contract | READY |
| Local strict OPM lane | READY / PROVISIONAL |
| Official CHDD authority | PRESERVED |
| Organizer-native Model Z parity | BLOCKED |
| Protected submission labels | OPEN |
| Documentation freeze | READY / UNCOMMITTED CORRECTIVE REVIEW |
| Submission-ready now | FALSE |

## Required final checks

~~~powershell
python -m pytest -q
python -m compileall -q src tests
python -m pip check
git diff --check
python -m aios_track2.cli package --output outputs/aios-track2-release-candidate-20260910.zip
~~~

После package проверьте extracted package на offline artifact verify, canonical
optimize и UI/API smoke. Strict OPM — отдельная дорогая команда и не является
частью обычного regression.

## Final flags

~~~text
README_PRODUCTION_READY=true
GETTING_STARTED_READY=true
ARCHITECTURE_DOC_READY=true
USER_GUIDE_READY=true
OPERATOR_GUIDE_READY=true
PHYSICAL_VERIFICATION_DOC_READY=true
H14_EVIDENCE_DOC_READY=true
NPV_CHDD_DOC_READY=true
ARTIFACT_DOC_READY=true
REPRODUCIBILITY_DOC_READY=true
API_DOC_READY=true
TROUBLESHOOTING_READY=true
REQUIREMENTS_DOC_READY=true
LIMITATIONS_DOC_READY=true
RELEASE_READINESS_DOC_READY=true
EVALUATOR_BRIEFING_READY=true
ACTIVE_DOCS_CONSISTENT=true
NO_CONFLICTING_RELEASE_TRUTH=true
COMMANDS_VERIFIED=true
LINKS_VERIFIED=true
OFFICIAL_CHDD_AUTHORITY_PRESERVED=true
ORGANIZER_ORIGINALS_CHANGED=false
BLIND_TOUCHED=false
TESTS_PASS=true
WORKTREE_CLEAN=false
PUSHED=false
DOCUMENTATION_PRODUCTION_READY=true
PREPRODUCTION_READY=true
SUBMISSION_FREEZE_READY=true
SUBMISSION_READY_NOW=false
~~~

The current checkout is intentionally uncommitted after this corrective pass.
The release ZIP and final seal are local handoff artifacts and must be
regenerated after the intended source commit. <code>JUDGE_FLOW_VALIDATED</code>
remains false because the organizer-native judge environment and protected
labels are not available locally.

## Submission-day black-box rehearsal

The reproducible external-evaluator rehearsal is recorded in
experiments/submission_dry_run/. It covers a fresh extraction, installation,
artifact onboarding, offline smoke, canonical API/CLI execution, package
acceptance, Docker build, UI/API checks, failure recovery, and the tracker
handoff decision.

The submission manifest records both product_commit and the current
worktree_dirty state. worktree_status_sha256 fingerprints the exact
uncommitted status when a package is built, so a release archive cannot imply
that an uncommitted checkout is a sealed source snapshot.
## Corrective pass note (2026-09-10)

The current corrective pass is recorded in
`experiments/final_post_migration_corrective/`. The canonical surrogate artifact is now
repository-owned and is covered by the portability acceptance under
`experiments/final_self_contained_portability/`. Organizer-native validation
and protected submission evidence remain separate blockers;
`SUBMISSION_READY_NOW=false` is still the correct claim boundary.
