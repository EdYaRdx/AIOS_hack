# Финальный текущий статус

Дата: 2026-09-05. Эта страница supersede-ит противоречивые Phase 7 snapshots
и фиксирует состояние после закрытия autonomous NPV campaign.

## Current productionization addendum

The active physical incumbent is `R1-W6-RATE195` at
`11919.928708790138` M RUB, delta `+145.98055196608402` M RUB, with an
independent replay absolute difference of `0.0`. MAS remains optional/advisory:
physical value support is not established, multiwell production is not ready,
and EC95/challenger artifacts are not promoted to the trajectory path.

```text
MAS_PHYSICAL_VALUE_SUPPORTED              = false
MULTIWELL_PRODUCTION_READY                = false
PHYSICALLY_CALIBRATED_ACQUISITION_READY   = false
PRODUCTION_SEARCH_READY                   = true
```

## Readiness

```text
IMPLEMENTATION_STATUS             = COMPLETE_WITH_EXTERNAL_BLOCKERS
EXPERIMENT_API_READY              = true
EXPERIMENT_UI_READY               = true
LIVE_LLM_PROVIDER_READY           = true (environment-sensitive)
POLZA_LIVE_SMOKE_PASSED           = false in current status snapshot
REAL_LLM_MAS_READY                = false in current status snapshot
TEAM_SURROGATE_SLOT_READY         = true
TEAM_SURROGATE_PROVIDER_READY     = true
REAL_SURROGATE_INFERENCE_READY    = true
REAL_SURROGATE_E2E_READY          = false
STRICT_OPM_EXECUTABLE              = true
STRICT_OPM_BASELINE_READY          = true
STRICT_OPM_INCUMBENT_READY         = true
HIGH_FIDELITY_MODEL_Z_VERIFIED     = false
ORGANIZER_PARITY_VERIFIED          = false
SUBMISSION_READY                   = false
WAIT_FOR_NEW_SURROGATE             = true
```

`aios-track2 status` остаётся источником текущих environment-sensitive flags.
Live Polza не считается проверенным только потому, что config существует.

## Product и surrogate

Product runtime, MAS boundary, SearchPlanCompiler, numerical optimizer,
constraints, trajectory validation, Official CHDD, API/UI и Docker integration
сохранены. Текущий artifact:

```text
wellst-v1-ec95df7f7c95
WellST-v1
model-z-opm-reconciled-plus-pilot-20260902-unique01-04
provisional_pretrain
```

Он технически совместим и остаётся provisional champion. Это не
organizer-verified high-fidelity Model Z и не submission NPV.

## Initial state и baseline

Campaign state: 103 wells, `2007-01-01`, ID
`initial-state-2007-01-01-wellst-v1-ec95df7f7c95`, hash
`3e6670d81cc99b36951f9e9244dd2f09d79badac9f3c77bed5b110c2157173ba`, provenance
`provisional_strict_opm`.

Strict OPM Flow `2026.04` с pinned image digest
`sha256:18c497f6a918c160cd290081d4163abf6e2c349797e18e3b5669c9095044adff`
подтвердил локальный baseline через Official CHDD:

```text
baseline_chdd_m = 11773.948156824054
best_strict_opm = 11773.948156824054
delta           = 0.0
uplift          = 0.0%
```

OPM result имеет fidelity `provisional_strict_opm`: organizer-native WOMR/WOMT
direct path не подтверждён, используется документированный provisional
PVT/completion-weighted conversion.

## Campaign closeout

На seed `42`, горизонте `2007-01-01` — `2025-08-01`, MAS OFF рассмотрены
HYP-002...HYP-010. Шесть challengers прошли strict-OPM replay, три остались
screening-only, подтверждённых улучшений `0`. HYP-007 — лучший surrogate screen,
а HYP-010 — durable registry pointer; это разные понятия, ни один не был
promoted. Plateau зафиксирован только для текущей модели и explored search
region. MAS ablation выполнен отдельно в Phase 10 pre-vNext; результаты не
подтвердили полезного влияния MAS на predicted objective.

Главный следующий шаг — targeted physical data и surrogate vNext. Новая
кампания на том же artifact без evidence-backed hypothesis не запускается.

## External blockers

- unchanged organizer Model Z high-fidelity replay не verified;
- organizer baseline parity и полный validation profile не подтверждены;
- artifact metrics не имеют однозначных split labels;
- `max_injection_rate` остаётся `UNKNOWN`;
- protected blind labels недоступны.

Главная teammate-facing страница: [SURROGATE_TEAM_START_HERE.md](SURROGATE_TEAM_START_HERE.md).
Campaign records и hard-negative handoff: в
[`experiments/surrogate_handoff/phase9_campaign_01/`](../experiments/surrogate_handoff/phase9_campaign_01/).

Короткая текущая decision matrix: [PROJECT_STATUS.md](PROJECT_STATUS.md),
[RELEASE_READINESS.md](RELEASE_READINESS.md). Приём следующего artifact
выполняется командой `surrogate-accept`; текущий ec95 champion автоматически не
заменяется.

## Phase 16 current status

This file contains dated pre-Phase 16 snapshots above. The Phase 16 review and
claim manifest are historical; the authoritative current release state is
maintained in [`experiments/final_claim_manifest.json`](../experiments/final_claim_manifest.json)
and [`experiments/phase18/final_status.md`](../experiments/phase18/final_status.md).
The latest canonical predicted run is reproducible; H14-001 is a provisional
local strict-OPM incumbent; `SUBMISSION_READY_NOW=false` remains unchanged.

## Phase 10 pre-vNext benchmark

Канонический benchmark для текущего surrogate зафиксирован отдельно:
[`phase10_pre_vnext_benchmark.md`](phase10_pre_vnext_benchmark.md). Он включает
шесть MAS OFF/ON пар на seeds `42`, `43`, `44` и horizon sensitivity для
`12/48/120/224` месяцев. Канонический вход: 103 wells, real initial state
`2007-01-01`, 224 months, artifact `wellst-v1-ec95df7f7c95`.

MAS path функционален, однако promotion не подтверждён: seed 42 дал другой и
хуже predicted результат, seeds 43/44 дали тот же effective schedule. Текущий
surrogate не изменён, optimizer не tuned, strict OPM campaign не запускалась.
## Phase 17 update

The H14-001 incumbent now has a product-owned, manifest-approved physical
verification boundary and a dedicated API/UI action. Strict OPM remains
verification-only, with `OfficialChddAdapter/Official CHDD` as the economic
authority. The incumbent result is still labelled `PROVISIONAL_STRICT_OPM`;
`ORGANIZER_NATIVE_UPLIFT_CONFIRMED=false` and `SUBMISSION_READY_NOW=false`.

The minimum repository-owned surrogate artifact is described by
`experiments/phase17/artifact_manifest.json` and can be checked with
`aios-track2 artifacts status` or `aios-track2 artifacts verify`.

The Phase 17 H14-001 golden replay was independently reproduced twice with
identical Official CHDD (`11918.286708230084` M RUB) and zero reproduction
difference. The verification lane is productized and remains
`PROVISIONAL_STRICT_OPM`; it is not organizer-native submission evidence.

The release candidate archive was built deterministically from commit
`f678acaf411d410a8379596ba4ecacbbfff08a99`; its SHA-256 receipt is
`cc88108fc70b5ebee9c8aa594b9345e7195c39daf269f5a84f425c535238b6af`.
The archive contains the artifact delivery contract and checkout line-ending
policy. The current repository checkout additionally owns the canonical
checkpoint bytes; the historical archive receipt is not retroactively changed.
