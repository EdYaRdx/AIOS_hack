# ADR 0002: Не использовать MARL в critical path

## Статус

Accepted

## Контекст

Track 2 требует scalable multi-agent system и допускает learned surrogate.
Организаторские материалы обсуждают RL/MAS, но не доказывают, что MARL
является обязательным или лучшим numerical optimizer для Model Z.

В репозитории нет MARL benchmark, дешёвого verified training environment,
label corpus, validated reward или проверенной обработки constraints.

## Решение

MARL/RL не является primary numerical optimization engine текущего critical
path. Основой служит прозрачный constrained numerical search: beam/candidate
search для sparse interventions, CMA-ES, Differential Evolution или другой
обоснованный derivative-free optimizer.

RL/MARL можно изучать позже только при наличии дешёвого reliable environment,
достаточных simulator labels, проверенных rewards/constraints и transfer на
Model Z. Это не утверждает, что MARL экспериментально хуже.

## Обоснование и последствия

Прозрачный поиск проще инспектировать: видны candidate generation,
feasibility и official CHDD. Цена решения — возможная потребность в большем
числе surrogate evaluations и tuning mixed variables. MARL не запрещён
навсегда, а отложен до появления evidence.

LLM agents также не выбирают final rates напрямую: это обошло бы
deterministic optimizer и validation boundaries.

## Evidence

- organizer AIOS lecture/onboarding materials в `docs/organizer/`;
- `docs/internal/prompts/prompt_10.md`.

В репозитории нет численного сравнения MARL с выбранным numerical search.

## Условия пересмотра

Нужен воспроизводимый эксперимент с reliable cheap environment, validated
reward/constraints, sample efficiency и transfer. Новый ADR должен явно
supersede ADR 0002.
