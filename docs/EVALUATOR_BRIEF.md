# Evaluator brief

> **Earlier product snapshot.** This brief describes the prior R1-W6-RATE195 application registry. It is not the final CANDIDATE_SAFE defense record. Use [the reviewed defense pack](defense/README.md); the local final producer-BHP status is HOLD pending a unit-aware recheck.

Короткий production-facing путь для evaluator и оператора demo. Источник
численных значений — machine-readable reports и manifests, а не скриншот.

## Что работает

- канонический сценарий: 103 скважины, 224 месяца, initial state `2007-01-01`;
- bounded MAS/SearchPlan boundary, deterministic numerical optimizer,
  constraints, trajectory validation и `OfficialChddAdapter`;
- `team_surrogate` с artifact `wellst-v1-ec95df7f7c95` в режиме
  `PREDICTED_SURROGATE / provisional_pretrain`;
- API/UI с approved scenario catalog, MAS ON/OFF, seed, evaluation budget,
  search width/profile, diagnostics, trace, history и
  `wells_schedule.inc` download;
- current physical incumbent `R1-W6-RATE195`: well 6, injector, `RATE 195`,
  `11919.928708790138 M RUB`, delta `+145.98055196608402 M RUB`, uplift
  `+1.2398606654427577%`, Strict OPM reproduction `2/2`, absolute diff `0.0`.

## Как читать результат

`PREDICTED_SURROGATE` — Official CHDD на trajectory, которую выдал surrogate.
`PROVISIONAL_STRICT_OPM` — отдельный локальный physical replay. Эти поверхности
не являются одной шкалой и не должны сравниваться как один uplift.

MAS — `OPTIONAL / ADVISORY`: агенты формируют bounded intent и приоритеты;
`SearchPlanCompiler`, numerical optimizer, constraints и Official CHDD сохраняют
authority. Контролируемое A/B evidence не подтверждает экономическое преимущество
MAS над MAS OFF.

## Рекомендуемый путь

1. Открыть UI и сначала запустить Smoke (`phase1-known-stub`, MAS OFF, budget 2,
   width 2), если нужно проверить wiring.
2. Для canonical выбрать `baseline-real-initial-state-v1`, provider
   `team_surrogate`, MAS OFF, seed 42, Normal, budget 256, preset
   `Recommended Wide-16`.
3. В результате показать baseline/best/delta, provider и artifact provenance,
   budget accounting, top candidates, MAS trace и download schedule.
4. Physical вкладку открывать отдельно: current R1 показывается как текущий
   incumbent, H14-001 — только как historical evidence.

## Границы

Organizer-native Model Z parity и submission NPV не подтверждены. Если Strict OPM
окружение недоступно, UI должен показывать `environment unavailable`; это не
означает, что сохранённый физический кандидат failed. Multiwell acquisition
diagnostics существуют, но `MULTIWELL_PRODUCTION_READY=false`.

Подробности: [evaluator-briefing.md](evaluator-briefing.md),
[JUDGE_QA.md](JUDGE_QA.md), [DEMO_5_MIN.md](DEMO_5_MIN.md),
[phase16_requirements_matrix.md](phase16_requirements_matrix.md).
