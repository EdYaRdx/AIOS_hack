# Сценарий KT2 demo

Расчёт рассчитан примерно на 5–7 минут и не требует ручного редактирования
rates во время запуска.

## 1. Репозиторий и статус

Показать README, затем выполнить:

```powershell
.\.venv\Scripts\aios-track2.exe status
```

Объяснить разницу между `READY`, `PARTIAL`, `BLOCKED`, provisional surrogate
и organizer high-fidelity Model Z.

## 2. Архитектура

Показать [границу AIOS](aios_architecture.md): input, domain, physical
response, numerical optimization, MAS planning, runtime и UI. Отдельно
подчеркнуть: MAS задаёт scope, optimizer создаёт concrete controls, CHDD
остаётся economic authority.

## 3. Surrogate и artifact

Показать [статус surrogate](KT2_SURROGATE_STATUS.md): WellST-v1,
`wellst-v1-ec95df7f7c95`, dataset version, fidelity, targets и ограничения
metrics. Объяснить, что weights находятся в ignored local path.

## 4. Запуск

```powershell
.\.venv\Scripts\aios-track2.exe optimize --scenario configs\kt2_surrogate_demo.json
```

Показать в `outputs/runs/kt2-surrogate-demo-run/`:

- `run_report.json`;
- baseline/optimized/delta NPV;
- top candidates и optimizer diagnostics;
- provider provenance и validation badges;
- `wells_schedule.inc` и parse-back result.

Ориентир нового provisional run: baseline `8.642815`, optimized `9.246284`,
delta `+0.603469` на 4-month window. Это integration evidence, не verified
Model Z NPV.

## 5. API/UI

```powershell
.\.venv\Scripts\aios-track2.exe serve --host 127.0.0.1 --port 8765
```

Открыть `http://127.0.0.1:8765/`, выбрать scenario и `team_surrogate`,
запустить MAS OFF. Показать history, traces, top candidates, diagnostics,
provider metadata и download schedule. UI не показывает API key или checkpoint.

## 6. Финальная оговорка

Demo подтверждает интеграцию заменяемого trajectory provider с текущим runtime,
включая MAS ON smoke. Он не подтверждает Eclipse semantics, high-fidelity Model Z,
organizer parity или submission readiness. Большая experiment matrix и tuning
остаются отдельным следующим шагом после получения real initial state и HF evidence.
