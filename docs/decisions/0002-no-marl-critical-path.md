# ADR 0002: Не использовать MARL в critical path

## Статус

Accepted.

## Контекст

Track 2 допускает learned surrogate и multi-agent system, но не доказывает,
что MARL является обязательным или лучшим numerical optimizer для Model Z.
Нет MARL benchmark, дешёвого verified environment, label corpus,
validated reward или проверенной обработки constraints.

## Решение

MARL/RL не является primary numerical optimization engine critical path.
Основой остаётся прозрачный constrained numerical search: beam/candidate search
для sparse interventions, CMA-ES, Differential Evolution или другой
обоснованный derivative-free optimizer.

RL/MARL можно изучать позже при наличии reliable cheap environment, labels,
validated rewards/constraints и transfer на Model Z. Это не утверждает, что
MARL экспериментально хуже.

LLM agents также не выбирают final rates напрямую: это обошло бы optimizer и
validation boundaries.

## Последствия и пересмотр

Search проще инспектировать: видны candidate generation, feasibility и CHDD.
Цена решения — возможное увеличение числа surrogate evaluations и tuning.
Пересмотр требует воспроизводимого эксперимента с environment, reward,
constraints, sample efficiency и transfer. Новый ADR должен явно supersede
ADR 0002.
