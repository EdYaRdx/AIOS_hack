from __future__ import annotations

from dataclasses import asdict
from datetime import date
import json
from pathlib import Path
from typing import Any

from aios_track2.config import load_json_config
from aios_track2.constraints import ConstraintConfig, ConstraintEngine
from aios_track2.data import ModelZScheduleWriter
from aios_track2.domain import Candidate, ControlSchedule, FieldState, Provenance, ScheduleStep, WellControl, WellMode
from aios_track2.economics import OfficialChddAdapter
from aios_track2.mas import CoordinationRequest, NumericalPlanningTools, OfflineFieldCoordinator
from aios_track2.optimization import BeamSearchConfig, BeamSearchOptimizer, CandidateEvaluator, HierarchicalCandidateGenerator
from aios_track2.paths import discover_repo_root
from aios_track2.simulator import SyntheticDeclineProvider


def _demo_schedule() -> ControlSchedule:
    dates = tuple(date(2025, month, 1) for month in range(1, 7))
    steps = tuple(
        ScheduleStep(
            step_date,
            (
                WellControl("P1", WellMode.PRODUCER, 50),
                WellControl("P2", WellMode.PRODUCER, 40),
                WellControl("I1", WellMode.INJECTOR, 30),
            ),
        )
        for step_date in dates
    )
    return ControlSchedule(
        steps,
        name="provisional-synthetic-demo",
        provenance=Provenance.SYNTHETIC_MOCK,
    )


def run_synthetic_demo(
    output_root: str | Path,
    *,
    config_path: str | Path | None = None,
) -> dict[str, Any]:
    repo_root = discover_repo_root()
    config = load_json_config(config_path or repo_root / "configs" / "demo.synthetic.json")
    constraints = ConstraintConfig(**config["constraints"])
    optimizer_config = BeamSearchConfig(
        beam_width=config["optimization"]["beam_width"],
        iterations=config["optimization"]["iterations"],
        rate_step=config["optimization"]["rate_step"],
        regional_factors=tuple(config["optimization"]["regional_factors"]),
        allow_conversion=config["optimization"]["allow_conversion"],
    )
    evaluator = CandidateEvaluator(
        SyntheticDeclineProvider(), ConstraintEngine(constraints), OfficialChddAdapter()
    )
    tools = NumericalPlanningTools(
        BeamSearchOptimizer(HierarchicalCandidateGenerator(optimizer_config)), evaluator
    )
    decision = OfflineFieldCoordinator(tools).coordinate(
        CoordinationRequest(
            "synthetic-demo",
            Candidate("synthetic-demo-seed", _demo_schedule()),
            FieldState(date(2025, 1, 1), ()),
        )
    )

    output_root = Path(output_root)
    schedule_path = output_root / "schedules" / "provisional_synthetic_wells_schedule.inc"
    report_path = output_root / "reports" / "synthetic_demo.json"
    ModelZScheduleWriter().write(decision.selected_candidate.schedule, schedule_path)
    payload = {
        "mode": decision.mode,
        "accepted_by_demo_pipeline": decision.accepted,
        "selected": asdict(decision.selected),
        "alternatives_considered": decision.alternatives_considered,
        "explanation": decision.explanation,
        "trajectory_status": "SYNTHETIC/MOCK",
        "schedule_status": "PROVISIONAL_SYNTHETIC_NOT_MODEL_Z_VERIFIED",
        "npv_status": "SYNTHETIC_MOCK_TRAJECTORY_SCORED_BY_OFFICIAL_CHDD",
        "high_fidelity_verified": False,
        "organizer_validation_ready": False,
        "warning": config["warning"],
        "schedule_path": str(schedule_path),
        "traces": [asdict(trace) for trace in decision.traces],
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    payload["report_path"] = str(report_path)
    return payload
