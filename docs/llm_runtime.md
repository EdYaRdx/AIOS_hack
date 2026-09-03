# LLM runtime

Дата актуального описания: 2026-09-02. Это документация текущей project-owned
границы Polza и live MAS; live acceptance зависит от доступности внешней сети.

## Граница и роли

`LlmProvider` — project-owned protocol. `PolzaLlmProvider` использует один
OpenAI-compatible transport без ML framework types и SDK dependency. Запросы
идут в `/api/v1/chat/completions`, а `/models` используется только для проверки
доступности модели.

Live MAS состоит из трёх bounded ролей:

- `Production Planner` возвращает `ProductionSearchIntent`;
- `Injection Planner` возвращает `InjectionSearchIntent`;
- `Coordinator` возвращает `CoordinatorDecision`.

Output проходит общий structured-output helper и локальную Pydantic validation.
Затем `SearchPlanCompiler` передаёт intent в тот же deterministic
optimizer/evaluator/CHDD path. LLM не задаёт rates, Candidate, trajectory, NPV
или constraint truth.

## Модель и routing

```text
model = deepseek/deepseek-v4-flash-0731
routing_mode = auto
allow_fallbacks = true
configured provider preference = fireworks
```

В `auto` configured provider является предпочтением, а actual route сохраняется
в sanitized provenance. Предыдущая Phase 4 acceptance сообщала actual route
`openrouter`; это не выводится только из top-provider metadata.

Для benchmark/debug доступен строгий режим:

```text
routing_mode = strict
allow_fallbacks = false
provider.only = [configured provider]
```

Подтверждённый provider mismatch в strict режиме даёт typed failure. Policy не
ослабляется ради зелёного smoke.

## Структурированный output

Для smoke и live MAS используется один helper:

- нормализация whitespace и одной документированной markdown fence;
- JSON parsing и Pydantic validation с `extra="forbid"`;
- schemas не разрешают numerical controls и framework-specific types;
- максимум один semantic-preserving repair call;
- повторная ошибка даёт `LLM_OUTPUT_INVALID`;
- unknown tools запрещены, число calls ограничено.

Текущие planners используют `reasoning=none` в live acceptance policy.

## Retries и typed failures

Сетевые retries ограничены двумя повторами для 429/500/502/503/504, timeout и
connection failures. Ошибки 400/401/402/403, configuration и invalid request
не повторяются. Основные typed failures: `LLM_CONFIGURATION_ERROR`,
`LLM_PROVIDER_UNAVAILABLE`, `LLM_OUTPUT_INVALID` и ошибки tool/call loop.

MAS OFF не создаёт LLM provider и работает без сети. MAS ON без ключа даёт
configuration error.

## Provenance и безопасность

В report могут сохраняться только sanitized поля:

- requested/actual model и requested/reported provider;
- routing mode, `fallback_used` и retry count;
- latency, prompt/cached prompt/completion/reasoning tokens;
- cost, если её вернул API;
- tool calls, schema validation, repair count и bounded trace summary.

`POLZA_API_KEY` не попадает в scenario, RunResult, provenance, trace, frontend,
logs, documentation или exception message. Диагностика сообщает только
`configured: yes/no`.

## Historical acceptance evidence

В предыдущем live acceptance были зафиксированы Production Planner 20/20, Injection Planner
20/20, Coordinator 9/10, `llm-smoke` PASS, MAS ON E2E для known-stub и
synthetic, а также API POST 3/3 HTTP 200. Успешные calls сообщали actual route
`openrouter` при configured provider preference `fireworks` и
`routing_mode=auto`, поэтому provenance сохранён как fallback evidence.

В Phase 7 MAS ON run с current provisional surrogate прошёл после одной
transient structured-output failure Injection Planner. Эта ошибка не привела к
изменению numerical core или authority boundaries. Новый live acceptance нужно
запускать отдельно, если требуется проверить доступность внешнего Polza
transport в текущем окружении. Текущий `aios-track2 status` сообщает
`polza_live_smoke_passed=false` и `real_llm_mas_ready=false`, пока новое
evidence не получено в текущем процессе.
