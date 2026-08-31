# Доменная модель

## Основные типы

- `WellMode`: `producer`, `injector`, `shut`;
- `WellControl`: id скважины, mode, неотрицательный target rate, control mode и metadata;
- `ScheduleStep`: дата и не более одного control на скважину;
- `ControlSchedule`: отсортированные steps с уникальными датами, name и provenance;
- `WellState` / `FieldState`: текущее physical/operational состояние;
- `TrajectoryPoint`: rates, pressures, efficiency и явные monthly quantities;
- `Trajectory`: ordered points, provider, provenance и risk metadata;
- `Candidate`: immutable schedule candidate с parent lineage;
- `ConstraintReport`: repaired schedule, violations, repairs, feasibility и readiness;
- `CandidateEvaluation`: constraint result, trajectory, CHDD, risk-adjusted score,
  economic status и typed failure.

## Provenance

`Provenance` обязателен для schedule и trajectory:

- `organizer` — материал организаторов;
- `verified_high_fidelity` — подтверждённый authoritative simulator result;
- `predicted` — output surrogate, не подтверждённый Model Z;
- `synthetic_mock` — искусственный output для tests и demo.

Текущий проект не производит `verified_high_fidelity` trajectory.

## Инварианты

- Well identifiers — строки и не перенумеровываются.
- Dates внутри schedule уникальны и отсортированы.
- Пары date/well внутри trajectory уникальны и отсортированы.
- Rates, volumes, pressures и efficiency конечны и неотрицательны.
- Для `shut` target rate всегда равен нулю.
- Дубли controls и states отклоняются при создании объекта.
- Candidate lineage описывает происхождение и не мутирует parent.
