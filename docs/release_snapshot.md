# Release snapshot

Дата: 2026-08-29
Версия проекта: 0.1.0
Ветка: main
HEAD на момент аудита: d8c9e90
Состояние: freeze documentation prepared; commit и push не выполнялись.

## Возможности снимка

- Единственный editable Python source: src/aios_track2/.
- JSON OptimizationScenario и CLI optimize --scenario.
- Offline KnownStubTrajectoryProvider и SyntheticDeclineProvider.
- Constraint -> provider -> official CHDD -> ranking -> writer -> parse-back.
- Baseline/optimized/delta report, top-K, repairs, provenance, traces и
  diagnostics в outputs/runs/<run_id>/.
- Local stdlib status/demo UI.
- Русская каноническая документация, review и minimal backlog.

## Фактические проверки

| Команда | Результат |
|---|---|
| .venv\Scripts\python.exe -m pytest -q | 52 passed |
| .venv\Scripts\python.exe -m compileall -q src tests experiments | успешно |
| .venv\Scripts\python.exe -m pip check | No broken requirements found. |
| git diff --check | без ошибок |
| aios-track2 optimize --scenario configs\phase1.known_stub.json | exit code 0 |
| aios-track2 demo | exit code 0 |
| aios-track2 status | exit code 0, CHDD available, BLK-001 |
| aios-track2 inspect-model-z | exit code 0, 103 wells, 370 supported steps |

Docker image build не включён в verified results: локальный Docker Linux daemon
недоступен. High-fidelity Model Z run не включён и не заявляется.

## Ограничения

synthetic/stub CHDD != Model Z verified NPV. Нет verified Model Z labels,
trained/validated surrogate, unchanged authoritative simulator и полного
machine-readable organizer validation profile. Organizer originals сохранены и
не изменены; public redistribution policy требует решения владельцев.

Крупнейшие tracked assets: Model Z grid 75,258,040 bytes и archive
18,414,034 bytes. Git LFS автоматически не включался.

## Flags

- DOCUMENTATION_RU_READY = true
- ARCHITECTURE_REVIEWED = true
- CURRENT_VERSION_FROZEN = true (логический snapshot, не commit)
- GITHUB_PUSH_READY = false
- GITLAB_PUSH_READY = false
- CORE_INTEGRATION_READY = true
- HIGH_FIDELITY_MODEL_Z_VERIFIED = false
- SUBMISSION_READY = false

## Следующий этап

Следующий development phase не начинается автоматически. Перед ним человек
должен проверить diff, policy organizer assets и внешний simulator/surrogate
plan. До появления evidence проект нельзя называть production/high-fidelity.

## Команды для человека

Команды ниже намеренно не выполняются автоматически:

~~~powershell
git status
git diff --stat
git diff
git add -A
git commit -m "Зафиксировать текущую версию проекта"
git push origin main
git push gitlab main
~~~
