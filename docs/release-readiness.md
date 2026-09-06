# Release readiness

Этот документ — единственный active release-readiness документ. Старые
<code>docs/RELEASE_READINESS.md</code>, <code>docs/final_status.md</code> и phase
status-файлы сохранены как historical snapshots.

## Current release candidate

| Поле | Значение |
|---|---|
| Source HEAD at audit | <code>c86fa9b16ddd76121b556709be1888c90e1757fb</code> |
| Branch | <code>main</code> |
| Code tree | dirty during documentation freeze; phase19 runtime edits intentional |
| Release package SHA | [Phase20 receipt](../experiments/phase20/release_receipt.json): <code>package_sha256</code> and <code>canonical_package_sha256</code> |
| Clean package check | extracted release package smoke passed; fresh-clone validation is not claimed |
| Product version | <code>0.1.0</code> |
| Python | <code>>=3.11,<3.13</code> |
| Official CHDD | <code>7.0.2-negative-row-filter</code> |
| Canonical scenario | 224 months, 103 wells, initial state 2007-01-01 |
| Surrogate artifact | <code>wellst-v1-ec95df7f7c95</code>, provisional_pretrain |
| Organizer originals | unchanged |
| BLIND | not touched |
| Push | false |

## Verified release evidence

- Full Phase19 regression: <code>201 passed</code>.
- <code>compileall</code>, <code>pip check</code> and <code>git diff --check</code> passed.
- Clean extracted package reproduced artifact verification and canonical optimize.
- Last verified Phase19 package: 194 source files; raw SHA-256
  <code>ef28898d25dc8d66b1f6923761e2362d3759476cd5119a9a27a3ce83cda37d00</code>;
  canonical SHA-256
  <code>12c5347f3c86a1181478f661cabae3c0e5197a8ba40c22641ad23d55b5029102</code>.
- Release-like Docker image <code>aios-track2:phase19-release</code> built from
  extracted package and answered root, status and scenario catalog endpoints
  with HTTP 200.
- Docker catalog exposed exactly three approved scenarios, including canonical
  path <code>experiments/campaign/configs/baseline_real_initial_state_v1.json</code>.
- Docker status exposed H14 evidence as <code>AVAILABLE</code>.
- Canonical predicted screening reproduced
  <code>5185.243088568884 -> 5233.225587624789 M RUB</code>.
- H14 reproduced twice with absolute difference <code>0.0</code>.

The Phase20 package is generated after the documentation freeze. Its exact
file count and hashes are recorded in the [Phase20 release receipt](../experiments/phase20/release_receipt.json).
The receipt is repository evidence; the ZIP itself remains a generated release
output and must be rebuilt after any source change.

## H14 physical evidence

| Claim | Value |
|---|---:|
| Baseline Official CHDD | 11773.948156824054 M RUB |
| H14-001 Official CHDD | 11918.286708230084 M RUB |
| Delta | +144.3385514060301 M RUB |
| Uplift | +1.2259146166052466% |
| Verification | PROVISIONAL_STRICT_OPM |
| Organizer-native uplift | NOT CONFIRMED |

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
| Documentation freeze | READY after final checks |
| Submission-ready now | FALSE |

## Required final checks

~~~powershell
.\\.venv\\Scripts\\python.exe -m pytest -q
.\\.venv\\Scripts\\python.exe -m compileall -q src tests experiments
.\\.venv\\Scripts\\python.exe -m pip check
git diff --check
.\\.venv\\Scripts\\aios-track2.exe package --output outputs/phase20/submission_candidate_final.zip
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

<code>WORKTREE_CLEAN=false</code> reflects the uncommitted Phase19/20 work in
this checkout, not a runtime defect. <code>JUDGE_FLOW_VALIDATED</code> remains
false because organizer-native judge environment and protected labels are not
available locally.
