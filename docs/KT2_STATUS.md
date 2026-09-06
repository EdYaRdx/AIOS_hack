# KT2 — текущий статус

Дата актуализации: 2026-09-05. Это сводка repository после закрытия
autonomous NPV campaign. Исторические acceptance snapshot сохранены отдельно и
не должны читаться как текущие readiness flags.

## Матрица

| Область | Статус | Подтверждение |
|---|---|---|
| Product core, optimizer, constraints | READY | regression suite и offline E2E |
| Official CHDD | VERIFIED IMPLEMENTATION | `OfficialChddAdapter`, версия `7.0.2-negative-row-filter` |
| MAS boundary и SearchPlanCompiler | READY | typed intents, bounded planning, deterministic compiler |
| API/UI | READY FOR OFFLINE | status, catalog, run, history, trace, diagnostics, download |
| Team surrogate provider | READY FOR INTEGRATION | WellST-v1 artifact contract и direct inference |
| Strict OPM lane | EXECUTABLE / PROVISIONAL | Flow `2026.04`, local replay и Official CHDD |
| Autonomous NPV campaign | CLOSED / PLATEAU | 6 replays, 0 strict-OPM improvements |
| Organizer parity | BLOCKED | reference parity не подтверждена |
| High-fidelity Model Z | BLOCKED | unchanged OPM Flow/PINCHREG path не verified |
| Submission | NOT READY | внешние validation и fidelity blockers |

## Current runtime flags

Короткий source of truth для pre-vNEXT release находится в
[PROJECT_STATUS](PROJECT_STATUS.md) и [RELEASE_READINESS](RELEASE_READINESS.md).

Команда `aios-track2 status` является источником environment-sensitive
readiness. В текущем snapshot:

```text
experiment_api_ready           = true
experiment_ui_ready            = true
live_llm_provider_ready        = true
polza_live_smoke_passed        = false
real_llm_mas_ready             = false
team_surrogate_slot_ready      = true
team_surrogate_provider_ready  = true
real_surrogate_inference_ready = true
real_surrogate_e2e_ready       = false
high_fidelity_model_z_verified = false
organizer_baseline_parity      = false
```

## Текущий surrogate

```text
artifact_id     = wellst-v1-ec95df7f7c95
architecture    = WellST-v1
dataset_version = model-z-opm-reconciled-plus-pilot-20260902-unique01-04
fidelity        = provisional_pretrain
checkpoint      = ec95df7f7c9564f1b72623d45f2f15f58a8200428140355e7e1d168dcc05d444
```

Artifact технически совместим с runtime, но не является verified high-fidelity
Model Z. Полные hashes, dimensions, metrics и ограничения: в
[KT2_SURROGATE_STATUS](KT2_SURROGATE_STATUS.md).

## Initial state и strict baseline

Кампания использует state
`initial-state-2007-01-01-wellst-v1-ec95df7f7c95`, 103 wells, дата
`2007-01-01`, hash
`3e6670d81cc99b36951f9e9244dd2f09d79badac9f3c77bed5b110c2157173ba`, provenance
`provisional_strict_opm`. Это не organizer-native HF observation.

Local strict-OPM baseline, посчитанный через Official CHDD:

```text
baseline_chdd_m = 11773.948156824054
strict_opm_incumbent = unchanged
```

Старые integration values `8.x`, `9.x`, `26.x` и surrogate screen `5xxx`
относятся к другим development contexts и не заменяют этот baseline.

## Campaign closeout

Единый setup: seed `42`, horizon `2007-01-01` — `2025-08-01` (224 месяца),
MAS OFF, current provisional surrogate. Рассмотрены HYP-002...HYP-010:

- 6 challenger candidates replayed strict OPM;
- 3 screening-only cases;
- 0 confirmed strict-OPM improvements;
- best surrogate screen: HYP-007, predicted `5280.50295254361`, strict OPM
  `11629.505352536962`, strict delta `-144.44280428709135`;
- durable registry pointer: HYP-010, latest screening KEEP, не promotion;
- `NUMERICAL_SEARCH_PLATEAU=true` в исследованном search region.

Кампания не доказывает глобальный optimum. Следующий приоритет — targeted
strict-OPM data и surrogate vNext, а не продолжение tuning на той же модели.
Полные records и классификация ошибок: в
[`autonomous_npv_campaign.md`](autonomous_npv_campaign.md) и
[`experiments/surrogate_handoff/phase9_campaign_01/`](../experiments/surrogate_handoff/phase9_campaign_01/).

## Phase 16 superseding note (2026-09-06)

The campaign and physical rows above are historical snapshots from their named
phases. The current consolidated review is [`phase16_final_review.md`](phase16_final_review.md).
It records four positive Phase 14 replays with H14-001 as the provisional
strict-OPM incumbent, while organizer-native high-fidelity and submission
gates remain closed.

## Rules for claims

- `known_stub` и `synthetic_mock` — development providers;
- `team_surrogate` — predicted/provisional provider;
- strict OPM — provisional physical replay, не organizer-authoritative HF;
- Official CHDD остаётся economic authority;
- unknown organizer limits не превращаются в guessed hard constraints;
- `SUBMISSION_READY=false` до high-fidelity, parity и полного validation profile.

Каноническая teammate-facing точка входа: [SURROGATE_TEAM_START_HERE](SURROGATE_TEAM_START_HERE.md).
