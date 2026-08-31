# Архитектурные решения

ADR — долговечная запись важного решения: контекст, обоснование, последствия,
evidence и условия пересмотра. Перевод текущего текста ниже не меняет смысл
или статус принятых решений.

| ADR | Решение | Статус |
|---|---|---|
| [0001](0001-use-official-chdd.md) | Использовать официальный CHDD | Accepted |
| [0002](0002-no-marl-critical-path.md) | Не использовать MARL в critical path | Accepted |
| [0003](0003-hierarchical-action-space.md) | Иерархическое mixed-variable action space | Accepted |
| [0004](0004-surrogate-predicts-trajectories.md) | Surrogate предсказывает trajectories | Accepted |
| [0005](0005-opm-flow-not-truth-engine-yet.md) | OPM Flow пока не authoritative truth engine | Accepted / blocked |
| [0006](0006-harness-ready-mas-domain-boundary.md) | Harness-ready MAS domain boundary | Accepted |
| [0007](0007-availability-oriented-llm-routing.md) | Availability-oriented LLM routing с provenance | Accepted |

Новое архитектурное решение требуется при изменении system boundary, source of
truth, critical numerical strategy, action space, surrogate interface или MAS
responsibility. Изменение смысла существующего ADR оформляется отдельным
superseding ADR.
