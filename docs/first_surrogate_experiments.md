# Первые эксперименты с surrogate

Phase 5 уже содержит небольшой deterministic MAS-OFF integration run. Этот
документ описывает следующую reproducible experiment matrix, а не утверждает
готовность high-fidelity Model Z.

## Входной gate

Перед большой matrix должны быть зафиксированы provider contract, units,
provenance, model/dataset version, artifact hash и validation result. Official
CHDD остаётся единственным economic authority.

## Matrix A — MAS OFF

Один artifact, scenario, seed, horizon, CHDD config и evaluation budget.
Профили: `conservative`, `normal`, `wide`. Бюджеты: 250, 500, 1000.
Seeds — небольшой фиксированный набор.

Сохранять NPV, delta, candidate counts, trajectory rejects, constraint
rejects/repairs, runtime, provider invocation count, provenance и artifact
hashes.

## Matrix B — MAS ON

Для лучшей стабильной конфигурации сравнить MAS OFF и MAS ON на том же
artifact, seed, profile, budget, horizon и CHDD config. Отдельно сохранять
planner intents, SearchPlan requested/effective scope, traces, repairs и
fallback diagnostics.

## Обязательные проверки

- baseline и optimized CHDD считаются одним `CandidateEvaluator`;
- invalid trajectory не доходит до CHDD;
- SearchPlanCompiler остаётся между MAS и optimizer;
- provider metadata и provenance переживают весь run;
- schedule writer проходит supported-subset parse-back;
- `HIGH_FIDELITY_MODEL_Z_VERIFIED=false` до organizer validation.

Не выбирать профиль только по uplift на known-stub/synthetic и не превращать
historical priors в hard constraints.
