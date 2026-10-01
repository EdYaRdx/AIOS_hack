# Матрица требований и evidence

COMPLETE означает, что требование содержательно раскрыто, а не что все внешние receipts или physical gates закрыты.

| Требование | Документ → раздел | Статус | Evidence / caveat |
|---|---|---|---|
| Формальная задача, horizon, controls | Dossier §4; PDF draft «Формальная задача» | COMPLETE | Case profile, 103 wells / 224 месяца |
| Objective CHDD | Dossier §4, §10 | COMPLETE | OfficialChddAdapter и сохранённый organizer code |
| Organizer result и место | README; Dossier §3; slide 1 | UNVERIFIED | Числа переданы как published; primary result receipt не найден |
| AIOS architecture/pipeline | Dossier §5; slide 3 | COMPLETE | Frozen source/runtime |
| MAS roles и typed contracts | Dossier §6; 02 | COMPLETE | mas/live.py/contracts |
| Coordination, conflicts, fallback | 02; Dossier §6 | PARTIAL | Scope path checked; trace fields не равны universal veto |
| Граница LLM и final rates | 02; Dossier §6–7 | COMPLETE | Intent contracts не содержат final rates |
| Live/offline mode | 02; Dossier §6; PDF | COMPLETE | OfflineTypedMasRunner; live Polza; exception fallback отдельно |
| SearchPlanCompiler | Dossier §7; 02 | COMPLETE | Validation и typed SearchPlan |
| Production optimizer/action space | Dossier §7; 03 | COMPLETE | BeamSearch primary; DifferentialEvolution utility |
| Saved search budget/lineage | Dossier §7; 02; 03 | PARTIAL | budget 16, 15 challengers, 0 surrogate/CHDD calls; lineage неизвестна |
| Surrogate architecture/config | 03; Dossier §8; slide 5 | COMPLETE | Canonical artifact и forward path |
| Training provenance/metrics | 03; Dossier §8 | PARTIAL | Manifest metrics есть; нет split manifest/blind metrics; units caveat |
| Simulator error/spread | README; Dossier §3; 04 | PARTIAL | Арифметика из supplied values; первичный result source не приложен |
| Constraints/repair windows | Dossier §4, §9; 03 | PARTIAL | Case constraints описаны; final BHP unit discrepancy unresolved |
| Compensation semantics | Dossier §4; slide 2 | COMPLETE | 0.85–1.15 preference/diagnostic |
| Official economics assumptions | Dossier §10; 07 | PARTIAL | Defaults в source; exact replay config не привязан к manifest |
| Strict OPM candidate replay | README; Dossier §11, §16 | PARTIAL | Local ignored evidence есть; BHP/receipt unresolved |
| Classical CHDD comparison | 04; Dossier §3, §12 | PARTIAL | Reported values ждут primary table; schedule snapshots separately parsed |
| Well 6 / schedule explanation | 04; slide 6 | PARTIAL | Setpoints only, не trajectory или causal attribution |
| Petroleum mechanism | 04; Dossier §14; 07 | PARTIAL | General mechanism; candidate causality требует replay |
| Production/injection effect | 04; Dossier §12, §14 | PARTIAL | Setpoints доступны; common physical trajectories отсутствуют |
| Advantages vs Classical | Dossier §15; 07 | PARTIAL | Архитектурные свойства, не economic superiority |
| Reproducibility/hashes/versions | Dossier §11, §16; slide 7 | PARTIAL | Local hashes/version/runtime; hardware/config/receipt gaps |
| Scalability/transfer | Dossier §17; 07 | PARTIAL | Reusable abstractions; transfer not validated |
| Closed contour | Dossier §18; 02; 06 | COMPLETE | Offline typed MAS path; local LLM — untested possibility |
| UI demo route/state | 05; Dossier §19 | PARTIAL | Remote ui stale versus uncommitted local review fixes |
| Runtime/hardware/cost | Dossier §11; 06 | PARTIAL | OPM container time/training GPU; no final host/cycle cost |
| Sources/literature | Dossier §25; 07 | PARTIAL | Internal sources/OPM manual; organizer result citation pending |
| Final packet upload receipt | README; Dossier §11 | UNVERIFIED | Local packet says ready_to_upload; receipt absent |

## Cross-document identity

- Organizer validation: AIOS 4666.4 / 4678.4; Classical 5102.7 / 5141.3 млн руб.
- Local final pre-submission CANDIDATE_SAFE: 4544.521476075557 млн руб.; producer BHP status HOLD.
- Historical R1-W6-RATE195: 11919.928708790138 vs baseline 11773.948156824054; uplift 1.2398606654427577% ≈1.24%; never submission NPV.
- Candidate schedule SHA-256: 7ec93189cdb22c2d4b3731492a4af9c4da60e6a82295bec07a448fc1108a8b9e.
- BHP comparison: 50.0 bara observed vs 50 atm = 50.6625 bara required; resolve before PASS claim.

## Иерархия источников

Organizer requirements/results → frozen code → final machine evidence → artifact manifests/metrics → internal docs → analysis. Missing evidence is UNVERIFIED; petroleum interpretation remains mechanism/hypothesis, not candidate causal proof.
