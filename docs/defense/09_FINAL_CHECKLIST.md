# Финальный чек-лист перед защитой

## Блокирующие evidence gates

- [ ] Приложить primary organizer validation result table/receipt к 4666.4 / 4678.4 и месту 3.
- [ ] Приложить receipt передачи final packet; local ready_to_upload не является receipt.
- [ ] Пересчитать producer BHP с конверсией: минимум 50 atm = 50.6625 bara; наблюдаемое 50.0 bara требует проверки.
- [ ] Сформировать новый physical constraint report, привязанный к candidate schedule SHA.
- [ ] Подтвердить exact replay CHDD config в manifest.
- [ ] Подтвердить lineage создания CANDIDATE_SAFE; post-freeze search с 0 evaluations lineage не доказывает.
- [ ] Если заявляется production effect AIOS/Classical, получить matching simulator trajectories.

## Перед отправкой тимлиду

- [ ] Начать с TEAMLEAD_HANDOFF.md.
- [ ] Приложить organizer result source или оставить UNVERIFIED.
- [ ] Сверить UI build/labels; local fixes в stash не считать опубликованными на origin/ui.
- [ ] Не показывать R1-W6-RATE195 как final candidate.
- [ ] Не выдавать local 4544.521476075557 за organizer score.
- [ ] Не называть local candidate constraint-qualified до BHP revalidation.
- [ ] Удалить secrets/API keys со скриншотов и записи.

## Презентация

- [ ] 7 слайдов, суммарно не больше 7 минут.
- [ ] На result slide указать organizer validation и приложить receipt.
- [ ] Сказать, что Classical выше по CHDD на этом case.
- [ ] Spread 12.0 vs 38.6 млн трактовать только case-specific.
- [ ] Называть schedule rates setpoints, не production response.
- [ ] Разделять fact / mechanism / hypothesis.
- [ ] Не заявлять global optimum, MAS uplift, blind accuracy, physical superiority, causal well attribution.

## Demo

- [ ] Запустить target Docker/UI build и сверить menu labels.
- [ ] Показать predicted run только как predicted/surrogate result.
- [ ] Не называть обычную optimization Strict OPM replay.
- [ ] Открывать physical evidence только при совпадении candidate/hash.
- [ ] При stale label переключиться на проверенный screenshot/PDF.
- [ ] Проверить video/screenshot fallback заранее.

## Техническая воспроизводимость

- [ ] Freeze SHA: 68fff03c2184c83cee5b165884046e4fd67704dd.
- [ ] Candidate schedule SHA: 7ec93189cdb22c2d4b3731492a4af9c4da60e6a82295bec07a448fc1108a8b9e.
- [ ] Converted base SHA: 23e7379dedf71164e6821401eea4ccbc98184fe1c859cc9390355e1e08d7da6f.
- [ ] OPM Flow 2026.04 и Docker image digest в provenance.
- [ ] Пометить local outputs как ignored/not tracked.
- [ ] Не заявлять hardware requirements/cost без benchmark.
- [ ] Убедиться, что documentation pass не изменил source/UI/results.

## Готовность материалов

- [ ] Прочитать 01_PRESENTATION_7MIN.md вслух и уложиться в 7:00.
- [ ] Перепроверить parser output и dates в 04_CLASSICAL_VS_AIOS.md.
- [ ] Прорепетировать 06_JURY_QA.md.
- [ ] После появления receipt/BHP revalidation обновить 07_PDF_DESCRIPTION_DRAFT.md.
- [ ] Обновлять статусы 08_EVIDENCE_MATRIX.md только по новым источникам.
