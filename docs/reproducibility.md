# Воспроизводимость и delivery

## Чистый offline запуск

Команды выполняются из корня проекта и не требуют Polza API key:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\aios-track2.exe status
.\.venv\Scripts\aios-track2.exe optimize --scenario configs\phase1.known_stub.json
.\.venv\Scripts\aios-track2.exe full-horizon --provider synthetic_mock --output-root outputs\runs
```

Полный acceptance smoke использует Model Z schedule как входной исторический
контрольный материал, но trajectory остаётся `synthetic_mock`. Он проверяет
103 wells, 224 monthly steps, 23 072 expected trajectory points, provider
contract, constraints, один Official CHDD authority, artifacts и supported
subset parse-back. Это не high-fidelity Model Z verification.

## Provisional artifact

Для `team_surrogate` установите `.[surrogate]` и положите текущий provisional
artifact в:

```text
artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/
```

Путь можно заменить через `AIOS_TEAM_SURROGATE_ARTIFACT`. Adapter проверяет
manifest, schema, hashes, runtime context и well inventory. Предыдущий artifact
`wellst-v1-48c39a794613` сохраняется в ignored rollback directory. Artifact не должен
попадать в Git или Docker image без явного решения о delivery.

## Run record

```powershell
.\.venv\Scripts\aios-track2.exe experiment --scenario configs\phase1.known_stub.json --experiment-id smoke --provider known_stub --seed 42 --budget 4 --output-root outputs\experiments
```

Результат: `outputs/experiments/smoke/record.json` и `records.csv`. Запись содержит
scenario/provider/seed/profile/budget/MAS mode, baseline/optimized NPV и delta,
candidate counts, rejects, CHDD count, runtime, throughput, fidelity,
validation state и hashes. Значения доступны для повторного сравнения; timestamp
не используется как business input.

## Submission package

```powershell
.\.venv\Scripts\aios-track2.exe package --output outputs\submission.zip
```

Пакет собирается deterministic allowlist-ом. В него входят source tree
`src/aios_track2`, configs, выбранные docs, официальные CHDD Python files и
неизменённый Model Z schedule. По умолчанию исключены `.env`, `.git`, `.venv`,
`outputs`, caches, checkpoints, weights и local artifact. Команда добавляет
`package_manifest.json` и `checksums.sha256`. Артефакт можно включить только
явным `--include-artifact <path>`.

Перед delivery проверьте:

```powershell
git check-ignore .env
python -m pytest -q
python -m compileall -q src tests experiments
python -m pip check
git diff --check
```

## Следующий surrogate artifact

1. Положить artifact в отдельную ignored directory.
2. Проверить manifest, schema, hashes и initial-state contract.
3. Запустить direct inference smoke и provider conformance tests.
4. Запустить full-horizon smoke.
5. Сначала сравнить trajectory/CHDD evidence и replay top-K.
6. Только после надёжного evidence запускать MAS OFF/ON matrix и optimizer tuning.

Нельзя подменять отсутствующие initial observations, organizer limits или
high-fidelity simulator предположениями.
