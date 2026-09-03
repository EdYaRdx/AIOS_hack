# Автономная NPV-кампания

## Objective

Подготовлена инфраструктура для воспроизводимых циклов поиска на реальном
начальном состоянии Model Z и последующего подтверждения кандидатов через
неизменённый strict OPM. Длинный поиск, tuning и финальная blind-оценка в этой
фазе не запускались.

Иерархия цели:

1. Ни одного известного нарушения hard constraints.
2. Максимизация Official CHDD, подтверждённого strict OPM.
3. Surrogate-predicted Official CHDD как сигнал для отбора Top-K.
4. Эффективность поиска как третичный критерий.

Raw neural score и прямой learned NPV не являются целью. MAS в стартовых
численных циклах выключен; позднее его можно вводить только как абляцию.

## Truth hierarchy

`OfficialChddAdapter` остаётся экономическим источником истины. Кандидат
сначала проходит `ConstraintEngine`, `TrajectoryValidator` и surrogate либо
иной `TrajectoryProvider`; только replay через unchanged strict OPM с
Official CHDD может дать strict-OPM подтверждение. Текущий OPM lane имеет
статус `provisional_strict_opm`: parity с organizer WOMR/WOMT и
`verified_high_fidelity` не заявляются.

## Current baseline

Канонический конфиг: `experiments/campaign/configs/baseline_real_initial_state_v1.json`.
Он использует MAS OFF, `team_surrogate`, artifact
`wellst-v1-ec95df7f7c95`, seed 42, профиль `normal` и малый бюджет 2 как
воспроизводимую контрольную точку, а не как результат tuning. Выполненный
baseline дал: baseline `5185.243089`, best `5233.225588`, delta
`+47.982499` (`+0.925366%`), runtime `15062.82 ms`; trajectory и parse-back
прошли `23072/23072`. Результат записан в `state.json`, `incumbents.json`,
`ledger.jsonl` и `records/` командой `campaign-record`.

## Current surrogate incumbent

Текущий surrogate incumbent — `BASELINE_REAL_INITIAL_STATE_V1`: baseline
`5185.243089`, лучший прогноз `5233.225588`, delta `+47.982499`. Он получен
из product run через `campaign-record`, использует artifact
`wellst-v1-ec95df7f7c95`, initial-state hash
`3e6670d81cc99b36951f9e9244dd2f09d79badac9f3c77bed5b110c2157173ba` и не
является strict-OPM подтверждением. Для materialized `wells_schedule.inc`
сохранён SHA256 `c12d817f712c23e49a3e29b8ad9d86eb54b76df595fc170926cdb1f21c6ebf16`;
логический runtime hash — `cd39238ad434c4bf62bf27a363f4099028260eeb58d2de3ef120aefaefba8bbd`.

## Current strict-OPM incumbent

В registry сохранён `n0015` с CHDD `1646.526837`, baseline `1640.425997` и
uplift `+0.371906%` как `imported_upstream_evidence`. Это companion evidence,
а не локально выполненный replay. Два отрицательных replay (`n0007`, `n0017`)
сохранены рядом и не удаляются при новых циклах.

## Initial state

`experiments/campaign/initial_state/initial_state_2007-01-01.csv` содержит
ровно 103 строки в порядке artifact. Источник: full-history strict OPM
pre-start snapshot с anchor `2006-12-01`; дата управления `2007-01-01`.
`womr` является flow-weighted proxy из OPM WOPR и не объявляется
organizer-native mass output. CSV, единицы, feature order, режимы и SHA-256
проверяются loader-ом до создания `FieldState`. Blind snapshot не использован.

## Active hypothesis

`HYP-001` зарезервирован для первого будущего контролируемого изменения.
Каждый цикл обязан зафиксировать `CONTROL`, `CHANGE`, `SURROGATE RESULT`,
`OPM RESULT`, `VERDICT` (`KEEP`, `REJECT`, `INCONCLUSIVE` или `BLOCKED`).
Нельзя менять одновременно optimizer, profile, deltas, prompts и budget.

## Completed hypothesis cycles

В Phase 8 циклы tuning не выполнялись. Imported top-K evidence не считается
локальным hypothesis cycle.

## Rejected approaches

Перенос surrogate-only результата в strict incumbent запрещён. Неисполняемый
strict OPM runner не заменяется synthetic physics или guessed CHDD. Blind
split защищён и не применяется для выбора модели, бюджета, prompt или
surrogate.

