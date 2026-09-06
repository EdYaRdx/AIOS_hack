# Phase 18: authoritative release state

Дата снимка: `2026-09-06`.

## Решение

Текущий release candidate определяется единственным активным manifest:
[`experiments/final_claim_manifest.json`](../final_claim_manifest.json).
Снимки `experiments/phase16/final_claim_manifest.json` и
`experiments/phase17/final_claim_manifest.json` сохранены как
`HISTORICAL_SUPERSEDED`; исторические численные результаты не удалялись.

Стартовый HEAD Phase 18: `2fe58f0333b410ccaf6462c2bd5c5a9225586446`.
Фактический финальный HEAD определяется командой `git rev-parse HEAD` в
чистом checkout; в Phase 18 push не выполнялся.

## Граф истории

```text
55fd643 -> ... -> 4ce88f2 -> d930f8a -> ee2051c -> f678aca -> 2fe58f0
                                                                  |
                                                                  +-> Phase 18 release candidate
```

Все актуальные Phase 14-17 изменения являются предками стартового HEAD;
дивергирующих веток и потерянной более новой валидной работы не обнаружено.

## Claims

H14-001 сохранён как `PROVISIONAL_STRICT_OPM`: baseline Official CHDD
`11773.948156824054`, candidate Official CHDD `11918.286708230084`, delta
`144.3385514060301` M RUB, uplift `1.2259146166052466%`. Две независимые
productized replay записи совпали с абсолютной разницей `0.0`.

Экономический authority -- `OfficialChddAdapter/Official CHDD`. Траектория,
trajectory totals и descriptive economic decomposition приведены в
[`experiments/phase17/product_reproduction.json`](../phase17/product_reproduction.json).
Это не organizer-native Model Z proof и не submission NPV.

## Artifact delivery

Для canonical `team_surrogate` требуется внешний checkpoint
`wellst-v1-ec95df7f7c95` с SHA-256
`ec95df7f7c9564f1b72623d45f2f15f58a8200428140355e7e1d168dcc05d444` в пути,
указанном в `experiments/phase17/artifact_manifest.json`.

Изолированная проверка дала:

| Состояние | Результат |
|---|---|
| Без weights | `missing` |
| Изменённый checkpoint | `hash_mismatch` |
| Корректный checkpoint | `ready` |

В release package weights не включаются; `known_stub` и `synthetic_mock`
остаются offline fallback providers.

## Reproduction

Ручные шаги для evaluator:

1. Checkout authoritative HEAD и установите зависимости `pip install -e ".[dev,surrogate]"` либо используйте Docker.
2. Разместите внешний checkpoint по пути из artifact manifest.
3. Выполните `aios-track2 artifacts verify`.
4. Запустите `aios-track2 serve --host 127.0.0.1 --port 8765` и проверьте API/UI.
5. Выполните canonical run с `--optimization-budget 2 --search-width 2`.
6. Проверьте созданный `wells_schedule.inc` и supported-subset parse-back.

Отдельный clean clone подтвердил artifact verification, canonical run и
schedule generation без использования рабочего `outputs/` или локального
artifact path. Extracted release package дополнительно прошёл те же проверки;
Docker image запустил API/UI smoke с HTTP `200`.

Существующий H14 golden replay повторно не запускался: изменения после двух
успешных replay затронули hash normalization, manifests и packaging, но не
schedule serialization, OPM invocation, trajectory parsing, Official CHDD или
physical orchestration. Нового физического вычисления с ожидаемой новой
информацией не требовалось.

## Package

Файл release package: `outputs/phase18/submission_candidate_final.zip`.
В package manifest фиксируются source HEAD и per-file hashes; release receipt
использует canonical SHA-256 scope, где receipt fields нормализуются в `null`,
поэтому hash проверяем и не создаём циклическую зависимость.

Package receipt facts: the release archive contains 191 source files and 193
ZIP entries. The implementation source head used for the receipt is
`af669d440b1cec0638623ded26a70d2c57e54b6f`. The extracted package and a clean
clone both passed artifact verification, canonical optimization, schedule
generation and supported-subset parse-back.

## Blockers and freeze

Внутренних engineering/documentation blockers не осталось. Открыты только:

- внешний checkpoint weights и его redistribution permission;
- organizer-native unchanged Model Z parity/high-fidelity validation;
- protected submission labels и submission NPV.

Поэтому `SUBMISSION_FREEZE_READY=true`: внутренний release state целостен,
воспроизводим и документирован. `SUBMISSION_READY_NOW=false` сохраняется,
потому что organizer-native validation и protected submission evidence
недоступны.

## Final flags

```text
AUTHORITATIVE_RELEASE_HEAD_RESOLVED=true
SUPERSEDED_RELEASES_MARKED=true
ARTIFACT_DELIVERY_CONTRACT_READY=true
ARTIFACT_IDENTITY_FAIL_CLOSED=true
CLEAN_CLONE_REPRODUCED=true
RELEASE_PACKAGE_REPRODUCED=true
H14_GOLDEN_EVIDENCE_INTACT=true
H14_PRODUCT_REPRODUCTION_VALID=true
OFFICIAL_CHDD_AUTHORITY_PRESERVED=true
LOCAL_STRICT_OPM_UPLIFT_CONFIRMED=true
ORGANIZER_NATIVE_UPLIFT_CONFIRMED=false
INTERNAL_ENGINEERING_BLOCKERS=0
EXTERNAL_ORGANIZER_BLOCKERS=2
TESTS_PASS=true
DOCKER_PASS=true
WORKTREE_CLEAN=true
PUSHED=false
PREPRODUCTION_READY=true
SUBMISSION_FREEZE_READY=true
SUBMISSION_READY_NOW=false
```
