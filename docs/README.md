# Документация AIOS Track 2

Это навигация по текущему production-candidate runtime. Для первого знакомства
достаточно README и четырёх документов: установка, архитектура, пользовательский
guide и release readiness.

## Текущая истина

| Вопрос | Канонический источник |
|---|---|
| Как установить и запустить | [getting-started.md](getting-started.md) |
| Как устроены границы authority | [architecture.md](architecture.md) и Accepted ADR |
| Как пользоваться UI | [user-guide.md](user-guide.md) |
| Как работает strict OPM | [physical-verification.md](physical-verification.md) |
| Что означает H14-001 | [h14-evidence.md](h14-evidence.md) |
| Как считается CHDD | [economics-and-chdd.md](economics-and-chdd.md) |
| Где лежит artifact | [artifacts.md](artifacts.md) |
| Как воспроизвести результат | [reproducibility.md](reproducibility.md) |
| Какие API стабильны | [api.md](api.md) |
| Что делать при сбое | [troubleshooting.md](troubleshooting.md) |
| Соответствие требованиям Track 2 | [requirements-compliance.md](requirements-compliance.md) |
| Ограничения и допустимые claims | [limitations.md](limitations.md) |
| Итог readiness | [release-readiness.md](release-readiness.md) |

Численные claims берутся из [authoritative release manifest](../experiments/final_claim_manifest.json).
Environment-sensitive readiness проверяется командой <code>aios-track2 status</code>.
Release-candidate operational checks описаны в [release-readiness.md](release-readiness.md).

## Active documentation

- [getting-started.md](getting-started.md) — свежая установка, artifact, UI и smoke.
- [architecture.md](architecture.md) — runtime, MAS, surrogate и physical lane.
- [user-guide.md](user-guide.md) — рабочий сценарий evaluator и UI.
- [operator-guide.md](operator-guide.md) — процессы запуска, остановки, outputs и Docker.
- [physical-verification.md](physical-verification.md) — capability и H14 replay.
- [h14-evidence.md](h14-evidence.md) — одна human-readable страница H14-001.
- [economics-and-chdd.md](economics-and-chdd.md) — Official CHDD и границы сравнения.
- [artifacts.md](artifacts.md) — delivery contract, hashes и установка.
- [reproducibility.md](reproducibility.md) — provenance и воспроизводимость.
- [api.md](api.md) — стабильные HTTP endpoints.
- [troubleshooting.md](troubleshooting.md) — реальные failure modes.
- [requirements-compliance.md](requirements-compliance.md) — evidence-based matrix.
- [limitations.md](limitations.md) — что можно и нельзя утверждать.
- [release-readiness.md](release-readiness.md) — текущий release-candidate receipt.
- [documentation-map.md](documentation-map.md) — inventory и классификация всей документации.

## Accepted decisions

Архитектурные решения находятся в [docs/decisions](decisions/README.md). Они
фиксируют Official CHDD, отсутствие MARL в critical path, hierarchical action
space, surrogate boundary, OPM boundary, MAS boundary, routing policy и
physical verification lane. Изменение смысла принятого решения оформляется
новым superseding ADR.

## История

Документы Phase 1–19 в <code>experiments/phase*/</code>, старые reviews и research
сохранены как evidence или historical record. Они не являются инструкциями для
нового запуска. Их статус указан в [documentation-map.md](documentation-map.md).
