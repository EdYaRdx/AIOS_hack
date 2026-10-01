# Limitations и claims policy

> **Earlier evidence snapshot.** References below to the current R1 registry describe the prior product state, not the final defense candidate. For updated claims and the BHP HOLD, use [the final audit](defense/10_DOCUMENTATION_FINAL_AUDIT.md) and [evidence matrix](defense/08_EVIDENCE_MATRIX.md).

## Что можно утверждать

- Проект предоставляет working offline optimization runtime с
  <code>OptimizationScenario</code>, bounded MAS/SearchPlan boundary, constraints,
  replaceable trajectory providers и Official CHDD.
- Canonical 224-month/103-well scenario воспроизводится на установленном
  <code>team_surrogate</code> artifact в development screening path.
- Current <code>R1-W6-RATE195</code> имеет локальную, дважды воспроизведённую
  <code>PROVISIONAL_STRICT_OPM</code> evidence с Official CHDD; H14-001 сохранён
  только как исторический reference.
- Provider provenance, artifact identity, diagnostics, traces, top candidates и
  generated <code>wells_schedule.inc</code> сохраняются.
- Approved API/UI и fail-closed behavior доступны в offline environment.
- Organizer original и Official CHDD authority сохранены без исправляющих
  коэффициентов.

## Что нельзя утверждать

- Нельзя называть H14 <code>ORGANIZER_NATIVE_VERIFIED</code>.
- Нельзя называть <code>11919.928708790138</code> M RUB submission NPV; historical
  <code>11918.286708230084</code> M RUB также не является submission NPV.
- Нельзя называть predicted surrogate values physical Model Z truth.
- Нельзя утверждать, что MAS улучшает NPV: current manifest marks objective
  benefit unconfirmed.
- Нельзя утверждать perfect surrogate accuracy, generalization или calibrated
  uncertainty.
- Нельзя утверждать parity OPM Flow с unchanged organizer Model Z deck.
- Нельзя скрывать artifact provenance/delivery contract или считать наличие
  weights подтверждением качества модели.
- Нельзя считать historical priors, search width или observed control ranges
  hard physical constraints.

## Verification vocabulary

| Термин | Значение |
|---|---|
| <code>PREDICTED_SURROGATE</code> | Official CHDD на provider-predicted trajectory |
| <code>PROVISIONAL_STRICT_OPM</code> | локальный pinned replay, ограниченный approved lane |
| <code>ORGANIZER_NATIVE_VERIFIED</code> | organizer-native unchanged path подтверждён; сейчас false |
| <code>ORGANIZER_REFERENCE</code> | отдельно подписанная reference/evidence цифра |

## External blockers

1. Unchanged organizer Model Z high-fidelity parity не подтверждена.
2. Protected submission labels и submission NPV недоступны.
3. Team surrogate weights доставляются вне Git и имеют неизвестную
   redistribution license.
4. Strict OPM replay не переоценивает runtime constraints как отдельный
   organizer validation pass.

Любой новый claim должен ссылаться на конкретный machine-readable evidence и
указывать trajectory surface, simulator, start basis, economic authority и
verification level.
