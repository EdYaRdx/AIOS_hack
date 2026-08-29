# Подготовка репозитория к релизу

Документ описывает hygiene-аудит первого GitLab version. Он не выполняет
commit, push, tag, изменение remote или history rewrite.

## Текущая рекомендация

- Private team GitLab: условно допустим после подтверждения прав на хранение
  organizer materials.
- Public repository: пока не готов; права на redistribution и private asset
  bootstrap не подтверждены.
- Project version остаётся `0.1.0`.
- Канонический Python source — только `src/aios_track2/`.

## Remote и source tree

Текущая ветка: `main`. HEAD на начало аудита: `d8c9e90`. Ожидаемые remote:
`origin` — GitHub, `gitlab` — GitLab. Они не изменялись и push не выполнялся.

В Git нет tracked `build/lib/aios_track2`, duplicate package tree или
`*.egg-info`. Единственный пакетный каталог — `src/aios_track2`.

## Классификация файлов

| Класс | Содержимое | Решение |
|---|---|---|
| Project-owned | `src/`, `tests/`, `configs/`, `experiments/`, canonical `docs/` | Оставить |
| Organizer runtime | official CHDD и Model Z assets | Оставить только в private use при наличии прав |
| Organizer reference | `docs/organizer/` и supporting files | Не публиковать без разрешения |
| Generated | `build/`, `dist/`, `*.egg-info`, `outputs/`, caches | Игнорировать |
| CHDD generated input/output | extracted tool artifacts | Не хранить в Git, локальные originals не удалять |

## Крупные tracked files

Проверка локальных размеров показала:

| Размер | Файл | Класс |
|---:|---|---|
| 75,258,040 bytes | `external/organizer/model_z/original/extracted/Model_Z/Model_Z_grid.inc` | organizer original |
| 18,414,034 bytes | `external/organizer/model_z/original/archive/Model_Z_final_OPM.zip` | organizer archive |
| 3,159,368 bytes | `external/organizer/model_z/original/extracted/Model_Z/Model_Z_edit.inc` | organizer original |
| 1,589,098 bytes | `external/organizer/model_z/original/extracted/Model_Z/Model_Z_sch.inc` | organizer schedule |

Файлы больше 10 MB есть; больше 50 MB — grid. Git LFS автоматически не
включался и history не переписывалась. Для public/private release стоит
отдельно решить вопрос LFS или artifact storage.

## Hygiene

`.gitignore` и `.dockerignore` исключают `.venv`, caches, `build`, `dist`,
`*.egg-info`, `outputs`, logs и local secrets. В tracked paths нет этих
generated directories, `.env` или credential-named files. Secret scan по
очевидным API-key/private-key/token signatures ничего не нашёл; значения
секретов не выводились.

Diff с `docs/organizer/` и `external/organizer/` пустой: organizer originals не
изменялись. Локальные generated artifacts не входят в commit.

## CI и Docker

`.gitlab-ci.yml` запускает install, pytest, compileall и pip check на Python
3.11. Dockerfile присутствует, но Linux daemon на машине не работал, поэтому
image build/runtime не заявляются проверенными.

## Перед commit/push

Сначала нужно просмотреть uncommitted diff, подтвердить policy organizer assets,
выбрать private/public вариант и только затем выполнить команды из
`docs/release_snapshot.md`. Этот документ не является разрешением на публикацию.
