# Документация проекта

Это навигация по текущему AIOS Track 2. Все документы ниже относятся к
project-owned runtime, кроме явно обозначенных архивов и organizer originals.

## Быстрый старт

1. Прочитайте [README проекта](../README.md).
2. Проверьте [статус KT2](KT2_STATUS.md) и [блокеры](blockers.md).
3. Для архитектуры используйте [границу AIOS](aios_architecture.md) и
   [архитектуру runtime](architecture.md).
4. Для запуска используйте [сценарий KT2 demo](KT2_DEMO.md).
5. Surrogate-команде сначала прочитайте
   [SURROGATE_TEAM_START_HERE](SURROGATE_TEAM_START_HERE.md).
6. Перед публикацией проверьте [чек-лист release](repository_release.md) и
   [чек-лист KT2](KT2_CHECKLIST.md).
7. Для текущего решения используйте [PROJECT_STATUS](PROJECT_STATUS.md) и
   [RELEASE_READINESS](RELEASE_READINESS.md); для нового artifact —
   [VNEXT_INTEGRATION_RUNBOOK](VNEXT_INTEGRATION_RUNBOOK.md).

## Архитектура и контракты

- [Слои AIOS и authority](aios_architecture.md)
- [Архитектура runtime](architecture.md)
- [Доменная модель](domain.md)
- [Контракты данных](data_contracts.md)
- [Контракт TrajectoryProvider](trajectory_provider_contract.md)
- [Архитектура MAS](mas_architecture.md)
- [Инструменты MAS и RunResult](mas_tool_contract.md)
- [LLM runtime и Polza](llm_runtime.md)
- [Optimizer и SearchPlan](optimizer_search.md)
- [Интеграция surrogate](surrogate_integration.md)
- [Аудит upstream surrogate](surrogate_upstream.md)

## KT2 и текущий статус

- [Матрица статуса KT2](KT2_STATUS.md)
- [Статус surrogate KT2](KT2_SURROGATE_STATUS.md)
- [START HERE для surrogate-команды](SURROGATE_TEAM_START_HERE.md)
- [Чек-лист KT2](KT2_CHECKLIST.md)
- [Сценарий KT2 demo](KT2_DEMO.md)
- [Текущий итоговый статус](final_status.md)
- [Текущий источник истины проекта](PROJECT_STATUS.md)
- [Release readiness](RELEASE_READINESS.md)
- [Runbook приёма surrogate vNext](VNEXT_INTEGRATION_RUNBOOK.md)
- [Прогресс](progress.md)
- [Блокеры](blockers.md)
- [Backlog до submission](backlog_to_submission.md)
- [План первых surrogate experiments](first_surrogate_experiments.md)
- [Журнал экспериментов](experiments.md)
- [Контракт ограничений](constraints.md)
- [Воспроизводимость и delivery](reproducibility.md)

## Release и evidence

- [Исторический release snapshot](release_snapshot.md)
- [Подготовка repository к release](repository_release.md)
- [Handoff hard-negative evidence](../experiments/surrogate_handoff/phase9_campaign_01/README.md)
- [Текущая review](review_current_state.md)
- [Исходные Accepted ADR](decisions/README.md)

## Границы источников

- `docs/decisions/` — принятые архитектурные решения. Перевод ниже не меняет
  их смысл и статус.
- `docs/internal/` — архивные research, review и prompt notes. Они сохраняются
  как evidence и могут описывать более раннее состояние; текущий статус нужно
  брать из документов выше.
- `external/organizer/` — organizer reference/originals. Их нельзя
  редактировать или переводить внутри проекта.
