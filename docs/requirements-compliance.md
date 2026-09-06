# Requirements compliance matrix

Эта матрица консервативна: PASS означает наличие проверяемого evidence, а не
уверенность команды. Organizer-native claims отдельно не повышаются.

| Требование Track 2 | Статус | Evidence | Комментарий |
|---|---|---|---|
| MAS | PARTIAL | [architecture.md](architecture.md), <code>src/aios_track2/mas/</code> | typed bounded MAS path реализован; objective benefit не доказан |
| Live LLM | PARTIAL | <code>src/aios_track2/mas/llm.py</code>, <code>llm-smoke</code> | зависит от внешнего Polza и environment |
| Neural surrogate | PARTIAL | [artifacts.md](artifacts.md), artifact manifest | WellST inference contract работает, fidelity provisional |
| 100+ wells | PASS | canonical scenario, initial-state CSV | 103 wells присутствуют в canonical input |
| Coordinated control | PARTIAL | SearchPlan/typed intents/tests | coordination bounded; physical benefit не подтверждён |
| Open/stop/regime actions | PASS | action-space ADR, schedule parser/writer tests | поддерживаемый subset реализован |
| Producer-to-injector conversion | PARTIAL | constraints/action-space contract | numeric/search support есть, physical parity не доказана |
| Forecast trajectory | PARTIAL | <code>TrajectoryProvider</code>, validator, surrogate provider | prediction path есть; high-fidelity truth отсутствует |
| NPV/CHDD | PASS | <code>OfficialChddAdapter</code>, organizer CHDD v7.0.2 | authority сохранён и используется для baseline/candidates |
| Constraints | PASS | <code>ConstraintEngine</code>, trajectory validator, tests | hard checks/repairs audited |
| Web UI | PASS | FastAPI app, Phase19 operational tests | offline catalog/run/history/trace/download проверены |
| Interpretability | PARTIAL | explanations, diagnostics, traces, top-K | audit trail есть; LLM reasoning не раскрывается |
| Scalability | PARTIAL | canonical 224-month input, full-horizon command | scale path есть; production performance claim не закрыт |
| Compute efficiency | PARTIAL | surrogate screening, bounded search diagnostics | fast replacement physics не равна accuracy proof |
| No manual intervention | PARTIAL | offline CLI/API flow | physical verification и artifact delivery требуют operator action |
| <code>wells_schedule.inc</code> | PASS | writer, run output, download endpoint | generated supported-subset artifact сохраняется |
| Fidelity/generalization | BLOCKED | <code>experiments/chdd_parity/</code>, readiness/status | organizer-native Model Z parity недоступна |
| Reproducibility | PASS | [reproducibility.md](reproducibility.md), Phase18/19 evidence | clean clone/package/Docker offline paths проверены |
| Submission evaluation | OPEN | protected organizer environment absent | submission labels и native validation не доступны |

## Итог

Internal engineering path и documentation/evaluator path готовы. Внешние
organizer-native validation и protected-label evaluation остаются отдельными
OPEN/BLOCKED items; они не скрываются под PASS.
