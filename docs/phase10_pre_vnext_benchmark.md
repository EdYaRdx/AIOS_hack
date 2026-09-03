# Phase 10: canonical pre-vNext benchmark

На 4 сентября 2026 года зафиксирован отдельный benchmark-пакет для текущего
`team_surrogate`: [experiments/surrogate_benchmark/phase10_pre_vnext/](../experiments/surrogate_benchmark/phase10_pre_vnext/).

Канонический runtime-вход: 103 скважины, реальное initial state от
`2007-01-01`, горизонт 224 месяца, артефакт
`wellst-v1-ec95df7f7c95`. Экономику во всех прогонах считает
`OfficialChddAdapter`; траектория при этом является surrogate prediction и не
равна strict OPM evidence.

Выполнены шесть пар MAS OFF/ON для seeds `42`, `43`, `44` и четыре MAS OFF
проверки горизонта `12/48/120/224`. MAS path функционален, но полезное влияние
на objective не подтверждено: в seed 42 MAS ON дал худший predicted delta, а в
seeds 43/44 effective schedule совпал с MAS OFF. Записанный scope/SearchPlan
нестабилен из-за fallback и отсутствующих regional factors, поэтому это
отдельный planner/SearchPlan backlog, а не основание для promotion.

Текущий surrogate не изменён. Strict OPM campaign не запускалась. Следующая
точка принятия решения описана в
[`benchmark_protocol.md`](../experiments/surrogate_benchmark/phase10_pre_vnext/benchmark_protocol.md):
сначала приходит новый artifact, затем проходят manifest/schema/full-horizon и
hard-negative проверки, и только после явного promotion decision возможен
новый strict OPM campaign.
