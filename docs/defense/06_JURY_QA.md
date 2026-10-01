# Judge Q&A — технические ответы

## 1. Где здесь агентная система?

Production Planner и Injection Planner независимо формируют role-scoped typed intents. Coordinator сопоставляет их, фиксирует конфликты и возвращает CoordinatorDecision. SearchPlanCompiler превращает это в bounded executable SearchPlan. После этого rates создаёт numerical optimizer.

---

## 2. Зачем MAS, если optimizer всё равно считает?

Потому что это две разные задачи:
- MAS — planning/search-space problem;
- optimizer — numerical control problem.

MAS позволяет использовать предметный reasoning и operational context, не передавая LLM authority над rates, physics и economics.

---

## 3. Агенты реально взаимодействуют?

Да. Coordinator получает outputs обоих planners, сравнивает scopes/intent и выдаёт typed decision. В runtime сохраняется trace конфликта и compiled SearchPlan.

---

## 4. Какая LLM?

Live transport поддерживает Polza через `PolzaLlmProvider`. При отсутствии ключа система работает с offline typed planners. Numerical pipeline после SearchPlan одинаков.

Не привязывать value architecture к одному конкретному LLM provider.

---

## 5. Почему LLM не выдаёт rate?

Rate — физически опасный authoritative control. Поэтому LLM может сказать «исследовать снижение/повышение в таком scope», а exact rates создаёт bounded optimizer и проверяет ConstraintEngine.

---

## 6. Как локальные решения связаны с глобальным NPV?

Ни один локальный intent не выигрывает автоматически. Он превращается в candidate schedule, строится field trajectory, затем тот же OfficialChddAdapter считает field-level CHDD. Ranking идёт по глобальной экономике.

---

## 7. Surrogate заменяет OPM?

Нет. Surrogate нужен для дешёвого screening большого числа candidates. Physical simulator остаётся отдельным verification lane.

---

## 8. Что за WellST?

Per-well temporal neural surrogate:
- well embedding;
- encoders static/initial/control;
- fusion;
- GRU1;
- set pooling по wells;
- context encoder + gated mixing;
- GRU2;
- linear head на 8 targets.

---

## 9. Какие targets?

WLPR, WOMR, WWIR, BHP, THP, monthly liquid, monthly oil, monthly injection.

---

## 10. Насколько модель точна?

Мы показываем реальные artifact MAE, но не называем их blind-test accuracy. Текущий artifact — `provisional_pretrain`; чистого organizer-native blind evidence нет.

---

## 11. Почему ваш ЧДД ниже classical?

Classical выше примерно на 9%. Наблюдаемое отличие — более fine-grained well-level control и другое spatial allocation ограниченной воды. Наш final candidate был bounded/safety-first, а surrogate имел ограниченную physical fidelity. Мы доказали допустимость schedule, но не исчерпали continuous physical search space.

---

## 12. Значит classical лучше?

На этом конкретном validation case — **по абсолютному ЧДД да**.

AIOS решает более широкий system problem: автоматическая переоптимизация при новых ограничениях, дешёвый screening, audit trail, typed agent planning и reproducible delivery. Не смешиваем system capability с NPV leaderboard.

---

## 13. Почему injector 6 так отличается?

В январе 2007 classical и AIOS распределили water budget по injectors совершенно иначе. Это хорошая иллюстрация spatial allocation. Но мы не утверждаем, что одна well причинно дала весь NPV gap — нужен matched ablation.

---

## 14. Почему нельзя просто дать 600 всем лучшим producers?

Потому что target rate не равен physical response. Ограничения BHP/pressure, productivity, connectivity, water breakthrough и injection support определяют фактический oil/liquid response.

---

## 15. Как учитываются ремонты?

Final constraint profile содержит 16 mandatory [start,end) windows. Repair overlay имеет authority ниже planner/optimizer, то есть arbitrary proposal не может отменить обязательный ремонт.

---

## 16. А compensation 0.85–1.15 — hard constraint?

По кейсу формулировка «преимущественно». В нашей системе это preference/diagnostic, а не выдуманный hard reject. Hard constraints — field caps, pressure/BHP, repairs и т.д.

---

## 17. Как считается экономика?

Preserved organizer implementation через OfficialChddAdapter. Учитываются revenue, deductions, OPEX, active wells/pumps, events, taxes, FCF и annual discounting. LLM и surrogate не имеют собственной альтернативной формулы NPV.

---

## 18. Почему используете Beam Search?

Action space смешанный и огромный. Sparse hierarchical candidate generation позволяет сначала исследовать discrete/region/well changes, bounded search budget ограничивает cost, а top candidates можно затем уточнять continuous method.

---

## 19. Где Differential Evolution?

Это deterministic continuous utility для local refinement; в архитектуре он не отменяет Beam/hierarchical search и не имеет authority над constraints/economics.

---

## 20. Почему не RL/MARL?

На текущем объёме high-fidelity labels MARL повышал риск оптимизации surrogate bias, усложнял credit assignment и reproducibility. Мы вынесли multi-agent часть в bounded planning, а numerical control оставили детерминированным.

---

## 21. Как переносить на другое месторождение?

Переиспользуются:
- domain contracts;
- MAS protocol;
- SearchPlanCompiler;
- optimizer;
- constraints framework;
- provider interface;
- API/UI;
- provenance.

Нужно заменить/переобучить:
- well inventory/features;
- region map;
- initial state;
- surrogate;
- field constraint/economic profile.

---

## 22. Можно ли работать без интернета?

Core — да:
- Docker;
- offline typed MAS;
- local surrogate;
- optimizer;
- constraints;
- local Official CHDD;
- UI/API.

Live external LLM — optional и может быть заменена локальной compatible LLM.

---

## 23. Что гарантирует reproducibility?

Freeze commit, seed, artifact hashes, schedule SHA, pinned simulator image, manifests, parse-back, tests и separation of evidence levels.

---

## 24. Почему локально у вас было 4544.52, а organizer получил 4666.4?

4544.52 — наш pre-submission local strict replay на organizer-converted compatibility lane. 4666.4 — authoritative organizer validation result на их environment. На защите официальным является 4666.4; локальный result используется только как provenance/evidence. Мы не вводили correction factor.

---

## 25. Что сделали бы ещё за неделю?

1. targeted physical labels вокруг surrogate disagreement;
2. explicit train/dev/blind split;
3. continuous top-K refinement;
4. uncertainty/OOD acquisition;
5. classical-seeded search prior;
6. matched well-level ablations;
7. richer per-well explanation.
