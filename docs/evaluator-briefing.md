# Evaluator briefing

> **Superseded for the 2026-10-02 final defense review.** The incumbent and click path below describe an earlier product/UI snapshot. Do not present R1-W6-RATE195 as the final CANDIDATE_SAFE artifact. Use the current [defense pack](defense/README.md), [demo route](defense/05_DEMO_SCRIPT.md), and [final audit](defense/10_DOCUMENTATION_FINAL_AUDIT.md). Local final producer-BHP status is HOLD until bara/atm are reconciled.

Этот документ — короткая внешняя инструкция для evaluator, tracker и
оператора demo. Он фиксирует, что показывать, какие числа допустимо называть
и какие evidence surfaces нельзя смешивать.

For oral defense use [demo-and-defense.md](demo-and-defense.md),
[judge-qa.md](judge-qa.md) and [evidence-map.md](evidence-map.md). This
briefing remains the short evaluator path; the defense pack contains expanded
answers and claim sources.

## Productionization truth

The production search path is ready as a bounded numerical workflow with
coverage-first admission, typed MAS validation, Official CHDD, traceable
provenance, and schedule parse-back. MAS physical superiority, multiwell
production readiness, and physically calibrated acquisition are still false.
The active provisional physical incumbent is `R1-W6-RATE195` at
`11919.928708790138` M RUB; this is separate from predicted surrogate CHDD.

## One-minute truth

| Поверхность | Текущий статус | Корректная формулировка |
|---|---|---|
| Engineering runtime | READY | CLI, API/UI, scenario catalog, optimizer, Official CHDD, reports и schedule writer работают offline |
| Predicted surrogate | AVAILABLE / PROVISIONAL | WellST artifact прогнозирует trajectory; Official CHDD считает predicted CHDD |
| Local strict OPM | PROVISIONAL | Текущий R1-W6-RATE195 воспроизведён 2/2 в отдельной pinned replay lane; H14-001 исторический |
| Organizer-native parity | NOT CONFIRMED | локальное evidence не заменяет protected organizer validation |
| Submission NPV | NOT AVAILABLE | submission labels и native judge environment не подтверждены |

Текущая ценность проекта — в полном auditable workflow: scenario -> bounded
MAS/search plan -> numerical candidate generation -> trajectory provider ->
TrajectoryValidator -> Official CHDD -> ranked result -> `wells_schedule.inc`.

## Recommended demo sequence

1. Показать `README.md` и [documentation map](documentation-map.md), затем
   выполнить `aios-track2 status` и `aios-track2 artifacts verify`.
2. Запустить Smoke: `phase1-known-stub`, `MAS OFF`, budget `2`, width `2`.
   Это быстрый offline proof, не physical result.
3. В UI выбрать `baseline-real-initial-state-v1`, provider `team_surrogate`,
   `MAS OFF`, seed `42`, profile `Normal`, preset `Recommended Wide-16`,
   budget `256`, width `16`.
4. Показать в результате provider/artifact provenance, baseline/best/delta,
   search diagnostics, top candidates, report, trace и download
   `wells_schedule.inc`.
5. Отдельно открыть current physical evidence и physical verification status.
   Показать R1-W6-RATE195 как текущий incumbent, а H14-001 — только как
   исторический reference. Не показывать physical schedule как predicted
   canonical winner.
6. Завершить просмотром package command и active release-readiness. Это
   показывает handoff path, а не заявляет submission acceptance.

## Canonical predicted evidence

Для canonical scenario: 224 monthly points from `2007-01-01`, 103 wells,
artifact `wellst-v1-ec95df7f7c95`, seed `42`:

| Preset | Budget | Discrete width | Max selected wells | Baseline | Best | Delta | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| Frozen Benchmark / Narrow | 2 | 2 | 1 | 5185.243089 | 5233.225588 | 47.982499 | predicted / provisional |
| Recommended Wide-16 | 256 | 16 | 2 | 5185.243089 | 5235.051104 | 49.808016 | predicted / provisional |
| Evidence Wide-32 | 256 | 32 | 4 | 5185.243089 | 5235.051104 | 49.808016 | predicted / provisional |

The Wide-16 and Wide-32 rows are evidence for an expanded preset. They change
both the discrete candidate cap and the selected-well cap; they do not prove a
causal uplift from width alone and do not promote a global optimizer default.
The Wide-16 winner is well `76`; the result is Official CHDD applied to a
provisional surrogate trajectory, not strict OPM and not submission NPV.

`delta` is `best predicted CHDD - baseline predicted CHDD` for the same
provider, scenario, horizon and Official CHDD implementation. `uplift %` is
that delta divided by the same predicted baseline. It must not be compared to
the H14 percentage below.

