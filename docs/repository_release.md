# Подготовка repository к release

Документ описывает release hygiene. Он не выполняет commit, tag, push,
изменение remote или history rewrite.

## Классификация содержимого

| Класс | Пути | Правило |
|---|---|---|
| Project-owned | `src/`, `tests/`, `configs/`, `experiments/`, корневые `docs/` | Можно review и version control |
| Accepted decisions | `docs/decisions/` | Не менять смысл; архитектурные изменения через superseding ADR |
| Internal archive | `docs/internal/**` | Research/review/prompts, исторические evidence |
| Generated/local | `build/`, `dist/`, `*.egg-info/`, `.venv/`, caches, `outputs/`, `artifacts/` | Не staging и не commit |
| Organizer originals | `external/organizer/` | Не редактировать и не публиковать без отдельной policy |

Единственный редактируемый Python source — `src/aios_track2/`. Tracked
`build/lib/aios_track2` отсутствует.

## Security

`.env` и `.env.*` игнорируются, кроме trackable `.env.example`. Реальный
`POLZA_API_KEY` не должен попадать в tracked files, docs, tests, logs, reports,
frontend или artifacts. Диагностика ключа ограничивается `yes/no`.

Artifact ZIP, `model_state_dict.pt`, generated runs и temporary upstream clone
не входят в release.

## Organizer assets

Organizer files immutable. В repository есть крупные reference assets, включая
Model Z grid и архив CHDD. Git LFS и publication policy не включались
автоматически; права и способ хранения требуют отдельного решения.

## CI и Docker

`.gitlab-ci.yml` выполняет install, pytest, compileall и pip check на Python
3.11. `Dockerfile` ставит `.[surrogate]`, но не запекает artifact; для runtime
артефакт должен монтироваться read-only. Локальная Docker verification не
пройдена: daemon недоступен.

## Последняя проверка

- `python -m pytest -q`: `100 passed`;
- `python -m compileall -q src tests experiments`: passed;
- `python -m pip check`: `No broken requirements found`;
- `git diff --check`: passed;
- `aios-track2 status`: exit code 0;
- offline surrogate CLI E2E: passed;
- API/UI offline smoke: passed;
- live `llm-smoke`: blocked by Polza HTTPS transport;
- Docker: blocked by local daemon.

## Перед commit/push

1. Проверить `git diff` и staged diff.
2. Убедиться, что `.env`, secrets, outputs, artifacts, caches и unexpected
   binaries отсутствуют в staging.
3. Проверить organizer originals и publication policy.
4. Только после human review выполнить commit и push.

Предлагаемый commit message: `feat: integrate provisional surrogate and prepare KT2 pipeline`.
