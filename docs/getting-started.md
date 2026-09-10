# Установка и первый запуск

Этот документ рассчитан на новый checkout. Все команды выполняются из корня
репозитория.

## Требования

- Windows PowerShell, Linux или macOS;
- Git;
- Docker Desktop / Docker Engine с Compose для основного evaluator path;
- Python 3.11 или 3.12 только для native/developer запуска;
- для <code>team_surrogate</code>: artifact уже входит в checkout и опциональная
  зависимость PyTorch.

Проект ограничивает Python: <code>&gt;=3.11,&lt;3.13</code>. Live LLM credentials
не входят в repository. Live LLM-агенты работают при подключённом Polza API;
без ключа система использует offline/typed MAS и сохраняет numerical pipeline.

## Быстрый запуск через Docker

Из корня checkout выполните:

~~~powershell
docker compose up --build
~~~

Откройте <http://127.0.0.1:8000>. UI/API сразу доступны для approved scenarios,
repository-owned canonical <code>team_surrogate</code>, offline/typed MAS,
numerical optimizer, constraints, Official CHDD, trace/diagnostics и генерации
с последующим скачиванием <code>wells_schedule.inc</code>. Canonical artifact уже
входит в repository и image; ручная загрузка project-specific файлов не нужна.
Результаты сохраняются в mounted <code>./outputs</code>. Остановка —
<code>Ctrl+C</code> или <code>docker compose down</code>.

## Live MAS через Polza API

MAS всегда присутствует в pipeline. Без <code>POLZA_API_KEY</code> работает
offline/typed MAS; при подключённом Polza API live LLM-агенты формируют тот же
bounded typed <code>SearchPlan</code>. Optimizer остаётся authority для численных
controls, а Official CHDD — экономическим authority.

Без <code>.env</code> доступны UI/API, canonical surrogate, optimizer,
constraints, Official CHDD, offline/typed MAS и генерация с последующим
скачиванием <code>wells_schedule.inc</code>.

Для native/developer запуска на Windows создайте локальный файл из примера:

~~~powershell
Copy-Item .env.example .env
~~~

Затем откройте <code>.env</code> и задайте переменной
<code>POLZA_API_KEY</code> свой секрет. Остальные значения возьмите из
<code>.env.example</code>:

~~~text
POLZA_BASE_URL=https://polza.ai/api/v1
POLZA_MODEL=deepseek/deepseek-v4-flash-0731
POLZA_PROVIDER=fireworks
POLZA_ROUTING_MODE=auto
POLZA_ALLOW_FALLBACKS=true
~~~

<code>.env</code> игнорируется Git и не должен попадать в commit, package или
Docker image. Compose читает этот ignored <code>.env</code> для interpolation и
передаёт optional <code>POLZA_*</code> variables в container runtime. Используйте
тот же основной запуск:

~~~powershell
docker compose up --build
~~~

При непустом <code>POLZA_API_KEY</code> live Polza provider становится доступен
в UI/API и MAS ON выполняет typed LLM calls. Без ключа Compose остаётся
offline/typed, приложение не падает, а live capability показывает понятное
отсутствие конфигурации. Отдельный <code>AIOS_LLM_ENABLED</code> не требуется.

## Developer / Native installation

Пример с публичным GitHub remote:

~~~powershell
git clone https://github.com/EdYaRdx/AIOS_hack.git
cd AIOS_hack
py -3.11 -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -e ".[dev,surrogate]"
~~~

## Проверка установки

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe status
.\\.venv\\Scripts\\aios-track2.exe artifacts status
.\\.venv\\Scripts\\aios-track2.exe opm-capability
~~~

<code>status</code> не запускает simulator. <code>opm-capability</code> только проверяет
prerequisites; фактический Flow replay выполняется отдельной командой.

## Первый offline run

Самый короткий deterministic path не требует artifact, Polza и Docker:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe optimize --scenario configs/phase1.known_stub.json --optimization-budget 2 --search-width 2
~~~

Альтернативный synthetic demo:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe demo --output-root outputs
~~~

Оба результата development-only. Они не являются Model Z physical truth.

## Canonical run

Canonical scenario: <code>baseline-real-initial-state-v1</code>, 224 месяца,
103 скважины, initial state <code>2007-01-01</code>, provider
<code>team_surrogate</code>. Сценарий использует relative paths, поэтому его
нужно запускать из checkout с сохранённой структурой файлов:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe artifacts verify
.\\.venv\\Scripts\\aios-track2.exe optimize --scenario experiments/campaign/configs/baseline_real_initial_state_v1.json --optimization-budget 2 --search-width 2
~~~

Ожидаемый frozen predicted screening:

~~~text
baseline = 5185.243088568884 M RUB
best     = 5233.225587624789 M RUB
delta    = 47.982499055905464 M RUB
~~~

Это не H14 physical value и не submission NPV.

## UI

Запуск:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe serve --host 127.0.0.1 --port 8000 --output-root outputs
~~~

Откройте <http://127.0.0.1:8000>. Выберите scenario, trajectory provider и
MAS mode, затем задайте seed, evaluation budget, search width/profile и нажмите
Run experiment. Подробный поток работы — в [user-guide.md](user-guide.md).

## Docker details

Release-like image собирается из package/source tree командой из раздела
[Быстрый запуск через Docker](#быстрый-запуск-через-docker) выше.

Порт контейнера <code>8000</code> публикуется на host <code>8000</code>. Данные
run history и reports сохраняются в mounted <code>/app/outputs</code>. Canonical
artifact уже скопирован в image из repository-owned минимального набора;
read-only host mount не требуется. При отсутствии <code>POLZA_API_KEY</code>
container path работает как offline/typed MAS; при наличии ключа тот же Compose
path получает live Polza capability.

Не монтируйте <code>.env</code> в образ и не добавляйте его в package.

## Быстрый smoke

~~~powershell
.\\.venv\\Scripts\\python.exe -m pytest -q
.\\.venv\\Scripts\\python.exe -m compileall -q src tests experiments
.\\.venv\\Scripts\\python.exe -m pip check
git diff --check
~~~

Для live Polza smoke используется <code>aios-track2 llm-smoke</code>; результат
зависит от внешнего API и текущей конфигурации. Наличие ключа не считается
успешным live acceptance без фактического smoke.