## Physical and organizer evidence

The current physical incumbent lane reports:

```text
baseline Official CHDD      = 11773.948156824054 M RUB
R1-W6-RATE195 Official CHDD = 11919.928708790138 M RUB
delta                       = 145.98055196608402 M RUB
uplift                      = 1.2398606654427577%
reproductions               = 2
absolute difference         = 0.0
verification           = PROVISIONAL_STRICT_OPM
organizer-native       = NOT CONFIRMED
```

These values use a local pinned strict-OPM replay of the approved current
incumbent. They use a different trajectory surface and evidence lane from the
predicted surrogate run. The H14 value is not the canonical predicted result,
and the predicted result is not a physical replay.

The `ORGANIZER_REFERENCE` is a labeled external/reference value or baseline;
it is not proof that the local replay matches the organizer-native Model Z
environment. Never call `1.2399%` the current AIOS predicted uplift. The safe
answer is: “R1 is provisional local strict-OPM evidence; the canonical
surrogate screening result is reported separately, H14 is historical, and
organizer-native parity remains open.”

## AIOS-managed period

The canonical optimization/evaluation horizon is 224 monthly control points
starting `2007-01-01` and ending at the scenario boundary `2025-09-01`. The
initial state is an input snapshot at the management start; pre-start history
used to construct that state is not an AIOS-controlled uplift period.

The generated schedule and its report must identify the scenario, horizon,
provider, artifact, seed, budget, search preset, schedule hash and CHDD version.
Do not mix historical campaign rows or pre-start replay evidence into the
canonical AIOS delta.

## Tracker handoff

The intended handoff set is:

- the selected canonical `wells_schedule.inc` from the chosen predicted run;
- its `run_report.json` and `manifest.json`;
- scenario/config identity, seed, budget, search preset and schedule hash;
- baseline predicted CHDD, best predicted CHDD and delta with the
  `PREDICTED_SURROGATE` label;
- the artifact delivery manifest and verification result, when the artifact may
  be referenced by the recipient;
- the release package without weights, unless redistribution permission is
  explicit;
- H14 evidence as a separate `PROVISIONAL_STRICT_OPM` attachment, never as a
  substitute for the canonical predicted schedule.

The package intentionally excludes `.env`, ignored weights, caches and
generated outputs by default. A tracker must not receive `POLZA_API_KEY`.

## Answers to uncomfortable questions

**Why is the current predicted uplift not `+1.2259%`?** Those numbers are from
different lanes. `+1.2259%` is the H14 local strict-OPM incumbent; the canonical
surrogate run is a predicted screening result scored by Official CHDD.

**Is the surrogate high fidelity?** No. The artifact is `provisional_pretrain`;
trajectory validation and provenance pass, but Model Z parity/generalization
are not verified.

**Did MAS cause the H14 improvement?** No such claim is made. H14 is a separate
approved replay lane, and MAS objective benefit is not confirmed.

**Is the schedule submission-ready?** It is a generated supported-subset
schedule with parse-back evidence. Submission readiness requires organizer-native
validation and protected labels that are unavailable locally.

**Why keep the physical result if it is not organizer-native?** It is useful,
reproducible local evidence of the physical replay lane, provided its
`PROVISIONAL_STRICT_OPM` level and limitations remain visible.

## Final recommendation

Treat the project as a strong pre-production candidate for the engineering and
predicted-screening workflow. Treat physical and submission claims as open
external gates. The evaluator should see the complete workflow and the
evidence separation, not one blended uplift number.

## Skeptical self-audit

1. **Сильные стороны:** единый Official CHDD authority, typed MAS boundary,
   deterministic offline path, canonical scenario, artifact hash contract,
   auditable reports/diagnostics и готовый schedule handoff.
2. **Не доказано:** organizer-native Model Z parity, general surrogate
   accuracy, submission NPV и objective benefit MAS.
3. **Внешние blockers:** artifact redistribution, protected organizer labels и
   native high-fidelity validation environment.
4. **Главный риск misinterpretation:** сравнить H14 `+1.2259%` с predicted
   surrogate uplift или принять `Validation Ready: NO` за runtime failure.
5. **Документационный риск:** historical phase files всё ещё существуют;
   evaluator должен начинать с README, docs hub и этого briefing.
6. **Сложность:** система велика из-за сохранённой provenance/evidence истории;
   supported happy path намеренно сведен к Smoke -> Canonical -> Result ->
   Schedule -> H14 boundary.
7. **Итог:** это credible final pre-production candidate, но не честный
   submission-ready claim.
