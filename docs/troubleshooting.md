# Troubleshooting

Диагностируйте из корня checkout. Команды не печатают значение
<code>POLZA_API_KEY</code>.

| Симптом | Причина | Диагностика | Исправление |
|---|---|---|---|
| <code>team_surrogate</code> недоступен | repository artifact отсутствует/повреждён или нет PyTorch | <code>aios-track2 artifacts status</code> | выполните <code>artifacts verify</code>, восстановите canonical checkout и установите optional <code>.[surrogate]</code> |
| <code>hash_mismatch</code> | checkpoint не совпадает с manifest | <code>aios-track2 artifacts verify</code> | верните точные bytes владельца; не переименовывайте другой checkpoint |
| Docker UI не стартует | daemon не запущен или image не собран | <code>docker version</code>; <code>docker ps</code> | запустите Docker Desktop, соберите image, проверьте logs |
| Port is already allocated | порт 8000 занят | <code>Get-NetTCPConnection -LocalPort 8000</code> | остановите владельца порта или используйте <code>--port 8765</code> и другой host mapping |
| OPM image unavailable | pinned image отсутствует/недоступен | <code>aios-track2 opm-capability</code> | выполните <code>docker pull openporousmedia/opmreleases@sha256:18c497f6a918c160cd290081d4163abf6e2c349797e18e3b5669c9095044adff</code> |
| OPM inputs unavailable | organizer files отсутствуют | <code>aios-track2 opm-capability</code> | восстановите immutable organizer package; originals не редактируйте |
| MAS ON configuration error | нет ключа или invalid routing policy | <code>aios-track2 status</code>; проверьте наличие ключа как yes/no | заполните ignored <code>.env</code> или запустите MAS OFF |
| LLM provider unavailable | внешний Polza/network/provider route недоступен | <code>aios-track2 llm-smoke</code> | проверьте сеть и config; не называйте configured состояние smoke pass |
| invalid structured output | planner вернул схему, которую нельзя провалидировать | UI MAS trace; <code>aios-track2 llm-smoke</code> | сохраните failure evidence; не принимайте prose как typed intent |
| invalid scenario | browser/API передал путь вне catalog | GET <code>/api/scenarios</code>; HTTP 404 <code>SCENARIO_NOT_FOUND</code> | используйте approved id, например canonical id |
| run failure | provider, constraint или runtime failure | inspect <code>outputs/runs/&lt;run_id&gt;/run_report.json</code> и trace | исправьте конкретный typed blocker; не удаляйте partial evidence до audit |
| verification failure | OPM failed, hash mismatch или identity check failed | physical result <code>failure_code</code>; <code>opm-capability</code> | устраните prerequisite; не повышайте fidelity label вручную |
| read-only output | mounted <code>/app/outputs</code> недоступен для записи | Docker logs и права mount | дайте writable host directory; canonical artifact уже находится в image |
| CUDA/torch issue | optional torch/device несовместимы | artifact status; provider detail; logs | используйте <code>"device": "cpu"</code> в scenario или установите совместимый torch; не меняйте artifact |
| Docker container exits | startup/import/dependency error | <code>docker logs aios-track2</code> | пересоберите image после проверки <code>Dockerfile</code> и <code>pip check</code> |

<code>verify-golden-physical</code> возвращает non-zero при blocked/failed replay.
Это ожидаемая fail-closed политика, а не повод подменять результат predicted
значением.
