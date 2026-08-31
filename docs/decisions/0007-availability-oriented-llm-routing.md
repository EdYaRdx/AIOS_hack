# ADR 0007: Availability-oriented LLM routing с provenance

## Статус

Accepted.

## Контекст

Phase 4C показала, что provider preference и фактический inference route в
Polza могут различаться. Рабочий live LLM нужен production/demo path, но
benchmark reproducibility и provider verification нельзя терять.

## Решение

Основной production/demo режим:

```text
routing_mode=auto
allow_fallbacks=true
```

Configured provider является preference, а actual model/provider route
сохраняется в sanitized provenance. Acceptance не делает вывод о route только
по `/models` metadata.

Для benchmark/debug доступен strict режим:

```text
routing_mode=strict
allow_fallbacks=false
provider.only=[configured provider]
```

Если Polza подтверждает другой route, strict call завершается fail-closed.
Automatic routing не заменяет model/provider provenance.

## Последствия и пересмотр

Live MAS может использовать доступный route без изменения numerical core,
сохраняя фактический route и fallback status. Strict acceptance остаётся
воспроизводимой policy при необходимости provider pinning. Ни один режим не
передаёт LLM authority над rates, trajectory, constraints или CHDD.

Evidence: `docs/llm_runtime.md`, Phase 4C acceptance и
`src/aios_track2/mas/llm.py`. Пересмотр нужен при изменении Polza contract,
обязательном fixed provider для submission или появлении verified transport.
