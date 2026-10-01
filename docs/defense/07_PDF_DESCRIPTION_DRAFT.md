# PDF-описание решения — черновик структуры

Этот файл повторяет структуру, которую просит памятка финалистов, и предназначен как текстовая база для итогового PDF.

# 1. Краткое описание и результат

Команда ROMASHKA_misis_guap_udgu_izhgtu разработала Track 2 AIOS для Model Z. Система сочетает bounded multi-agent planning, детерминированный численный optimizer, neural surrogate WellST-v1, отдельный constraint layer, Official CHDD economics и high-fidelity verification.

Официальная validation:
- OPM Flow: **4666.4 млн ₽**
- tNavigator: **4678.4 млн ₽**
- опубликованное место Track 2: **3**

# 2. Постановка задачи

Объект — Model Z. Runtime inventory 103 wells, 224 monthly management points: 01.01.2007 inclusive — 01.09.2025 exclusive.

Цель — максимизация Official CHDD.

Controls:
- producer/injector rate;
- STOP/START;
- regional changes;
- producer→injector conversion.

Constraints:
- injection ≤ 600 m³/day;
- liquid ≤ 600 m³/day;
- average reservoir pressure ≥ 108 atm;
- producer BHP ≥ 50;
- injector BHP ≤ 300;
- 16 mandatory repairs;
- compensation 0.85–1.15 as preferred 3-month diagnostic.

# 3. Путь к решению

Рассматривались:
- direct high-fidelity search;
- surrogate-assisted optimization;
- MARL-like numerical control;
- bounded MAS + deterministic optimizer.

Direct OPM loop слишком дорог для широкого search. MARL не выбран как critical path из-за малого числа high-fidelity labels, credit assignment и риска surrogate exploitation. Итоговая архитектура оставляет LLM planning-only, а numerical/physical/economic authority — deterministic.

# 4. Архитектура AIOS

```
Scenario
→ ScenarioAnalytics
→ Production Planner + Injection Planner
→ Coordinator
→ SearchPlanCompiler
→ Sparse Hierarchical Optimizer
→ ConstraintEngine
→ WellST TrajectoryProvider
→ TrajectoryValidator
→ TrajectoryConstraintEngine
→ CandidateEvaluator
→ OfficialChddAdapter
→ Ranking
→ ModelZScheduleWriter
→ wells_schedule.inc
```

Physical lane:
`selected schedule → strict OPM Flow → physical constraints → Official CHDD`.

# 5. Agent architecture

Production Planner:
- producer scope;
- directions/actions/priorities;
- no numeric authority.

Injection Planner:
- injector scope;
- water redistribution search intent;
- no numeric authority.

Coordinator:
- merges intents;
- records conflict;
- emits CoordinatorDecision.

SearchPlanCompiler:
- validates role/well/action/horizon/budget;
- generates safe executable SearchPlan.

Live LLM and offline typed planners share the same downstream pipeline.

# 6. Расчётное ядро и surrogate

WellST-v1:
- 103 wells;
- embedding + MLP encoders;
- GRU1;
- set-pooling field context;
- gated mixing;
- GRU2;
- 8-target head.

Inputs: static + initial state + controls.  
Targets: WLPR/WOMR/WWIR/BHP/THP/monthly liquid/oil/injection.

Artifact metrics are reported as development evidence, not blind organizer accuracy.

# 7. Constraints и safety

Два уровня:
1. pre-provider schedule feasibility/repairs;
2. post-provider trajectory constraints.

Unknown data never silently becomes PASS.

Mandatory repairs override planner/optimizer proposals.

# 8. Economics

Единый OfficialChddAdapter uses organizer implementation. Project does not introduce alternative correction factors. Economic decomposition includes revenue, deductions, OPEX, events, taxes, FCF and WACC discounting.

# 9. Сравнение с classical

Official:
- AIOS OPM 4666.4 vs classical 5102.7 (−8.55%);
- AIOS tNav 4678.4 vs classical 5141.3 (−9.00%).

Schedule-level comparison shows:
- classical uses finer continuous well-specific rates;
- AIOS final SAFE uses more bounded/quantized controls;
- spatial injection allocation differs strongly;
- early field injection is closer to cap in classical.

Petroleum interpretation:
- injector value is determined by useful response, not Qinj alone;
- same compensation may produce very different displacement quality;
- redistribution changes pressure field and swept volume;
- therefore allocation across wells matters as much as field total.

Causal contribution of a specific well is not claimed without matched replay.

# 10. Advantages vs classical workflow

Not «better NPV on this case».

Advantages:
- automatic re-optimization when constraints change;
- large candidate screening without thousands of full simulator runs;
- typed agent coordination;
- transparent provenance;
- fail-closed constraints;
- reproducible schedule/economics;
- closed-contour operation.

# 11. Stability and reproducibility

- freeze commit: `68fff03c2184c83cee5b165884046e4fd67704dd`
- final schedule SHA: `7ec93189cdb22c2d4b3731492a4af9c4da60e6a82295bec07a448fc1108a8b9e`
- seed 42 for canonical surrogate
- OPM Flow 2026.04
- Docker
- hashes/manifests
- parser parse-back
- exact schedule-to-evidence binding.

Published simulator spread:
- AIOS 12.0 M RUB;
- classical 38.6 M RUB.

# 12. Масштабируемость

Reusable:
- domain model;
- MAS contracts;
- compiler;
- optimizer;
- constraints;
- provider abstraction;
- economics adapter;
- API/UI;
- provenance.

Field-specific:
- well inventory;
- static features;
- regions;
- initial state;
- training data;
- surrogate artifact;
- constraints/economics.

# 13. Closed contour

Core works locally via Docker. External Polza is optional; offline typed planners preserve the workflow. A local compatible LLM can replace external live transport.

# 14. Limitations

- surrogate provisional;
- no strong blind generalization claim;
- MAS objective uplift not proven in matched A/B;
- classical NPV higher on validation;
- continuous physical search was not exhausted;
- per-well causal NPV attribution requires matched ablation.

# 15. Roadmap

- targeted active learning;
- better splits/blind set;
- uncertainty/OOD;
- pressure-aware surrogate;
- continuous local refinement;
- classical-seeded exploration;
- per-well counterfactual replay.

# 16. Conclusion

AIOS demonstrates a controllable architecture in which LLM planning, numerical optimization, physical approximation, constraints, economics and high-fidelity verification have separate authority boundaries. The validation gap to classical identifies concrete technical work—surrogate fidelity and continuous spatial optimization—while the end-to-end system already provides reproducible automated delivery of `wells_schedule.inc`.
