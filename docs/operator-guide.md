# Operator guide

## Start / stop / restart

### Local

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe serve --host 127.0.0.1 --port 8000 --output-root outputs
~~~

Остановка — <code>Ctrl+C</code>. Для перезапуска остановите текущий process и
повторите команду. Если порт занят, используйте, например, <code>--port 8765</code>.

### Docker

~~~powershell
docker build -t aios-track2:release .
docker run -d --name aios-track2 -p 8000:8000 -v "$($PWD.Path)\\outputs:/app/outputs" aios-track2:release
~~~

С live Polza передайте локальную конфигурацию только как environment file
(canonical artifact при этом уже находится в image):

~~~powershell
docker run -d --name aios-track2 -p 8000:8000 -v "$($PWD.Path)\\outputs:/app/outputs" --env-file .env aios-track2:release
~~~

<code>.env</code> не попадает в image и не должен быть частью package. Для offline Docker
<code>--env-file</code> не нужен.

Остановка и restart:

~~~powershell
docker stop aios-track2
docker start aios-track2
docker restart aios-track2
docker logs --tail 200 aios-track2
docker rm -f aios-track2
~~~

## Health checks

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe status
.\\.venv\\Scripts\\aios-track2.exe artifacts status
.\\.venv\\Scripts\\aios-track2.exe artifacts verify
.\\.venv\\Scripts\\aios-track2.exe opm-capability
Invoke-WebRequest http://127.0.0.1:8000/api/status -UseBasicParsing
~~~

<code>status</code> показывает implementation/readiness evidence. Availability ключа не
равна live smoke. <code>opm-capability</code> не запускает Flow.

## Outputs

При <code>--output-root outputs</code> runtime пишет run outputs в
<code>outputs/runs/&lt;run_id&gt;/</code>:

- <code>run_report.json</code> — stable report;
- <code>manifest.json</code> — artifact and provenance identity;
- <code>wells_schedule.inc</code> — generated schedule;
- trace/diagnostics — audit fields;
- <code>run_history.jsonl</code> — append-only UI history.

Physical lane пишет в <code>outputs/physical_verifications/&lt;verification_id&gt;/</code>.
Campaign records и historical replays живут под <code>experiments/campaign/</code>; не
смешивайте их с текущими generated outputs.

Все эти directories ignored by Git. Перед передачей результата используйте
secret-safe package command, а не архивируйте весь checkout вручную.

## Artifact operations

Canonical artifact поставляется с checkout и доступен process/container по
repository-relative пути. Проверяйте его до запуска:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe artifacts status
.\\.venv\\Scripts\\aios-track2.exe artifacts verify
~~~

Wrong hash не чинится копированием в другой путь: identity contract должен
совпасть с manifest.

## Physical verification

Сначала capability, затем явный H14 command:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe opm-capability
.\\.venv\\Scripts\\aios-track2.exe verify-golden-physical
~~~

Strict OPM — дорогая отдельная lane. Не включайте её в обычный optimizer run и
не запускайте параллельно в одном service instance.

## Release package

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe package --output outputs/submission.zip
~~~

Для отдельного secret-safe package с явным включением artifact (например, для
архивной передачи) по-прежнему можно использовать:

~~~powershell
.\\.venv\\Scripts\\aios-track2.exe package --output outputs/submission_with_artifact.zip --include-artifact artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42
~~~

Перед внешней публикацией weights проверьте условия redistribution: manifest
указывает, что license status не assessed.

## Safe boundaries

- не редактируйте <code>external/organizer/**</code>;
- не меняйте official CHDD source;
- не удаляйте <code>artifacts/</code> до окончания acceptance;
- не публикуйте <code>.env</code>, outputs с чувствительными данными или checkpoint без
  разрешения владельца;
- не считайте <code>PREDICTED_SURROGATE</code> organizer-native result;
- не используйте arbitrary scenario/path через browser API.
