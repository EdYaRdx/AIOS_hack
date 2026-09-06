# Установка и первый запуск

Этот документ рассчитан на новый checkout. Все команды выполняются из корня
репозитория.

## Требования

- Windows PowerShell, Linux или macOS;
- Git;
- Python 3.11 или 3.12;
- Docker Desktop только для Docker UI и strict OPM;
- для <code>team_surrogate</code>: внешний artifact и опциональная зависимость
  PyTorch.

Проект ограничивает Python: <code>&gt;=3.11,&lt;3.13</code>. Базовая установка не
подменяет отсутствующие weights.

## Checkout и окружение

Пример с публичным GitHub remote:

~~~powershell
git clone https://github.com/EdYaRdx/AIOS_hack.git
cd AIOS_hack
py -3.11 -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -e ".[dev,surrogate]"
~~~

Опциональный live LLM использует один корневой <code>.env</code>. Создайте его
из [<code>.env.example</code>](../.env.example) и добавьте ключ вручную:

~~~text
# Заполните POLZA_API_KEY в локальном .env только для live LLM/MAS.
POLZA_BASE_URL=https://polza.ai/api/v1
POLZA_MODEL=deepseek/deepseek-v4-flash-0731
POLZA_PROVIDER=fireworks
POLZA_ROUTING_MODE=auto
POLZA_ALLOW_FALLBACKS=true
~~~

<code>.env</code> игнорируется Git. Process environment имеет приоритет над
локальным файлом. В offline/MAS OFF ключ не нужен.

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

## Docker

Release-like image собирается из package/source tree:

~~~powershell
docker build -t aios-track2:release .
docker run --rm -p 8000:8000 -v "$($PWD.Path)\\outputs:/app/outputs" --name aios-track2 aios-track2:release
~~~

Порт контейнера <code>8000</code> публикуется на host <code>8000</code>. Данные
run history и reports сохраняются в mounted <code>/app/outputs</code>. Для
artifact используйте read-only mount, например:

~~~powershell
docker run --rm -p 8000:8000 -v "$($PWD.Path)\\outputs:/app/outputs" -v "$($PWD.Path)\\artifacts:/app/artifacts:ro" --name aios-track2 aios-track2:release
~~~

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
