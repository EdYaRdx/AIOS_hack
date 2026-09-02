# Backlog до submission

Текущий продукт прошёл основную integration hardening и подключил
предварительный team surrogate. Synthetic и predicted uplift остаются
экспериментальными сигналами.

## P0 — внешние входы

| Задача | Критерий готовности |
|---|---|
| Verified Model Z trajectory labels | Versioned dataset, schema, split и reproducible provenance |
| Unchanged high-fidelity Model Z run | Simulator version, config, outputs и acceptance evidence |
| Organizer validation profile | Все limits и semantics известны или явно отмечены unknown |
| Повторяемая live MAS acceptance | Повторный Polza smoke, typed planners, coordinator, tools и surrogate E2E в целевом окружении |

## P1 — стабилизация

| Задача | Критерий готовности |
|---|---|
| MAS SearchPlan tuning | В executable search families появляются альтернативы без прямых rates от LLM |
| Controlled MAS OFF/ON matrix | Один artifact, scenario, seed, horizon, budget и CHDD config |
| Labelled train/development evaluation | Frozen artifact оценён на явных split без открытия blind |
| Docker acceptance | Build, `/api/status`, UI, surrogate run и schedule download |
| Final provenance package | Model/dataset/checkpoint hashes, metrics, limitations и run artifacts |

## P2 / later

- broader provider/model comparison;
- UI polish и performance tuning после evidence;
- active learning и calibration после high-fidelity labels;
- optional DeepSeek Harness/MCP только при доказанной пользе и отдельном
  transport boundary.

## DEFERRED

MARL, новый optimizer, новая reservoir physics и large-scale tuning остаются
отложенными. Они требуют verified benchmark, labels и отдельного ADR.

## Выполнено

- Phase 1 core integration hardening;
- Phase 3A runtime wiring и stable RunResult;
- Phase 4A numerical hardening;
- Phase 4B live MAS, Polza boundary и experiment UI;
- Phase 4C reliability hardening;
- Phase 4D SearchPlan executability и historical priors;
- Phase 5 provisional surrogate integration и KT2 documentation.
- Phase 7 new provisional artifact integration, Docker/API/UI acceptance и release documentation.
