# Strict OPM replay

## Назначение

`aios-track2 replay-opm` запускает локальную проверку product schedule через
зафиксированный upstream-пайплайн:

`wells_schedule.inc` -> compatibility working copy -> OPM Flow -> trajectory export -> `OfficialChddAdapter` -> replay record.

Это отдельный campaign lane. Он не меняет optimizer, MAS, surrogate или
официальный CHDD. Экономика считается только `OfficialChddAdapter`; OPM Flow
предоставляет траекторию и помечается как `provisional_strict_opm`.

## Зафиксированный upstream

Источник: `https://github.com/alexeikrivilev-cyber/AIOSHack`

Commit: `1221e3cdfc40e02d3d8e601e22ce8a9ecb5e4eab`

| Файл | SHA-256 |
|---|---|
| `prepare_opm_compat_experiment.py` | `37C6B16539518A5C97FB4C6782BE77A82121449DA0935B0F7DBBC60103B620BE` |
| `prepare_opm_product_replay.py` | `2FBC82CAB98A1C217C29036F04FEAA376247DDC3554C647BF8D8EDDCBF4216AB` |
| `materialize_opm_candidate_schedule.py` | `B5114D5CBAE387113A163BE7DE0B109A39C1C19C418400B02F810A56E4D6733F` |
| `export_opm_summary.py` | `98643FD6B198684D25663B57BCC936F1298B35570B40A4F1783C8B01B355EF7B` |
| `score_opm_replay_chdd.py` | `0FDD64B0073723F9CF77856874826B2728B9B0733330577378E0D4939F0CB9CB` |

Скрипты хранятся verbatim в `src/aios_track2/runtime/upstream_opm/` вместе с
этой provenance-метаинформацией. Изменение upstream-кода требует нового
аудита и нового pin.

## Simulator boundary

- image: `openporousmedia/opmreleases@sha256:18c497f6a918c160cd290081d4163abf6e2c349797e18e3b5669c9095044adff`;
- Flow version: `2026.04`;
- organizer source: `external/organizer/model_z/original/`;
- source deck монтируется в контейнер как read-only;
- результаты и логи пишутся в отдельный isolated output directory;
- digest, исходные и преобразованные hashes, transform ID и replay schedule
  hash сохраняются в `OpmReplayRecord.input_identity`.

Compatibility transform изменяет только fresh working copy: удаляет
аудированный неактивный `PINCHREG` и подставляет observation-only summary
overlay для completion-level `COPR/COPT`. Это не является изменением
organizer originals и не доказывает organizer parity.

## Запуск

```powershell
.venv\Scripts\aios-track2.exe replay-opm `
  --schedule outputs\campaign\baseline_real_initial_state_v1\BASELINE_REAL_INITIAL_STATE_V1\wells_schedule.inc `
  --output outputs\runs\phase86_local_baseline\baseline.json `
  --candidate-id BASELINE_REAL_INITIAL_STATE_V1 `
  --months 224
```

Каждый запуск требует нового или пустого `--working-root`. Команда завершается
ошибкой и записывает typed failure record, если отсутствуют Docker/Flow,
исходные hashes, ожидаемый image digest, summary outputs, labels или CHDD
score. Обычный pytest этот дорогой simulator lane не запускает.

## Fidelity policy

Успешный replay означает, что данный schedule был прогнан через совместимый
OPM Flow output surface и пересчитан официальным проектным CHDD adapter.
Статус остаётся `provisional_strict_opm`. Это не `verified_high_fidelity`, не
организаторская baseline parity и не submission NPV.

Известное upstream-значение `n0015` (`1646.526837` против baseline
`1640.425997`) является imported evidence, пока exact candidate schedule и
локальное replay-доказательство не доступны в текущем checkout. Оно не может
автоматически включить parity или campaign incumbent.

После локального baseline и локальной known-case parity можно отдельно
включать campaign readiness flags. До этого импортированные результаты не
смешиваются с локальными.
