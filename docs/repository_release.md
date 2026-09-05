# Release hygiene и delivery

Документ описывает текущее устройство репозитория и проверяемую процедуру
подготовки delivery package. Он не выполняет commit, tag, push или изменение
истории Git.

## Границы содержимого

| Класс | Пути | Правило |
|---|---|---|
| Project-owned | `src/`, `tests/`, `configs/`, `experiments/`, `docs/` | Основной код, тесты, сценарии и документация |
| Accepted decisions | `docs/decisions/` | Смысл не переписывается; изменения архитектуры через superseding ADR |
| Internal archive | `docs/internal/**` | Исторические research, review и prompts |
| Generated/local | `build/`, `dist/`, `*.egg-info/`, `.venv/`, caches, `outputs/`, `artifacts/` | Не staging и не commit |
| Organizer originals | `external/organizer/` | Не редактировать и не подменять project-owned кодом |

Единственный editable Python source tree - `src/aios_track2/`. Tracked
`build/lib/aios_track2` отсутствует. Установочный пакет собирается из `src/`.

## Security

`.env` и `.env.*` игнорируются, кроме trackable `.env.example`. Реальный
`POLZA_API_KEY` не должен попадать в tracked files, docs, tests, logs, reports,
frontend или artifacts. Диагностика ключа ограничивается `configured: yes/no`.

Локальные ZIP, `model_state_dict.pt`, generated runs и temporary upstream data
не входят в Git. Current WellST artifact передаётся в runtime через ignored
path, а в Docker монтируется read-only.

## Organizer assets

Файлы в `external/organizer/` считаются immutable reference material. В
репозитории сохранены organizer Model Z schedule и официальный CHDD Python
implementation. Project wrapper может адаптировать их входы, но не изменяет
формулы CHDD и не редактирует оригиналы.

## CI и Docker

`.gitlab-ci.yml` запускает на Python 3.11:

```text
python -m pip install -e ".[dev]"
python -m pytest -q
python -m compileall -q src tests experiments
python -m pip check
```

`Dockerfile` устанавливает `.[surrogate]`, копирует только project code и
organizer reference files, но не запекает `.env`, weights или local artifact.
Проверенный Phase 7 runtime использовал read-only mount:

```powershell
docker build -t aios-track2 .
docker run --rm -p 8765:8000 `
  --env-file .env `
  -v "${PWD}\artifacts:/app/artifacts:ro" `
  -v "${PWD}\outputs:/app/outputs" `
  aios-track2
```

## Последняя проверка

На 2026-09-05 после pre-vNEXT documentation/evidence refresh:

- `python -m pytest -q`: `146 passed`;
- `python -m compileall -q src tests experiments`: passed;
- `python -m pip check`: `No broken requirements found`;
- `git diff --check`: passed;
- `aios-track2 status`: exit code 0;
- offline CLI/API/UI acceptance: passed;
- current provisional surrogate direct/full-horizon acceptance: passed ранее;
- Docker image/runtime с read-only artifact mount: passed;
- package allowlist, SHA-256 manifest и secret scan: passed.

Live Polza availability зависит от внешнего transport и не является условием
для offline CI. Исторический live evidence описан отдельно в
`docs/llm_runtime.md` и `docs/release_snapshot.md`; текущий `status` в
непроверенном процессе не должен интерпретироваться как новый live acceptance.

Канонический surrogate handoff: [SURROGATE_TEAM_START_HERE.md](SURROGATE_TEAM_START_HERE.md),
[VNEXT_INTEGRATION_RUNBOOK.md](VNEXT_INTEGRATION_RUNBOOK.md)
и [`experiments/surrogate_handoff/phase9_campaign_01/`](../experiments/surrogate_handoff/phase9_campaign_01/).

## Delivery checklist

Перед публикацией:

1. Выполнить regression commands выше в чистом окружении.
2. Проверить `git diff` и staged diff.
3. Убедиться, что `.env`, secrets, outputs, artifacts, caches и unexpected
   binaries отсутствуют в staging.
4. Проверить, что organizer originals не изменены.
5. Для submission package выполнить:

```powershell
aios-track2 package --output outputs\submission.zip
```

6. Проверить `package_manifest.json` и `checksums.sha256` внутри package.
7. Отдельно приложить только разрешённые external artifacts и их provenance.

Текущий package является техническим delivery candidate. `SUBMISSION_READY`
остаётся `false`, пока не подтверждены high-fidelity Model Z, real initial state,
organizer parity и финальный validation profile.
