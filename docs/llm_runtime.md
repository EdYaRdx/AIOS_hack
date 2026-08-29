# LLM runtime

Дата актуального описания: 2026-08-30. Это verified Phase 4C behavior,
зафиксированный для pre-surrogate snapshot.

## Boundary и roles

`LlmProvider` — project-owned protocol. `PolzaLlmProvider` использует один
OpenAI-compatible transport boundary без ML framework types и SDK dependency.
Он обращается к `/api/v1/chat/completions`; `/models` используется для проверки
доступности модели.

Live MAS состоит из трёх bounded ролей:

- `Production Planner` возвращает `ProductionSearchIntent`;
- `Injection Planner` возвращает `InjectionSearchIntent`;
- `Coordinator` возвращает `CoordinatorDecision`.

Typed output проходит общий structured-output helper и локальную Pydantic
validation. Затем `SearchPlanCompiler` передаёт ограниченный intent в тот же
deterministic optimizer/evaluator/CHDD path. LLM не задаёт rates, Candidate,
trajectory, NPV или constraint truth.

## Model и routing

Текущая модель:
`deepseek/deepseek-v4-flash-0731`.

Production/demo policy:

```text
routing_mode=auto
allow_fallbacks=true
configured provider preference=fireworks
```

При `auto` provider не pin-ится через `provider.only`; фактический route
сохраняется как provenance. В последней acceptance-серии успешные вызовы
сообщали `openrouter`. Это не следует выводить только из top-provider metadata.

Strict policy для benchmark/debug:

```text
routing_mode=strict
allow_fallbacks=false
provider.only=[configured provider]
```

При подтверждённом расхождении strict request завершается typed provider
failure. Автоматический fallback не включается.

## Надёжность structured output

Используется один общий helper для smoke и live MAS:

- безопасная нормализация whitespace и одной документированной markdown fence;
- JSON parsing и Pydantic validation с `extra="forbid"`;
- schema запрещает numerical controls и framework-specific types;
- максимум один semantic-preserving repair call;
- повторная ошибка завершается `LLM_OUTPUT_INVALID`;
- неизвестные tools запрещены, число tool/LLM calls ограничено.

Все три текущие MAS роли используют `reasoning=none`. Acceptance показала
лучшую стабильность typed schema без reasoning и без скрытого chain-of-thought.

## Retries и typed failures

Сетевые retry bounded: максимум два повтора для HTTP 429/500/502/503/504,
timeout и connection failures с коротким backoff. Ошибки 400/401/402/403,
ошибки configuration и invalid request не повторяются.

Основные typed failures: `LLM_CONFIGURATION_ERROR`,
`LLM_PROVIDER_UNAVAILABLE`, `LLM_OUTPUT_INVALID`, а также ограничения tool/call
loop. MAS OFF не создаёт LLM provider и работает без сети. MAS ON без ключа
завершается configuration error.

## Provenance

Каждый live call может сохранять только sanitized metadata:

- requested и actual model;
- configured/requested и reported provider;
- routing mode и `fallback_used`;
- network retry и structured repair counts;
- latency;
- prompt, cached prompt, completion и reasoning token counts;
- cost, если API её возвращает;
- tool calls, schema validation status и bounded trace summary.

`POLZA_API_KEY` не сериализуется в scenario, RunResult, provenance, trace,
frontend, logs, documentation или exception message. Диагностика показывает
только configured yes/no.

## Verified acceptance

- Production Planner: 20/20 valid typed outputs;
- Injection Planner: 20/20 valid typed outputs;
- Coordinator: 9/10 valid outputs;
- final `llm-smoke`: PASS;
- known-stub MAS ON E2E: 3/3 PASS;
- synthetic MAS ON E2E: 3/3 PASS;
- API full MAS POST: 3/3 HTTP 200;
- regression suite: 88 passed.

Эти результаты подтверждают integration reliability, но не high-fidelity Model Z
physics и не submission NPV.
