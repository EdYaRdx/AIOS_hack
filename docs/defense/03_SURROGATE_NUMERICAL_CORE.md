# Surrogate и численное ядро — технический файл для защиты

# 1. Зачем surrogate в Track 2

ТЗ Track 2 требует обучаемую модель, которая ускоряет прогнозирование поведения месторождения и участвует в выработке управления, сохраняя возможность финальной проверки полной ГДМ.

Наша схема:

```
many control candidates
→ WellST trajectory screening
→ constraints + Official CHDD
→ top-K
→ expensive physical replay for finalists
```

Surrogate не заменяет high-fidelity simulator.

---

# 2. WellST-v1: реальная архитектура frozen artifact

Artifact:
- `wellst-v1-ec95df7f7c95`
- architecture: `WellST-v1`
- seed: 42
- fidelity: `provisional_pretrain`
- wells: 103

Config:
- static features: 17
- initial features: 8
- control features: 7
- target features: 8
- well embedding: 24
- static hidden: 48
- control hidden: 48
- hidden: 128
- GRU1: 1 layer
- GRU2: 1 layer
- dropout: 0.05
- mixer: `set`
- prediction mode: `absolute`

## Архитектура по коду

```
well id ────────────────> Embedding(24)
static features ────────> MLP(48)
initial state ──────────> MLP(48)
controls(t) ────────────> MLP(48)
                         │
                         └─ concat/fusion MLP → hidden 128
                                              │
                                      GRU1 over time
                                              │
                         set pooling across wells at each t
                                              │
                                      context MLP
                                              │
                           gated mix(context, per-well state)
                                              │
                                      GRU2 over time
                                              │
                                      Linear head
                                              │
                                         8 targets
```

Почему `set` mixer полезен: field context строится симметрично по множеству скважин, а затем возвращается в representation каждой well через gate. Это позволяет модели учитывать не только локальный control, но и состояние фонда.

---

# 3. Inputs

Initial features:
- is_producer
- is_injector
- is_shut
- WLPR
- WOMR
- WWIR
- BHP
- THP

Control features canonical v1:
- target_rate
- role flags
- shut flag
- delta_target_rate
- mode_changed
- time_since_change_months

Static feature count: 17. Конкретная field-specific schema фиксируется artifact hash и runtime context.

---

# 4. Outputs

8 targets:
- WLPR
- WOMR
- WWIR
- BHP
- THP
- monthly_liquid
- monthly_oil
- monthly_injection

Surrogate возвращает project-owned `Trajectory`, а не torch tensors наружу runtime boundary.

---

# 5. Training artifact

Manifest:
- best epoch: 92
- best validation loss: 420.8995
- precision: bf16
- training device: CUDA
- runtime provenance: Python 3.12.10 / Torch 2.9.1+cu128 / RTX 5070
- valid points: 46,350
- scenario_count in metrics: 2

Per-target MAE:
| target | MAE |
|---|---:|
| WLPR | 2.5286 |
| WOMR | 1.4946 |
| WWIR | 7.5842 |
| BHP | 30.8516 |
| THP | 24.0775 |
| monthly_liquid | 33.1840 |
| monthly_oil | 28.5405 |
| monthly_injection | 39.0242 |

Field aggregate MAE:
- injection: 1162.07
- liquid: 928.31
- oil: 553.48

Final cumulative MAE:
- injection: 5864.83
- liquid: 2877.27
- oil: 2122.27

## Важная честная оговорка

Metrics artifact не дают достаточно чистого train/dev/test/blind separation для сильного generalization claim.

Поэтому:
- можно показать реальные MAE;
- нельзя говорить «точность X% на test»;
- нельзя назвать модель high-fidelity truth;
- нельзя утверждать calibrated uncertainty.

---

# 6. Наблюдаемый failure mode surrogate

Из campaign evidence:
- optimism на injector STOP/rate;
- optimism на regional injector counterfactuals;
- несколько predicted-positive challengers после strict OPM оказались physical-negative.

Это хороший инженерный вывод:
> следующий прирост нужен не за счёт ещё более агрессивного optimizer tuning на том же surrogate, а за счёт targeted physical labels именно в областях disagreement.

---

# 7. Numerical optimizer

Production path:
- `HierarchicalCandidateGenerator`
- `BeamSearchOptimizer`
- `DifferentialEvolution` utility
- bounded budgets
- deduplication
- sparse events

Action families:
- STOP
- START
- RATE PLATEAU CHANGE
- regional scale
- producer regional scale
- injector regional scale
- producer→injector conversion

Rate delta profiles:
| Profile | Producer | Injector |
|---|---|---|
| conservative | ±5 | ±5, ±10 |
| normal | ±5, ±10 | ±5, ±10, ±15, ±20 |
| wide | ±5, ±10 | ±5, ±10, ±15, ±20, ±25 |

Historical changes используются только как search priors/order, не как hard physics.

---

# 8. Coverage floor

Если MAS выдал слишком узкий plan, production path старается сохранить представителей:
- STOP;
- RATE DOWN;
- RATE UP.

Это deterministic safety net, который не выбирает winner и не меняет constraints.

---

# 9. Почему мы отказались от MARL как critical path

Аргументы:
- мало high-fidelity labels;
- сложный credit assignment на 103 wells × 224 months;
- policy может переобучиться на surrogate bias;
- reproducibility и causal explanation хуже;
- difficult safety/constraint guarantees.

Выбранный гибрид:
> typed MAS + deterministic numerical search + surrogate screening + physical verification.

---

# 10. Что улучшать

1. Targeted OPM acquisition вокруг injector/control disagreements.
2. Train/dev/acquired-eval/blind split.
3. Reservoir pressure target.
4. Ensemble/OOD diagnostics, но не выдавать disagreement за calibrated uncertainty.
5. Continuous refinement around top-K.
6. Ranking metrics: sign accuracy, Top-K hit rate, rank correlation, regret.
