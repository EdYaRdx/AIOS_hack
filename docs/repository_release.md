# Подготовка репозитория к релизу

Документ описывает release hygiene для pre-surrogate snapshot. Он не выполняет
commit, tag, push, remote changes или history rewrite.

## Текущее состояние

- Ветка: `main`.
- Канонический редактируемый Python source: только `src/aios_track2/`.
- `build/`, `dist/`, `*.egg-info/`, `.venv/`, caches, logs и `outputs/` —
  generated/local artifacts.
- Organizer originals в `docs/organizer/` и `external/organizer/` сохранены и
  в этом pass не изменяются.
- Текущий release snapshot: `docs/release_snapshot.md`.
- Commit: pending release commit.

## Классификация содержимого

| Класс | Содержимое | Правило |
|---|---|---|
| Project-owned canonical | `src/`, `tests/`, `configs/`, `experiments/`, корневые `docs/` | Можно version и review как код проекта |
| Accepted decision history | `docs/decisions/` | Не переписывать смысл ADR; изменения архитектуры только через superseding ADR |
| Internal/archive | `docs/internal/**` | Research/review/prompts, non-canonical, история сохраняется |
| Generated/noise | `build/`, `dist/`, caches, logs, `outputs/` | Не staging и не commit |
| Organizer reference/originals | `docs/organizer/`, `external/organizer/` | Не редактировать; publication policy требует отдельного решения |

В Git не обнаружен tracked `build/lib/aios_track2` или duplicate package tree.

## Security

`.env` и `.env.*` игнорируются, кроме trackable `.env.example`. Реальный
`POLZA_API_KEY` не должен попадать в tracked files, docs, tests, logs, reports,
frontend или artifacts. Диагностика ключа ограничивается `configured: yes/no`.

Перед staging повторно проверяются `git check-ignore .env`, tracked paths и
sanitized secret scan. При обнаружении реального секрета staging прекращается.

## Organizer assets и размеры

Организаторские files остаются immutable. В repository присутствуют крупные
tracked assets, включая Model Z grid около 75 MB и архив около 18 MB. Git LFS
автоматически не включается; для public release нужно отдельно решить policy
прав, размера и способа хранения. Этот документ не является разрешением на
публикацию organizer materials.

## CI и Docker

`.gitlab-ci.yml` выполняет install, pytest, compileall и pip check на Python
3.11. `Dockerfile` запускает FastAPI UI на `0.0.0.0:8000`; Docker image build
не входит в локально verified results, если Linux daemon недоступен.

## Validation evidence

- `python -m pytest -q`: 88 passed;
- `python -m compileall -q src tests experiments`: passed;
- `python -m pip check`: No broken requirements found;
- `git diff --check`: passed;
- `aios-track2 status`: exit code 0;
- live Phase 4C acceptance: smoke PASS, planner/coordinator and MAS E2E
  evidence описаны в `docs/llm_runtime.md` и `docs/release_snapshot.md`.

## Remotes

Проверены два remote: `origin` для GitHub
(`https://github.com/EdYaRdx/AIOS_hack.git`) и `gitlab` для GitLab
(`git@hackathon-aios.gitlab.yandexcloud.net:anishchenko/romashka_misis_guap_udgu_izhgtu.git`).
Upstream текущей ветки `main` — `gitlab/main`. Remote configuration не
изменялась.

## Перед commit/push

1. Просмотреть `git diff` и staged diff.
2. Убедиться, что `.env`, secrets, caches, generated outputs и неожиданные
   binaries отсутствуют в staging.
3. Отдельно подтвердить organizer asset publication policy.
4. Выполнить commit и push только после human review.

Предлагаемые команды приведены в `docs/release_snapshot.md` и финальном отчёте
freeze-проверки; автоматически они не выполняются.
