# Сценарий KT2 demo

Offline demo не требует Polza API key. Время зависит от provider и локального
artifact; strict OPM replay в этот короткий сценарий не входит.

## 1. Репозиторий и статус

Показать README, затем выполнить:

```powershell
.\.venv\Scripts\aios-track2.exe status
```

Объяснить разницу между `READY`, `PARTIAL`, `BLOCKED`, provisional surrogate,
strict-OPM replay и organizer high-fidelity Model Z.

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

Показать в `outputs/runs/<run_id>/`:

- `run_report.json`;
- baseline/optimized/delta NPV;
- top candidates и optimizer diagnostics;
- provider provenance и validation badges;
- `wells_schedule.inc` и parse-back result.

Значения NPV читать из `run_report.json` конкретного запуска. Старые значения
`8.642815`, `9.246284` и `+0.603469` относятся к историческому integration
snapshot и не являются текущим baseline.

## 5. API/UI

```powershell
.\.venv\Scripts\aios-track2.exe serve --host 127.0.0.1 --port 8765
```

Открыть `http://127.0.0.1:8765/`, выбрать scenario и `team_surrogate`,
запустить MAS OFF. Показать history, traces, top candidates, diagnostics,
provider metadata и download schedule. UI не показывает API key или checkpoint.

## 6. Финальная оговорка

Demo подтверждает интеграцию заменяемого trajectory provider с текущим runtime.
Он не подтверждает Eclipse semantics, high-fidelity Model Z, organizer parity
или submission readiness. Autonomous NPV campaign уже закрыта; следующий шаг —
targeted data и surrogate vNext, описанные в
[SURROGATE_TEAM_START_HERE.md](SURROGATE_TEAM_START_HERE.md).