## Known surrogate failure modes

- surrogate остаётся provisional и не заменяет strict OPM;
- `womr/womt` parity с organizer не закрыта;
- predicted ranking может расходиться со strict-OPM ranking;
- отсутствие внешнего OPM runner оставляет подтверждение кандидата в статусе
  `BLOCKED`.

## Current blockers

- В текущем checkout не настроена команда strict OPM runner, поэтому
  `STRICT_OPM_BASELINE_READY=false`.
- Нет `verified_high_fidelity` и organizer-native WOMR/WOMT parity.
- Дополнительный малый MAS ON acceptance в текущем запуске остановился на
  `production_planner`: ответ Polza не прошёл локальную structured-output
  validation после repair. Это не блокирует старт численной кампании с
  MAS OFF и не является surrogate/OPM результатом.
- Длинная автономная кампания намеренно не начата.

## Resume instructions

Команды выполняются из корня проекта. На чистом `main` будущему оператору
следует создать локальную ветку `codex-npv-campaign`; push, force-push,
rebase `main`, destructive reset и удаление evidence запрещены.

```powershell
# подготовить/проверить baseline-сценарий
python -m aios_track2.cli optimize --scenario experiments/campaign/configs/baseline_real_initial_state_v1.json

# записать фактический report без ручного редактирования результатов
aios-track2 campaign-record --run-report outputs/campaign/baseline_real_initial_state_v1/<run_id>/run_report.json --experiment-id BASELINE_REAL_INITIAL_STATE_V1 --cycle 0 --hypothesis-id CONTROL --verdict KEEP --set-baseline

# посмотреть state, incumbent и журнал
Get-Content experiments/campaign/state.json
Get-Content experiments/campaign/incumbents.json
Get-Content experiments/campaign/ledger.jsonl

# запустить встроенный pinned upstream strict-OPM pipeline
aios-track2 replay-opm --schedule outputs/campaign/baseline_real_initial_state_v1/<run_id>/wells_schedule.inc --output experiments/campaign/replays/<candidate>.json

# записать фактический replay в append-only ledger
aios-track2 campaign-record-replay --replay-record experiments/campaign/replays/<candidate>.json --experiment-id HYP-001-OPM --cycle 1 --verdict KEEP

# регрессии и пакет
python -m pytest -q
python -m compileall -q src tests experiments
python -m pip check
aios-track2 package --output outputs/submission.zip
```

`replay-opm` по умолчанию использует встроенный pinned upstream pipeline. Legacy
external runner доступен только через `--pipeline external` и принимает шаблон
через `--runner-command` или `AIOS_STRICT_OPM_COMMAND`; шаблон обязан содержать
`{schedule}` и `{result}`. Проект не реализует simulator physics и не извлекает
CHDD из stdout.

## Resource tiers

`experiments/campaign/configs/resource_tiers.json` фиксирует smoke,
exploration, confirmation и large-final. Это budget tiers с фактическими
параметрами текущего optimizer, не утверждения о лучшем NPV. Ни один tier,
кроме разрешённого baseline/smoke, не запускался в Phase 8.

## Evidence layout

- `experiments/campaign/ledger.jsonl` — append-only machine ledger;
- `experiments/campaign/state.json` — компактное resumable состояние;
- `experiments/campaign/incumbents.json` — раздельные surrogate/strict OPM incumbents;
- `experiments/campaign/promotions/` — Top-K promotion records;
- `experiments/campaign/replays/` — неизменяемые replay records;
- `experiments/campaign/evidence/` — sanitized split и imported evidence;
- `outputs/` — generated run outputs, игнорируются Git.

Все эти форматы запрещают секретные поля и значения `POLZA_API_KEY`/
`Authorization`. Blind остаётся `PROTECTED`.

## Phase 8.6: local strict-OPM baseline

Интеграция `aios-track2 replay-opm` теперь использует pinned upstream
compatibility/export/score modules и digest-pinned OPM Flow. Полный local
baseline `BASELINE_REAL_INITIAL_STATE_V1` успешно выполнен на 103 wells и 224
месячных интервалах: Official CHDD `11773.948156824054`, Flow runtime
`832.503 s`, end-to-end runtime `863.395 s`.

