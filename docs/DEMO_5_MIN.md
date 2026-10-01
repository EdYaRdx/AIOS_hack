# Demo на 5 минут

> **Предыдущий UI/demo snapshot.** Этот сценарий показывает прежний app registry R1-W6-RATE195 и не является маршрутом защиты для CANDIDATE_SAFE. Для финальной защиты используйте [docs/defense/05_DEMO_SCRIPT.md](defense/05_DEMO_SCRIPT.md); не переносите старые incumbent/result labels в final презентацию.

Цель demo — показать управляемый поиск и честное разделение predicted и physical
evidence. Не запускать Strict OPM во время короткого показа.

## 00:00–00:45 · Контекст

Открыть Overview и сказать: canonical scope — 103 wells и 224 months; predicted
surrogate нужен для screening, current physical incumbent живёт в отдельной
Strict OPM lane. Organizer-native parity и submission NPV не подтверждены.

## 00:45–01:30 · Smoke

Открыть Run, выбрать Smoke (`phase1-known-stub`), `known_stub`, MAS OFF, seed 42,
budget 2, width 2 и запустить. Показать, что UI создаёт report, diagnostics и
schedule, а provider не выдаётся за Model Z physics.

## 01:30–03:15 · Canonical predicted run

Выбрать `baseline-real-initial-state-v1`, `team_surrogate`, MAS OFF, seed 42,
Normal, budget 256, `Recommended Wide-16`. Перед запуском показать inspector:
103 wells, 224/224 months, initial state `2007-01-01`, artifact
`wellst-v1-ec95df7f7c95`.

После завершения показать примерно:

```text
baseline Predicted CHDD = 5185.243089
best     Predicted CHDD = 5235.051104
delta    Predicted CHDD = 49.808016
```

Показать accounting: requested/effective budget, discrete width, raw/unique/
admitted candidates, challenger/baseline evaluations, surrogate/CHDD calls,
beam/iterations и `budget_exhausted`.

## 03:15–04:00 · MAS trace

Переключить MAS ON только для демонстрации trace и provider provenance. Объяснить,
что agents form advisory search intent; numerical optimizer и constraints остаются
authority. Не заявлять, что MAS улучшил экономику.

## 04:00–04:40 · Physical evidence

Открыть Physical Verification. Показать current `R1-W6-RATE195`, well 6 injector,
RATE 195, control window, schedule hash, CHDD, delta, uplift, 2/2 replay,
absolute diff и `PROVISIONAL_STRICT_OPM`. H14-001 назвать только историческим
reference. Если replay capability blocked, сказать: «недоступно окружение
проверки», а не «кандидат провален».

## 04:40–05:00 · Handoff

Скачать `wells_schedule.inc`, открыть run report/trace и показать requirements
matrix. Закончить формулировкой: «Это auditable provisional workflow; submission
gate зависит от organizer-native validation и protected labels».
