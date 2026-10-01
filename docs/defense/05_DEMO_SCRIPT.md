# Demo script и соответствие UI

## Перед показом

Проверенная UI branch ui имеет маршруты: **Обзор**, **Оптимизация**, **Запуски**, **Физическая верификация**, **Настройка**, **Техническое**. Remote ui commit содержит старые labels/ссылки на R1/current physical incumbent. Исправления local UI review сохранены в незакоммиченном stash, но не попали в origin/ui. UI branch и stash этим документационным проходом не менялись.

1. Сверьте labels с build, который реально открыт.
2. Если отображается R1-W6-RATE195 или «current physical incumbent», называйте это historical/reference, не CANDIDATE_SAFE.
3. Не обещайте кнопку physical download, пока она не видна и не протестирована именно в демонстрируемом build.
4. Не выдавайте обычный Optimization run за Strict OPM replay.
5. Спрячьте API keys и secrets; подготовьте screenshots/video fallback.

## Безопасный 5-минутный маршрут

### 1. Обзор
Покажите только то, что реально присутствует в целевом build. Разделите organizer validation, local replay и historical campaign. Если result receipt не приложен, укажите, что validation numbers переданы командой.

### 2. Оптимизация
Покажите параметры и MAS/numerical pipeline. Скажите: «Обычный запуск создаёт predicted/surrogate result; это не Strict OPM replay». Не обещайте, что predicted CHDD равен physical CHDD. При наличии старого incumbent назовите его источник и candidate identity; иначе пропустите block.

### 3. Запуски
Откройте конкретный run ID, покажите mode, budgets, calls и статус. Отдельный post-freeze run имел 0 surrogate и 0 CHDD evaluations; не представляйте его как scored candidate или provenance CANDIDATE_SAFE.

### 4. Физическая верификация
Показывайте evidence только при совпадении schedule SHA. Сообщите о producer BHP discrepancy: observed minimum 50.0 bara при требовании 50 atm = 50.6625 bara. До unit-aware revalidation не говорите PASS.

### 5. Техническое
При необходимости покажите OPM version, Docker/image и hashes. Hardware/performance claims требуют реального benchmark.

## Нельзя делать

- Называть optimizer output physical incumbent или Strict OPM replay.
- Показывать historical R1 schedule как CANDIDATE_SAFE.
- Выводить local CHDD 4544.521476075557 как organizer score.
- Заявлять all final gates passed при unit mismatch.
- Утверждать, что organizer получил final packet без receipt.
- Кликать/обещать ссылку, существование которой не проверено в target build.

## Если UI расходится с текстом

Остановите walkthrough на этом экране: «Этот UI build пока показывает старую подпись; для технического утверждения опираемся на подтверждённый code/evidence». Перейдите к проверенному screenshot/PDF. UI label не является authority для physics, CHDD или candidate identity.

## Короткий narration

«Агенты формируют bounded intent. Numerical optimizer строит candidate controls; WellST даёт screening trajectory; Official CHDD считает экономику. Отдельный Strict OPM replay проверяет физический сценарий. Эти поверхности не взаимозаменяемы. Local final candidate связан hash-ом с replay, однако producer BHP требует корректной unit-aware проверки».