Replay record: `experiments/campaign/replays/baseline_local_strict_opm.json`.
Upstream commit, source/deck/replay hashes, transform metadata, image digest и
label hashes сохранены в record. Exact schedule для imported `n0015` в checkout
не найден, поэтому parity и high-fidelity readiness остаются `false`.

Подробный pipeline contract: [strict_opm_replay.md](strict_opm_replay.md).
## GOAL MODE START HERE

Этот раздел является handoff для будущего автономного запуска. Сначала прочитайте
`experiments/campaign/state.json`, затем проверьте `incumbents.json` и последний
replay в `ledger.jsonl`. Текущий строгий incumbent — `STRICT_OPM_INCUMBENT_V0`;
импортированный `n0015` не является локальной истиной.

1. Проверьте текущий strict-OPM incumbent, его schedule hash, initial-state hash,
   fidelity и unresolved constraints.
2. Начинайте с MAS OFF и формулируйте одну контролируемую гипотезу за цикл.
3. Используйте surrogate только для широкого поиска и отбора diversified Top-K.
4. Выбирайте ограниченное число кандидатов для `replay-opm`.
5. Сравнивайте только локальный Official CHDD strict-OPM с incumbent.
6. При положительном результате и отсутствии новых нарушений известных hard
   constraints выполняйте `KEEP`; иначе `REJECT` или `INCONCLUSIVE`.
7. Для каждого цикла append-те CONTROL, CHANGE, surrogate result, OPM result и
   verdict в campaign ledger.
8. После каждого цикла сохраняйте state и локальный checkpoint, затем продолжайте
   только при наличии evidence-based улучшения; plateau фиксируйте явно.

`LONG_RUN_CAMPAIGN_READY` означает готовность feedback loop, а не verified HF,
organizer parity или submission readiness. `max_injection_rate` остаётся
`UNKNOWN` и не превращается в guessed hard constraint.

## Phase 8.7: campaign gates unlocked

Локальный strict-OPM replay зарегистрирован как `STRICT_OPM_INCUMBENT_V0`:
Official CHDD `11773.948156824054`, replay schedule SHA256
`013A37DEB58409E7D1EEF09DEE90E16FF2242702D212DE40148A9FBB7A34AAC7`, fidelity
`provisional_strict_opm`. Surrogate incumbent `BASELINE_REAL_INITIAL_STATE_V1`
имел прогноз `5185.243089 -> 5233.225588`, delta `+47.982499` и materialized
product schedule SHA256 `c12d817f712c23e49a3e29b8ad9d86eb54b76df595fc170926cdb1f21c6ebf16`.

Этот exact schedule повторно прошёл локальный strict-OPM replay как
`SURROGATE_INCUMBENT_OPM_PHASE87`: CHDD `11773.948156824054`, delta `0.0`,
uplift `0.0%`, runtime `864.423 s`. Кандидат отклонён как равный incumbent;
surrogate-to-OPM promotion/rejection loop зафиксирован в ledger и state.
Known-case parity остаётся optional reproducibility evidence: exact local `n0015`
schedule отсутствует, поэтому `STRICT_OPM_KNOWN_CASE_PARITY=false`.

```text
STRICT_OPM_EXECUTABLE = true
STRICT_OPM_BASELINE_READY = true
STRICT_OPM_INCUMBENT_READY = true
SURROGATE_INCUMBENT_LOCAL_OPM_REPLAYED = true
SURROGATE_TO_OPM_PROMOTION_LOOP_VERIFIED = true
STRICT_OPM_KNOWN_CASE_PARITY = false
KNOWN_CASE_PARITY_REQUIRED_FOR_CAMPAIGN = false
LONG_RUN_CAMPAIGN_READY = true
HIGH_FIDELITY_MODEL_Z_VERIFIED = false
ORGANIZER_PARITY_VERIFIED = false
SUBMISSION_READY = false
```

## Current autonomous campaign snapshot

The campaign resumed on `codex-npv-campaign` from checkpoint `55fd643`.
All cycles below use MAS OFF, the same 224-month horizon, seed `42`, the
reconciled initial-state artifact `wellst-v1-ec95df7f7c95`, and the same
provisional strict-OPM pipeline. Surrogate values are screening evidence only;
strict OPM plus Official CHDD controls promotion.

