# ADR 0007: Availability-oriented LLM routing with provenance

## Статус

Accepted

## Контекст

Phase 4C показала, что provider preference и фактический inference route в
Polza могут различаться. Для production/demo path требуется рабочий live LLM,
но benchmark reproducibility и provider verification нельзя терять.

## Решение

Основной production/demo режим использует:

```text
routing_mode=auto
allow_fallbacks=true
```

В этом режиме configured provider является preference, а actual model/provider
route сохраняется в sanitized provenance. Acceptance не делает вывод о route
только по `/models` metadata.

Для benchmark/debug доступен strict режим:

```text
routing_mode=strict
allow_fallbacks=false
provider.only=[configured provider]
```

Если Polza подтверждает другой route, strict call завершается fail-closed.
Автоматический routing не является заменой model/provider provenance.

## Последствия

Live MAS может использовать доступный route без изменения numerical core, при
этом report сохраняет фактический route и fallback status. Strict acceptance
остаётся воспроизводимой policy для случаев, когда provider pinning необходимо.
Ни один режим не передаёт LLM authority над rates, trajectory, constraints или
official CHDD.

## Evidence

- `docs/llm_runtime.md`;
- Phase 4C live acceptance: configured preference `fireworks`, successful
  calls reported `openrouter`;
- `src/aios_track2/mas/llm.py` project-owned provider boundary.

## Условия пересмотра

Пересмотр требуется при изменении Polza routing contract, необходимости
обязательного fixed provider для submission или появлении другого verified
LLM transport. Изменение должно сохранить sanitized provenance и authority
boundaries.
