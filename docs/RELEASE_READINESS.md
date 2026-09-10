# Release readiness

> **Historical snapshot.** This file contains phase-gate history. The active
> release truth is `docs/release-readiness.md` and
> `experiments/final_claim_manifest.json`. The current physical incumbent is
> `R1-W6-RATE195`; older H14 values below are historical evidence only.

## Phase 13 gate (2026-09-06)

```text
ENGINEERING_READY=true
MODEL_RUNTIME_READY=true
SEARCH_READY=false
PHYSICAL_EVIDENCE_READY=false
SUBMISSION_READY=false
PUSHED=false
```

The independent Phase 13 contract is the machine-readable source at
[`experiments/phase13/production_readiness.json`](../experiments/phase13/production_readiness.json).
The runtime and provisional artifact path are operationally ready; search
quality, strict-OPM evidence, and organizer-native submission verification are
still open. The bounded `max_selected_wells` experiment is diagnostic only and
does not change the optimizer default.

Дата актуализации: 2026-09-05. Это release decision для текущего repository,
а не обещание organizer validation.

## READY

```text
ENGINEERING_CORE_READY=true
CANONICAL_224M_READY=true
WIDE16_READY=true
UI_READY=true
CLI_READY=true
DOCKER_READY=true
DOCS_CURRENT=true
PACKAGE_READY=true
SECRET_AUDIT_CLEAN=true
MAS_FUNCTIONAL=true
BLIND_TOUCHED=false
ORGANIZER_ORIGINALS_CHANGED=false
```

`READY` здесь означает локально проверенный project-owned path. Это не
означает high-fidelity Model Z или submission NPV.

## PENDING vNEXT

```text
VNEXT_ACCEPTANCE_AUTOMATED=true
VNEXT_RUNBOOK_READY=true
VNEXT_PROMOTION_GATE_READY=true
CURRENT_SURROGATE_PROVISIONAL=true
WAIT_FOR_NEW_SURROGATE=true
MAS_CONFIRMED_BENEFICIAL=false
```

`surrogate-accept` принимает artifact в изолированный output directory,
сохраняет machine-readable gate и не заменяет champion автоматически.

## KNOWN LIMITATIONS

```text
CURRENT_STRICT_OPM_UPLIFT_POSITIVE=false
HIGH_FIDELITY_MODEL_Z_VERIFIED=false
SUBMISSION_READY_NOW=false
```

Predicted canonical wide-16 evidence: `5185.243089 -> 5235.051104`, delta
`49.808016` (около `0.961%`). Physical strict-OPM reference:
`11773.948156824054`, confirmed uplift `0.0%`. Это разные verification levels,
их нельзя объединять в один uplift claim.

## EXTERNAL BLOCKERS

- organizer-native high-fidelity Model Z path не подтверждён;
- organizer baseline parity и protected blind labels недоступны;
- текущий artifact metrics не дают полноценного independent generalization
  evidence;
- новый artifact vNext ещё не принят и не прошёл bounded physical confirmation.

## SUBMISSION BLOCKERS

```text
SUBMISSION_READY_NOW=false
```

Следующий порядок: получить новый artifact, запустить acceptance command,
прочитать gate и summary, при software PASS выполнить bounded strict OPM, затем
пересобрать UI/package и обновить decision. Не запускать новую autonomous
campaign только по predicted CHDD.

## Pre-model integration audit

```text
OFFICIAL_CHDD_AUTHORITY_PRESERVED=true
CHDD_BASIS_EXPLICIT=true
ECONOMIC_DECOMPOSITION_READY=true
EVENT_SEMANTICS_TESTED=true
REPLAY_SEMANTICS_AUDITED=true
PREDICTED_PHYSICAL_SEPARATION_CLEAR=true
UI_ECONOMICS_CLEAR=true
MODEL_Z_REBASE_EXPLAINED=false
WELL49_SEMANTIC_AUDIT_PASSED=false
SUBMISSION_CHDD_REPRODUCIBLE=false
READY_FOR_NEW_MODEL_INTEGRATION=false
```

The false flags are intentional release gates, not runtime failures. The
canonical predicted benchmark and the local strict-OPM reference remain
different evidence surfaces. Cross-simulator parity and the well49 replay
evidence must be closed before a physical submission claim.

The 2026-09-05 audit closes the Model Y arithmetic evidence gap using the
hash-recorded primary OPM and tNavigator workbooks. This sets
`MODEL_Y_PARITY_AUDITED=true`, while causal simulator attribution remains
provisional. Model Z rebase remains unexplained and the well49 artifact chain
is classified `EVIDENCE_INCOMPLETE`; therefore the release gates remain
conservative.
## Phase 13.1 corrective note (2026-09-06)

The typed strict-OPM dry capability record is available at
[`experiments/phase13/corrective_13_1/opm_capability.json`](../experiments/phase13/corrective_13_1/opm_capability.json).
It reports Docker prerequisites as executable in the current environment, while
the physical and submission gates remain closed until a bounded replay is
actually run and reviewed. No search default was promoted.

## Phase 16 superseding review

The Phase 13 gate above is preserved as historical evidence. The current
consolidated decision is [`phase16_final_review.md`](phase16_final_review.md):
engineering, provisional model runtime, search runtime, API and UI are ready;
organizer-native physical fidelity, parity and submission NPV remain blocked.

## Phase 17 physical verification boundary

The historical H14-001 record remains addressable through the explicit
`verify-golden-physical` product lane and the corresponding API/UI action. The
lane uses the existing digest-pinned Strict OPM runner, fresh output
directories, parser control audit and Official CHDD. It remains
`PROVISIONAL_STRICT_OPM`; it does not promote organizer-native fidelity or
submission NPV.

The current product incumbent is `R1-W6-RATE195`; the UI and current API status
surface resolve that identity from the approved physical registry.

The required external `team_surrogate` checkpoint is declared in
`experiments/phase17/artifact_manifest.json`. Use `aios-track2 artifacts verify`
before running the canonical surrogate path. `SUBMISSION_READY_NOW=false`
remains the conservative release decision until organizer-native evidence is
available.

## Phase 17 release evidence

Implementation commit `4ce88f273c6a3e7b886b7c877068a2a13394d532` plus the
portability/evidence hardening commit `f678acaf411d410a8379596ba4ecacbbfff08a99`
passed the full regression suite, clean-clone offline smoke, Docker build and
HTTP server smoke. The H14-001 strict-OPM verification was repeated
independently with identical CHDD and explicit provisional boundaries. The
deterministic release archive was built from `f678acaf`; its receipt is
`RELEASE_PACKAGE_SHA256=cc88108fc70b5ebee9c8aa594b9345e7195c39daf269f5a84f425c535238b6af`.
The package contains the artifact contract and `.gitattributes` checkout
policy, while the external checkpoint remains outside Git.

## Phase 18 authoritative release state

Phase 18 established [`experiments/final_claim_manifest.json`](../experiments/final_claim_manifest.json)
as the only current release manifest. The Phase 16 and Phase 17 manifests are
retained as historical snapshots and explicitly marked `HISTORICAL_SUPERSEDED`.
The complete audit, reproduction steps, blocker classification and final flags
are in [`experiments/phase18/final_status.md`](../experiments/phase18/final_status.md)
and [`experiments/phase18/final_status.json`](../experiments/phase18/final_status.json).

`SUBMISSION_FREEZE_READY=true` means the internal release state is reproducible
and documented. It does not mean organizer-native Model Z parity, protected
labels or submission NPV are available; therefore `SUBMISSION_READY_NOW=false`
remains the correct claim boundary.