| Hypothesis | Search change | Surrogate delta | Strict OPM CHDD | Strict delta | Verdict |
| --- | --- | ---: | ---: | ---: | --- |
| HYP-002 | Broad sparse search; top candidate stopped injector `76` | `+49.8080` | `11550.2173` | `-223.7309` | REJECT |
| HYP-003 | Rate refinement on injectors `13`, `65` | `+2.5597` | `11755.7184` | `-18.2298` | REJECT |
| HYP-004 | Rate refinement on producers `63`, `66` | `0.0000` | not replayed; baseline selected | `0.0000` | REJECT |
| HYP-005 | Rate refinement on injectors `53`, `8` | `0.0000` | not replayed; baseline selected | `0.0000` | REJECT |
| HYP-006 | Producer regional scale `0.9` over `field` | `+7.5825` | `11686.5822` | `-87.3659` | REJECT |
| HYP-007 | Full-horizon STOP screen; selected injector `65` | `+47.2774` | `11629.5054` | `-144.4428` | REJECT |
| HYP-008 | Producer STOP screen on `3`, `63`, `66`, `90` | `0.0000` | not replayed; baseline selected | `0.0000` | REJECT |
| HYP-009 | Injector `65` STOP from `2012-01-01` for 60 months | `+9.0900` | `11754.3776` | `-19.5705` | REJECT |
| HYP-010 | Injector regional scale `0.9` over `field` | `+29.0650` | `11450.7736` | `-323.1745` | REJECT |

The strict-OPM incumbent remains `STRICT_OPM_INCUMBENT_V0` with Official CHDD
`11773.948156824054` and replay schedule hash
`013A37DEB58409E7D1EEF09DEE90E16FF2242702D212DE40148A9FBB7A34AAC7`.
The durable registry's current surrogate pointer is HYP-010 (`5262.2906238074675`
predicted NPV), and has not been promoted. The best observed surrogate score
was HYP-007 (`5280.50295254361` predicted NPV); it also failed strict OPM
confirmation. The repeated pattern is a surrogate ranking failure on injector
shutdown/rate neighborhoods, not an OPM execution failure:
the replayed candidates completed with valid local strict-OPM evidence but all
scored below the incumbent.

The campaign plateau is established for the current provisional surrogate and
implemented local search families after HYP-010: six promoted surrogate
candidates completed strict OPM replay without improving the incumbent, while
four additional independent controls selected the baseline or produced zero
surrogate delta. This is a search/surrogate-quality plateau, not a claim of
physical optimum or organizer parity. Do not start another autonomous cycle
without a new evidence-backed search or surrogate-quality hypothesis.

No high-fidelity Model Z, organizer parity, or submission claim is implied by
these local results. The unresolved `max_injection_rate` constraint remains
UNKNOWN.

## Phase 9A: campaign closeout and surrogate handoff

The current NPV campaign is closed. No further search tuning is recommended
against the current surrogate. The next critical path is error-driven
surrogate/data iteration using the machine-readable package at
`experiments/surrogate_handoff/phase9_campaign_01/`.

The strict baseline remains the economic incumbent at Official CHDD
`11773.948156824054`. HYP-007 remains the best observed surrogate screen
(`5280.50295254361` predicted CHDD), while the durable registry pointer remains
HYP-010 because the registry records the latest screening KEEP; neither is a
promotion. Six challengers were replayed by strict OPM and all were rejected
below the baseline. HYP-004, HYP-005, and HYP-008 were screening-only and are
labelled `UNKNOWN_NOT_REPLAYED`, not false positives.

The semantic audit found that HYP-004, HYP-005, and HYP-008 have product-level
schedule signatures equivalent to the baseline. The six replayed challengers
remain distinct from the strict baseline after OPM materialization; no
same-date overwrite was observed in the supported parser subset. HYP-002 also
contains a documented baseline-source mismatch: its replay comparison changes
well `6` as well as the intended well `76`, because the screening source and
canonical strict baseline disagree on the initial state of well `6`.

The handoff package preserves provenance, candidate schedules and hashes,
strict replay labels, observed versus hypothesized failure modes, semantic
collapse results, a conservative split proposal, a targeted data request, and
the next-artifact acceptance contract. The protected blind set was untouched.
The current surrogate artifact remains provisional and is not automatically
promoted. These results do not establish a physical optimum, high-fidelity
Model Z verification, organizer parity, or submission readiness.
