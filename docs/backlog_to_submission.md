# Backlog до submission

Это backlog после Phase 4C и pre-surrogate quality gate. Текущий live LLM/MAS
и experiment UI уже реализованы. Synthetic/mock uplift не является submission
claim.

## P0 — следующая фаза

| Задача | Критерий готовности |
|---|---|
| Интегрировать team surrogate через `TrajectoryProvider` | Provider проходит contract/conformance tests и возвращает trajectory на согласованном horizon |
| Валидировать trajectory contract | Проверены required fields, units, provenance, model/dataset versions и typed failures |
| Запустить surrogate + MAS OFF baseline experiments | Есть reproducible runs с seed, config, artifacts и validation status |
| Сформировать NPV experiment matrix | Сравнение baseline/optimized через один Official CHDD на согласованных сценариях |
| Получить verified unchanged-Model-Z run | Simulator version, configuration, outputs и acceptance evidence зафиксированы |
| Закрыть organizer validation profile | Unknown limits устранены или явно согласованы для final candidate |

## P1

| Задача | Критерий готовности |
|---|---|
| MAS SearchPlan tuning | `producer_regional_factors` и другие executable search families не дают пустой альтернативный scope без явного reason |
| Безопасный fallback к валидной search family | При неполном planner intent compiler сохраняет воспроизводимый bounded search без прямых rates от LLM |
| Сравнить MAS ON и MAS OFF | Controlled A/B на том же provider, seed, budget, horizon и CHDD config |
| Улучшить Coordinator 9/10 при необходимости | Повторная reliability acceptance с typed output и authority checks |
| Оптимизировать LLM latency/cost при необходимости | Измеримый выигрыш без ослабления schema, provider provenance или fallback policy |

## P2 / later

- Optional DeepSeek Harness/MCP только если spike докажет пользу; transport не
  содержит business logic.
- Более широкий provider benchmark.
- Дополнительная UI polish.
- Некритические архитектурные улучшения.

## DEFERRED

MARL, новый optimizer и новая reservoir physics остаются deferred. Их нельзя
делать текущим P0 без verified benchmark, labels и отдельного ADR.

## Выполнено

- Phase 1 core integration hardening;
- Phase 3A runtime wiring и stable RunResult;
- Phase 4A numerical hardening;
- Phase 4B live MAS, Polza boundary и experiment UI;
- Phase 4C live reliability hardening;
- pre-surrogate quality-gate A/B diagnostics;
- documentation/release freeze preparation.

## Evidence

Последняя проверка: **88 passed**, `compileall`, `pip check` и
`git diff --check` пройдены. Контролируемый A/B показал uplift в MAS OFF и
нулевой delta в MAS ON из-за planner/SearchPlan с пустыми regional factors.
Этот quality issue сохранён как P1 backlog и не исправлялся в freeze pass.

# Phase 4D complete / next gate

SearchPlan executability, deterministic fallback, historical control-history
priors, and conservative/normal/wide proposal profiles are implemented and
covered by offline regression tests. This work does not add physics or a
surrogate. Stop feature development here until the team surrogate is available
for the first real experiment matrix documented in
`docs/first_surrogate_experiments.md`.
