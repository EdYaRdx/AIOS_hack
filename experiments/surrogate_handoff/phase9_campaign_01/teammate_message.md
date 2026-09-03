# Сообщение surrogate-команде

Ветка `main` обновлена: в ней сохранены campaign evidence и handoff для
следующей surrogate iteration. Текущий artifact — `wellst-v1-ec95df7f7c95`
(WellST-v1, `provisional_pretrain`). Канонический physical baseline локального
strict OPM через Official CHDD: `11773.948156824054`.

Текущая campaign HYP-002...HYP-010 (MAS OFF) закрыта: 6 challengers прошли
strict-OPM replay, 3 остались screening-only, подтверждённых улучшений `0`.
Лучший surrogate screen — HYP-007, но strict OPM дал delta
`-144.44280428709135`. Основной observed failure signal — optimistic injector
STOP/rate и regional injector controls; sample small и correlated.

Начните с [`docs/SURROGATE_TEAM_START_HERE.md`](../../../docs/SURROGATE_TEAM_START_HERE.md).
Машиночитаемый пакет находится в
`experiments/surrogate_handoff/phase9_campaign_01/`. Запросите targeted
strict-OPM data по injector STOP/rate/timing, региональным изменениям и
обоснованным sparse cases. Разделяйте TRAIN, INDEPENDENT ACQUIRED EVALUATION и
PROTECTED BLIND; blind set не трогать.

Ожидается WellST-compatible vNext artifact с manifest, metrics, model/config,
weights, normalization, runtime context, checkpoint/dataset/split/schema hashes,
training commit и split-labelled evaluation. Не добавляйте weights в Git.
После возврата product-команда выполнит Phase 10 compatibility, direct/full
horizon, Official CHDD, hard-negative, API/UI и bounded promotion checks.

Для проверки опубликованного состояния используйте `git rev-parse main` и
сверьте его с `origin/main` и `gitlab/main`; exact final SHA указан в release
отчёте этого изменения. До нового artifact: `WAIT_FOR_NEW_SURROGATE=true`.
