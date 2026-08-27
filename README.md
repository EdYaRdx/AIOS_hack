# AIOS Hackathon — Track 2

## Goal

Build a scalable, risk-aware system for optimizing the organizer-provided Model Z well-control schedule for maximum official CHDD/NPV under deterministic constraints.

## Current status

The project-owned software pipeline is executable and tested, but the repository does not contain a verified authoritative simulator path or Model Z trajectory labels. Consequently:

- no trained Model Z surrogate is claimed;
- no generated schedule is claimed to be Model Z-validated;
- no predicted or synthetic NPV is claimed as confirmed organizer NPV;
- real high-fidelity labeling remains blocked by `BLK-001`.

The included demo is deliberately marked `SYNTHETIC/MOCK` and validates interfaces, provenance, constraints, optimization, MAS orchestration, official CHDD integration, and schedule export only.

## Source tree policy

The only editable Python source tree is `src/aios_track2/`.

Generated build artifacts such as `build/` and `*.egg-info/` are ignored and must not be edited as source. If an IDE opens `build/lib/...`, switch to the corresponding file under `src/aios_track2/...`.

## Implemented architecture

```text
typed state + hierarchical schedule
    -> deterministic constraint repair/check
    -> trajectory provider
         compact/graph ensemble when trained
         or explicit synthetic mock for demo
         or blocked Model Z truth-engine interface
    -> uncertainty / OOD / trust diagnostics
    -> official organizer CHDD adapter
    -> risk-adjusted candidate ranking
    -> thin structured MAS
    -> provisional schedule export
```

MARL is not in the critical numerical path. Free-form agent text cannot mutate numerical state or bypass constraints/CHDD.

## Setup

Use Python 3.11 or 3.12:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Run the complete project-owned test suite:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Commands

```powershell
# Verified component/blocker status
.\.venv\Scripts\aios-track2.exe status

# Read-only inspection of the original Model Z schedule
.\.venv\Scripts\aios-track2.exe inspect-model-z

# Explicit deterministic SYNTHETIC/MOCK end-to-end demo
.\.venv\Scripts\aios-track2.exe demo

# Local web status and demo UI
.\.venv\Scripts\aios-track2.exe serve --host 127.0.0.1 --port 8000

# Phase 1 scenario-driven offline integration harness
.\.venv\Scripts\aios-track2.exe optimize --scenario configs\phase1.known_stub.json

# Reproduce EXP-001 synthetic baseline/graph/interface experiment
.\.venv\Scripts\python.exe experiments\exp_001_synthetic_smoke.py
```

The demo writes ignored artifacts to:

- `outputs/schedules/provisional_synthetic_wells_schedule.inc`
- `outputs/reports/synthetic_demo.json`

These are not final submission artifacts.

## Docker

When Docker Desktop/daemon is available:

```powershell
docker build -t aios-track2 .
docker run --rm -p 8000:8000 aios-track2
```

The Dockerfile is provided for reproducibility but was not built in the current environment because the daemon was unavailable.

## Repository structure

- `src/aios_track2/domain/` — canonical typed state, control, trajectory, and candidate contracts.
- `src/aios_track2/data/` — Model Z schedule parsing/writing.
- `src/aios_track2/graph/` — well graph and optional graph features.
- `src/aios_track2/simulator/` — provider protocol, blocked Model Z truth engine, explicit synthetic mock, active-learning boundary.
- `src/aios_track2/economics/` — adapter around immutable official CHDD code.
- `src/aios_track2/constraints/` — configuration-driven checks and visible repair.
- `src/aios_track2/surrogate/` — chronological datasets, ridge ensemble baseline, graph-conditioned feature path, metrics, OOD.
- `src/aios_track2/optimization/` — hierarchical beam search, candidate evaluator, risk scoring, Differential Evolution utility.
- `src/aios_track2/mas/` — five structured agent roles, offline deterministic coordinator, and optional typed LLM tool-planning boundary.
- `src/aios_track2/api/` — minimal local status/demo UI.
- `configs/` — production-default and explicit synthetic-demo configurations.
- `experiments/` — reproducible experiment configs, code, and results.
- `tests/` — unit, regression, and integration tests.
- `docs/organizer/` — immutable human-readable organizer materials.
- `external/organizer/` — immutable Model Z and official CHDD originals.

## Sources of truth

1. Organizer materials in `docs/organizer/`.
2. Original Model Z under `external/organizer/model_z/original/`.
3. Official CHDD methodology and code under `docs/organizer/` and `external/organizer/chdd/original/`.
4. Organizer validation constraints.
5. Verified simulator results.
6. Recorded experiments.
7. Explicit architectural assumptions and Accepted ADRs.

## Important warning

Read `AGENTS.md` and Accepted ADRs before changing architecture. Never modify organizer originals silently. Never present synthetic/mock or surrogate output as verified Model Z behavior.

See `docs/trajectory_provider_contract.md` for the frozen Phase 1 provider integration contract.

See [`docs/final_status.md`](docs/final_status.md) for exact readiness and blockers.
