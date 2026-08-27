from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path

from aios_track2.api import build_status_payload, serve
from aios_track2.data import ModelZScheduleParser
from aios_track2.demo import run_synthetic_demo
from aios_track2.paths import discover_repo_root
from aios_track2.runtime import load_optimization_scenario, optimize_scenario


def _repo_root() -> Path:
    return discover_repo_root()


def _inspect_model_z(path: Path) -> dict[str, object]:
    parsed = ModelZScheduleParser().parse(path)
    producer_controls = sum(
        control.mode.value == "producer" for step in parsed.schedule.steps for control in step.controls
    )
    injector_controls = sum(
        control.mode.value == "injector" for step in parsed.schedule.steps for control in step.controls
    )
    return {
        "path": str(path),
        "provenance": parsed.schedule.provenance.value,
        "wells": len(parsed.locations),
        "schedule_steps": len(parsed.schedule.steps),
        "producer_control_rows": producer_controls,
        "injector_control_rows": injector_controls,
        "first_date": parsed.schedule.steps[0].date.isoformat(),
        "last_date": parsed.schedule.steps[-1].date.isoformat(),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AIOS Track 2 project tools")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("status", help="Print verified component and blocker status")
    inspect_parser = subparsers.add_parser("inspect-model-z", help="Read the immutable Model Z schedule")
    inspect_parser.add_argument(
        "--path",
        type=Path,
        default=_repo_root()
        / "external"
        / "organizer"
        / "model_z"
        / "original"
        / "extracted"
        / "Model_Z"
        / "Model_Z_sch.inc",
    )
    demo_parser = subparsers.add_parser("demo", help="Run the explicit SYNTHETIC/MOCK offline pipeline")
    demo_parser.add_argument("--output-root", type=Path, default=_repo_root() / "outputs")
    optimize_parser = subparsers.add_parser("optimize", help="Run a scenario-driven Phase 1 optimization")
    optimize_parser.add_argument("--scenario", type=Path, required=True)
    serve_parser = subparsers.add_parser("serve", help="Start the local status and synthetic demo UI")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8000)
    serve_parser.add_argument("--output-root", type=Path, default=_repo_root() / "outputs")
    args = parser.parse_args(argv)

    if args.command == "status":
        payload = build_status_payload()
    elif args.command == "inspect-model-z":
        payload = _inspect_model_z(args.path)
    elif args.command == "demo":
        payload = run_synthetic_demo(args.output_root)
    elif args.command == "optimize":
        result = optimize_scenario(load_optimization_scenario(args.scenario))
        payload = result.payload
    else:
        serve(host=args.host, port=args.port, output_root=args.output_root)
        return 0
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
