"""Bounded, resumable overnight NPV campaign driver.

This is experiment tooling, not production runtime.  It deliberately stops the
physical lane when the approved Strict OPM capability is unavailable and never
manufactures physical CHDD values from surrogate output.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, replace
from datetime import date, datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
from typing import Any, Mapping

from aios_track2.config import get_polza_settings, load_local_env
from aios_track2.mas.intents import InjectionSearchIntent, SearchIntentKind
from aios_track2.optimization import SearchProfile
from aios_track2.runtime.optimize import optimize_scenario
from aios_track2.runtime.physical import (
    check_strict_opm_capability,
    load_current_physical_incumbent,
)
from aios_track2.runtime.report import RunResult
from aios_track2.runtime.scenario import ArtifactConfig, load_optimization_scenario


ROOT = Path(__file__).resolve().parents[2]
CAMPAIGN_ROOT = ROOT / "experiments" / "overnight_npv_campaign"
SCREEN_OUTPUT_ROOT = ROOT / "outputs" / "overnight_npv_campaign"
BASELINE_CONFIG = ROOT / "experiments" / "campaign" / "configs" / "baseline_real_initial_state_v1.json"
STATE_PATH = CAMPAIGN_ROOT / "campaign_state.json"
SHORTLIST_PATH = CAMPAIGN_ROOT / "predicted_shortlist.csv"
TESTED_PATH = CAMPAIGN_ROOT / "tested_candidates.json"
REJECTED_PATH = CAMPAIGN_ROOT / "rejected_candidates.json"
MAS_PATH = CAMPAIGN_ROOT / "mas_hypotheses.json"
STATS_PATH = CAMPAIGN_ROOT / "runtime_stats.json"
LEADERBOARD_JSON_PATH = CAMPAIGN_ROOT / "physical_leaderboard.json"
LEADERBOARD_CSV_PATH = CAMPAIGN_ROOT / "physical_leaderboard.csv"
REPORT_PATH = CAMPAIGN_ROOT / "campaign_report.md"


@dataclass(frozen=True, slots=True)
class ScreenSpec:
    spec_id: str
    stage: str
    source: str
    mas_mode: str
    seed: int
    budget: int
    width: int
    max_selected_wells: int
    max_regions: int
    profile: str
    multiwell: bool = False
    diversity: str = "legacy"
    producer_deltas: tuple[float, ...] = ()
    injector_deltas: tuple[float, ...] = ()
    window_start: date | None = None
    window_months: int | None = None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _jsonable(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, Mapping):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_jsonable(item) for item in value]
    return value


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(_jsonable(payload), ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def _read_json(path: Path, default: Any) -> Any:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default
    return payload


def _sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _relative(path: Path | None) -> str | None:
    if path is None:
        return None
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def _git(*args: str) -> str:
    return subprocess.check_output(("git", *args), cwd=ROOT, text=True, stderr=subprocess.STDOUT).strip()


def _physical_snapshot(incumbent: Mapping[str, Any]) -> dict[str, Any]:
    semantics = incumbent.get("control_semantics", {})
    expected = incumbent.get("expected_result", {})
    reproduction = incumbent.get("independent_reproduction", {})
    return {
        "candidate_id": incumbent.get("candidate_id"),
        "current_chdd": expected.get("official_chdd_m"),
        "current_delta": expected.get("delta_chdd_m"),
        "current_uplift": expected.get("uplift_percent"),
        "current_controls": semantics.get("intended_controls", {}),
        "current_schedule_sha256": incumbent.get("schedule", {}).get("sha256"),
        "current_reproductions": reproduction.get("reproduction_count"),
        "reproduction_absolute_diff_m": reproduction.get("absolute_diff_m"),
        "fidelity": incumbent.get("fidelity"),
        "organizer_native_verified": incumbent.get("claim_boundary", {}).get("organizer_native_verified"),
    }


def _screen_specs(live_available: bool) -> tuple[ScreenSpec, ...]:
    specs = [
        ScreenSpec(
            "A-local-refinement-seed42",
            "A_LOCAL_INCUMBENT_REFINEMENT",
            "DETERMINISTIC",
            "offline_deterministic",
            42,
            16,
            16,
            1,
            1,
            "normal",
            injector_deltas=(5.0, 10.0, 15.0, 20.0, 25.0, 30.0),
            producer_deltas=(5.0, 10.0, 15.0),
        ),
        ScreenSpec(
            "A-local-refinement-seed43",
            "A_LOCAL_INCUMBENT_REFINEMENT",
            "DETERMINISTIC",
            "offline_deterministic",
            43,
            16,
            16,
            1,
            1,
            "normal",
            injector_deltas=(5.0, 10.0, 15.0, 20.0, 25.0, 30.0),
            producer_deltas=(5.0, 10.0, 15.0),
        ),
        ScreenSpec(
            "B-single-well-wide",
            "B_STRONG_SINGLE_WELL",
            "DETERMINISTIC",
            "offline_deterministic",
            44,
            32,
            32,
            1,
            2,
            "wide",
            injector_deltas=(5.0, 10.0, 15.0, 20.0, 30.0, 40.0),
            producer_deltas=(5.0, 10.0, 15.0, 20.0),
        ),
        ScreenSpec(
            "C-time-window-early",
            "C_TIME_WINDOW_CONTROLS",
            "DETERMINISTIC",
            "offline_deterministic",
            45,
            16,
            16,
            1,
            1,
            "normal",
            injector_deltas=(5.0, 10.0, 15.0, 20.0),
            window_start=date(2007, 1, 1),
            window_months=24,
        ),
        ScreenSpec(
            "C-time-window-mid",
            "C_TIME_WINDOW_CONTROLS",
            "DETERMINISTIC",
            "offline_deterministic",
            46,
            16,
            16,
            1,
            1,
            "normal",
            injector_deltas=(5.0, 10.0, 15.0, 20.0),
            window_start=date(2013, 1, 1),
            window_months=24,
        ),
        ScreenSpec(
            "C-time-window-late",
            "C_TIME_WINDOW_CONTROLS",
            "DETERMINISTIC",
            "offline_deterministic",
            47,
            16,
            16,
            1,
            1,
            "normal",
            injector_deltas=(5.0, 10.0, 15.0, 20.0),
            window_start=date(2019, 1, 1),
            window_months=24,
        ),
        ScreenSpec(
            "D-pairs-balanced-seed48",
            "D_LIMITED_PAIRS",
            "DETERMINISTIC",
            "offline_deterministic",
            48,
            32,
            32,
            2,
            2,
            "normal",
            multiwell=True,
            diversity="balanced_multiwell",
            injector_deltas=(5.0, 10.0, 15.0, 20.0),
            producer_deltas=(5.0, 10.0, 15.0),
        ),
        ScreenSpec(
            "E-offline-mas-balanced",
            "E_MAS_HYBRID_CHALLENGERS",
            "OFFLINE_MAS",
            "offline",
            49,
            32,
            32,
            2,
            2,
            "normal",
            multiwell=True,
            diversity="balanced_multiwell",
            injector_deltas=(5.0, 10.0, 15.0, 20.0),
            producer_deltas=(5.0, 10.0, 15.0),
        ),
    ]
    if live_available:
        specs.append(
            ScreenSpec(
                "E-live-mas-balanced",
                "E_MAS_HYBRID_CHALLENGERS",
                "LIVE_MAS",
                "live",
                50,
                32,
                32,
                2,
                2,
                "normal",
                multiwell=True,
                diversity="balanced_multiwell",
                injector_deltas=(5.0, 10.0, 15.0, 20.0),
                producer_deltas=(5.0, 10.0, 15.0),
            )
        )
    return tuple(specs)


def _scenario_for(base: Any, spec: ScreenSpec, settings: Any) -> Any:
    optimizer = replace(
        base.optimizer,
        beam_width=2 if spec.multiwell else 1,
        iterations=1,
        max_discrete_candidates=spec.width,
        max_regions=spec.max_regions,
        max_selected_wells=spec.max_selected_wells,
        total_evaluation_budget=spec.budget,
        seed=spec.seed,
        search_profile=SearchProfile(spec.profile),
        diversity_strategy=spec.diversity,
        multiwell_enabled=spec.multiwell,
        producer_delta_candidates=spec.producer_deltas,
        injector_delta_candidates=spec.injector_deltas,
    )
    if spec.mas_mode == "live":
        mas = replace(
            base.mas,
            mode="live",
            llm_model=settings.model,
            llm_provider=settings.provider,
            llm_base_url=settings.base_url,
            routing_mode=settings.routing_mode,
            allow_fallbacks=settings.allow_fallbacks,
            max_llm_calls=3,
            max_iterations=1,
            max_retries=1,
        )
    elif spec.mas_mode == "offline":
        mas = replace(base.mas, mode="offline", max_iterations=1)
    else:
        mas = replace(base.mas, mode="offline_deterministic")
    return replace(
        base,
        scenario_id=f"overnight-{spec.spec_id}",
        run_id=f"overnight-{spec.spec_id}",
        optimizer=optimizer,
        mas=mas,
        artifacts=replace(base.artifacts, output_root=SCREEN_OUTPUT_ROOT, top_k=5),
    )


def _time_window_intent(spec: ScreenSpec) -> InjectionSearchIntent | None:
    if spec.window_start is None or spec.window_months is None:
        return None
    return InjectionSearchIntent(
        candidate_wells=("6",),
        start_date=spec.window_start,
        window_months=spec.window_months,
        priority={"6": 1.0},
        direction="increase",
        magnitude_class="moderate",
        reason_codes=("stage_c_time_window", "current_injector_neighborhood"),
        confidence=0.75,
        intent_type=SearchIntentKind.INJECTION_BALANCE,
    )


def _summary(result: RunResult, spec: ScreenSpec, started: float) -> dict[str, Any]:
    payload = result.payload
    schedule = Path(str(payload.get("schedule_path", result.schedule_path)))
    if not schedule.is_absolute():
        schedule = ROOT / schedule
    optimized = payload.get("optimized", {})
    selected = payload.get("selected", {})
    selected_id = str(optimized.get("candidate_id") or selected.get("candidate_id") or result.run_id)
    plan = payload.get("search_plan", {})
    diagnostics = payload.get("optimizer_diagnostics", {})
    return {
        "spec_id": spec.spec_id,
        "stage": spec.stage,
        "source": spec.source,
        "run_id": result.run_id,
        "scenario_id": payload.get("scenario_id"),
        "status": payload.get("diagnostics", {}).get("mas_execution_status", payload.get("mode")),
        "mode": payload.get("mode"),
        "predicted_baseline_chdd_m": payload.get("baseline_chdd_m"),
        "predicted_best_chdd_m": payload.get("optimized_chdd_m"),
        "predicted_delta_chdd_m": payload.get("delta_chdd_m"),
        "predicted_uplift_percent": payload.get("uplift_percent"),
        "candidate_id": selected_id,
        "schedule_path": _relative(schedule),
        "schedule_sha256": _sha256(schedule),
        "logical_schedule_hash": payload.get("schedule_hash"),
        "schedule_available": schedule.is_file(),
        "schedule_changes": len(payload.get("candidate_change_summary", ())),
        "intent_types": list(plan.get("intent_types", ())),
        "allowed_events": list(plan.get("allowed_events", ())),
        "candidate_wells": list(plan.get("candidate_wells", ())),
        "evaluated_candidates": diagnostics.get("evaluated_candidates"),
        "generated_candidates": diagnostics.get("generated_candidates"),
        "runtime_ms": payload.get("runtime_ms") or (time.perf_counter() - started) * 1000.0,
        "validation_status": payload.get("validation_status"),
        "physical_status": "NOT_RUN_PHYSICAL_RUNNER_UNAVAILABLE",
        "physical_chdd_m": None,
        "notes": "Surrogate is screening/ranking evidence only; physical promotion is blocked.",
    }


def _load_existing_physical_history() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    incumbent = load_current_physical_incumbent(ROOT)
    snapshot = _physical_snapshot(incumbent)
    rows.append(
        {
            "candidate_id": incumbent["candidate_id"],
            "controls": snapshot["current_controls"],
            "source": "CURRENT_AUTHORITATIVE_INCUMBENT",
            "official_chdd_m": snapshot["current_chdd"],
            "baseline_chdd_m": incumbent["expected_result"].get("baseline_chdd_m"),
            "delta_vs_baseline_m": snapshot["current_delta"],
            "uplift_vs_baseline_percent": snapshot["current_uplift"],
            "delta_vs_incumbent_m": 0.0,
            "schedule_sha256": snapshot["current_schedule_sha256"],
            "reproductions": snapshot["current_reproductions"],
            "runtime_s": None,
            "status": "CURRENT_PHYSICAL_INCUMBENT",
            "failure": None,
        }
    )
    phase14 = _read_json(ROOT / "experiments" / "phase14" / "physical_results.json", {})
    for item in phase14.get("results", ()) if isinstance(phase14, Mapping) else ():
        if not isinstance(item, Mapping):
            continue
        rows.append(
            {
                "candidate_id": item.get("candidate_id"),
                "controls": _controls_from_candidate_id(str(item.get("candidate_id", ""))),
                "source": "EXISTING_PHASE14_PHYSICAL",
                "official_chdd_m": item.get("official_chdd_m_rub"),
                "baseline_chdd_m": 11773.948156824054,
                "delta_vs_baseline_m": item.get("delta_m_rub"),
                "uplift_vs_baseline_percent": item.get("uplift_percent"),
                "delta_vs_incumbent_m": (
                    float(item["official_chdd_m_rub"]) - float(snapshot["current_chdd"])
                    if item.get("official_chdd_m_rub") is not None
                    else None
                ),
                "schedule_sha256": None,
                "reproductions": 1 if item.get("confirmed_improvement") else 0,
                "runtime_s": item.get("runtime_s"),
                "status": "PHYSICAL_REPLAY_RECORDED",
                "failure": None,
            }
        )
    replay_dir = ROOT / "experiments" / "campaign" / "replays"
    for path in sorted(replay_dir.glob("*.json")):
        item = _read_json(path, {})
        if not isinstance(item, Mapping) or not item.get("candidate_id"):
            continue
        if any(row.get("candidate_id") == item.get("candidate_id") for row in rows):
            continue
        rows.append(
            {
                "candidate_id": item.get("candidate_id"),
                "controls": item.get("control_summary", {}),
                "source": "EXISTING_CAMPAIGN_REPLAY",
                "official_chdd_m": item.get("official_chdd_m"),
                "baseline_chdd_m": item.get("baseline_chdd_m"),
                "delta_vs_baseline_m": item.get("delta_chdd_m"),
                "uplift_vs_baseline_percent": item.get("uplift_percent"),
                "delta_vs_incumbent_m": (
                    float(item["official_chdd_m"]) - float(snapshot["current_chdd"])
                    if item.get("official_chdd_m") is not None
                    else None
                ),
                "schedule_sha256": item.get("schedule_hash"),
                "reproductions": 1 if item.get("success") else 0,
                "runtime_s": item.get("runtime_s"),
                "status": "PHYSICAL_REPLAY_RECORDED" if item.get("success") else "PHYSICAL_REPLAY_FAILED",
                "failure": item.get("failure_code"),
            }
        )
    return rows


def _controls_from_candidate_id(candidate_id: str) -> dict[str, Any]:
    if "injector-6-rate-200" in candidate_id.lower():
        return {"well_id": "6", "role": "injector", "control_mode": "RATE", "candidate_rate": 200.0}
    if "injector-13-stop" in candidate_id.lower():
        return {"well_id": "13", "role": "injector", "control_mode": "STOP", "candidate_rate": 0.0}
    if "injector-65-rate-135" in candidate_id.lower():
        return {"well_id": "65", "role": "injector", "control_mode": "RATE", "candidate_rate": 135.0}
    if "producer-stop-well-1" in candidate_id.lower():
        return {"well_id": "1", "role": "producer", "control_mode": "STOP", "candidate_rate": 0.0}
    return {}


def _write_physical_leaderboard(rows: list[dict[str, Any]], incumbent_chdd: float) -> None:
    ordered = sorted(
        rows,
        key=lambda row: float(row["official_chdd_m"]) if row.get("official_chdd_m") is not None else float("-inf"),
        reverse=True,
    )
    for rank, row in enumerate(ordered, start=1):
        row["rank"] = rank
        if row.get("official_chdd_m") is not None:
            row["delta_vs_incumbent_m"] = float(row["official_chdd_m"]) - incumbent_chdd
    _write_json(LEADERBOARD_JSON_PATH, {"schema_version": "aios.track2.overnight-physical-leaderboard.v1", "rows": ordered})
    columns = (
        "rank",
        "candidate_id",
        "controls",
        "source",
        "official_chdd_m",
        "baseline_chdd_m",
        "delta_vs_baseline_m",
        "uplift_vs_baseline_percent",
        "delta_vs_incumbent_m",
        "schedule_sha256",
        "reproductions",
        "runtime_s",
        "status",
        "failure",
    )
    with LEADERBOARD_CSV_PATH.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for row in ordered:
            writer.writerow({key: json.dumps(row.get(key), ensure_ascii=False) if key == "controls" else row.get(key) for key in columns})


def _write_shortlist(rows: list[dict[str, Any]]) -> None:
    ordered = sorted(
        rows,
        key=lambda row: float(row["predicted_best_chdd_m"]) if row.get("predicted_best_chdd_m") is not None else float("-inf"),
        reverse=True,
    )
    fields = (
        "rank",
        "candidate_id",
        "predicted_best_chdd_m",
        "predicted_baseline_chdd_m",
        "predicted_delta_chdd_m",
        "predicted_uplift_percent",
        "source",
        "stage",
        "run_id",
        "schedule_path",
        "schedule_sha256",
        "logical_schedule_hash",
        "schedule_available",
        "physical_status",
        "notes",
    )
    with SHORTLIST_PATH.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for rank, row in enumerate(ordered, start=1):
            writer.writerow({"rank": rank, **{key: row.get(key) for key in fields if key != "rank"}})


def _campaign_report(
    *,
    state: Mapping[str, Any],
    incumbent: Mapping[str, Any],
    physical_rows: list[Mapping[str, Any]],
    screen_rows: list[Mapping[str, Any]],
    capability: Mapping[str, Any],
) -> str:
    current = _physical_snapshot(incumbent)
    ranked = sorted(
        screen_rows,
        key=lambda row: float(row["predicted_best_chdd_m"]) if row.get("predicted_best_chdd_m") is not None else float("-inf"),
        reverse=True,
    )
    lines = [
        "# Overnight NPV challenger campaign",
        "",
        f"Campaign status: **{state.get('status')}**",
        f"Started: `{state.get('started_at')}`  ",
        f"Finished: `{state.get('finished_at')}`",
        "",
        "## Safety and authority",
        "",
        f"- Rollback reference HEAD: `{state.get('rollback_reference', {}).get('git_head')}`",
        f"- Current physical incumbent: `{current.get('candidate_id')}`",
        f"- Current Official CHDD: `{current.get('current_chdd')}` M RUB",
        f"- Current uplift: `{current.get('current_uplift')}`%",
        f"- Incumbent schedule SHA256: `{current.get('current_schedule_sha256')}`",
        f"- Independent reproductions: `{current.get('current_reproductions')}`, absolute diff `{current.get('reproduction_absolute_diff_m')}`",
        f"- `PHYSICAL_RUNNER_AVAILABLE=false`; reasons: `{'; '.join(capability.get('reasons', ()))}`",
        "- No incumbent, submission schedule, surrogate artifact, or Official CHDD source was modified.",
        "- No physical CHDD is inferred from surrogate output.",
        "",
        "## Campaign result",
        "",
        f"- Physical runs: **0** (blocked before execution).",
        f"- Physical failures: **0**; no fictitious physical result recorded.",
        f"- Surrogate/MAS screening runs completed: **{len(screen_rows)}**.",
        f"- Unique screen schedules: **{len({row.get('schedule_sha256') for row in screen_rows if row.get('schedule_sha256')})}**.",
        "- Screening values are provisional ranking signals only; promotion requires two identical Strict OPM replays.",
        "",
        "## Surrogate shortlist",
        "",
        "| Rank | Candidate | Source | Predicted CHDD | Delta | Uplift | Schedule |",
        "|---:|---|---|---:|---:|---:|---|",
    ]
    for rank, row in enumerate(ranked[:10], start=1):
        lines.append(
            f"| {rank} | `{row.get('candidate_id')}` | `{row.get('source')}` | "
            f"{row.get('predicted_best_chdd_m')} | {row.get('predicted_delta_chdd_m')} | "
            f"{row.get('predicted_uplift_percent')}% | `{row.get('schedule_path')}` |"
        )
    lines.extend(
        [
            "",
            "## Existing physical leaderboard",
            "",
            "| Rank | Candidate | Source | Official CHDD | Delta vs incumbent | Status |",
            "|---:|---|---|---:|---:|---|",
        ]
    )
    for row in sorted(physical_rows, key=lambda item: float(item.get("official_chdd_m") or float("-inf")), reverse=True):
        lines.append(
            f"| {row.get('rank', '')} | `{row.get('candidate_id')}` | `{row.get('source')}` | "
            f"{row.get('official_chdd_m')} | {row.get('delta_vs_incumbent_m')} | `{row.get('status')}` |"
        )
    lines.extend(
        [
            "",
            "## Physical queue and morning action",
            "",
            "The top screening schedules are exact parse-back schedules under `outputs/overnight_npv_campaign/` and are listed in `predicted_shortlist.csv`. They are **not** physical winners.",
            "",
            "1. Install or configure the pinned Strict OPM runner and verify capability.",
            "2. Re-check candidate syntax, known constraints, horizon, and schedule identity before each replay.",
            "3. Replay only the strongest diversified candidates; append results after every run.",
            "4. Require Replay #1 and Replay #2 identity before any human promotion review.",
            "",
            "## Final variables",
            "",
            "```text",
            f"PHYSICAL_RUNNER_AVAILABLE=false",
            f"CAMPAIGN_WALL_TIME={state.get('wall_time_seconds')} seconds",
            f"PHYSICAL_RUN_COUNT=0",
            f"PHYSICAL_FAILED_COUNT=0",
            f"CURRENT_INCUMBENT={current.get('candidate_id')}",
            f"CURRENT_CHDD={current.get('current_chdd')}",
            f"CURRENT_UPLIFT={current.get('current_uplift')}",
            f"BEST_PHYSICAL_CANDIDATE={current.get('candidate_id')}",
            f"BEST_PHYSICAL_CHDD={current.get('current_chdd')}",
            f"BEST_PHYSICAL_UPLIFT={current.get('current_uplift')}",
            "BEST_VERIFIED_CHALLENGER=NONE",
            "BEST_VERIFIED_CHDD=NONE",
            "BEST_VERIFIED_UPLIFT=NONE",
            "ADDITIONAL_CHDD_VS_CURRENT=0.0",
            "ADDITIONAL_UPLIFT_VS_CURRENT=0.0",
            f"BEST_DETERMINISTIC_CHDD={next((row.get('predicted_best_chdd_m') for row in ranked if row.get('source') == 'DETERMINISTIC'), 'NONE')} (PREDICTED_ONLY)",
            f"BEST_SURROGATE_SOURCED_CHDD={max((float(row.get('predicted_best_chdd_m')) for row in ranked if row.get('predicted_best_chdd_m') is not None), default=float('nan'))} (PREDICTED_ONLY)",
            f"BEST_OFFLINE_MAS_SOURCED_CHDD={next((row.get('predicted_best_chdd_m') for row in ranked if row.get('source') == 'OFFLINE_MAS'), 'NONE')} (PREDICTED_ONLY)",
            f"BEST_LIVE_MAS_SOURCED_CHDD={next((row.get('predicted_best_chdd_m') for row in ranked if row.get('source') == 'LIVE_MAS'), 'NONE')} (PREDICTED_ONLY)",
            "MAS_GENERATED_UNIQUE_PHYSICAL_IMPROVEMENT=UNVERIFIED",
            "REPLAY_1=NOT_RUN",
            "REPLAY_2=NOT_RUN",
            "SCHEDULE_SHA_STABLE=NOT_APPLICABLE",
            "AIOS_WINDOW_PASS=SCREENING_ONLY",
            "CONSTRAINTS_PASS=SCREENING_ONLY",
            "OFFICIAL_CHDD_PASS=NOT_RUN",
            "PROMOTION_RECOMMENDED=false",
            f"TOP_10_UNTESTED_CHALLENGERS={','.join(str(row.get('candidate_id')) for row in ranked[:10])}",
            "TOP_10_TESTED_CHALLENGERS=NONE_PHYSICAL_RUNNER_UNAVAILABLE",
            "PRODUCTION_SOURCE_CHANGED=false",
            "SURROGATE_ARTIFACT_CHANGED=false",
            "OFFICIAL_CHDD_CHANGED=false",
            "CURRENT_INCUMBENT_CHANGED=false",
            f"LOCAL_COMMIT_CREATED={state.get('local_commit_created')}",
            f"LOCAL_COMMIT_SHA={state.get('local_commit_sha')}",
            "```",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    CAMPAIGN_ROOT.mkdir(parents=True, exist_ok=True)
    SCREEN_OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    load_local_env(ROOT / ".env")
    settings = get_polza_settings()
    base = load_optimization_scenario(BASELINE_CONFIG)
    incumbent = load_current_physical_incumbent(ROOT)
    capability = check_strict_opm_capability().to_dict()
    physical_rows = _load_existing_physical_history()
    current_snapshot = _physical_snapshot(incumbent)
    live_available = bool(settings.api_key_configured)
    specs = _screen_specs(live_available)
    previous = _read_json(STATE_PATH, {})
    if not isinstance(previous, Mapping):
        previous = {}
    started_at = previous.get("started_at") or _now()
    start_clock = time.perf_counter()
    screen_rows = list(_read_json(TESTED_PATH, {}).get("screening", ()))
    completed = {str(item.get("spec_id")) for item in screen_rows if item.get("status") != "FAILED"}
    resume_noop = previous.get("status") == "screening_complete_physical_runner_unavailable" and all(
        spec.spec_id in completed for spec in specs
    )
    state: dict[str, Any] = {
        "schema_version": "aios.track2.overnight-npv-campaign.v1",
        "campaign_id": "aios-track2-overnight-npv-v1",
        "status": "screening_running",
        "started_at": started_at,
        "finished_at": None,
        "physical_runner_available": bool(capability.get("executable")),
        "physical_runs": 0,
        "physical_failed_count": 0,
        "screening_runs_completed": len(screen_rows),
        "screening_runs_planned": len(specs),
        "live_mas_available": live_available,
        "rollback_reference": {
            "git_head": _git("rev-parse", "HEAD"),
            "git_status": _git("status", "--short"),
            "current_incumbent": current_snapshot,
        },
        "incumbent": current_snapshot,
        "capability": capability,
        "completed_spec_ids": sorted(completed),
        "local_commit_created": False,
        "local_commit_sha": None,
        "wall_time_seconds": None,
    }
    _write_json(STATE_PATH, state)
    _write_physical_leaderboard(physical_rows, float(current_snapshot["current_chdd"]))

    for spec in specs:
        if spec.spec_id in completed:
            continue
        run_started = time.perf_counter()
        print(json.dumps({"event": "screen_start", "spec_id": spec.spec_id, "stage": spec.stage, "source": spec.source}, ensure_ascii=False), flush=True)
        try:
            scenario = _scenario_for(base, spec, settings)
            injection_intent = _time_window_intent(spec)
            result = optimize_scenario(
                scenario,
                injection_intent=injection_intent,
                collect_performance=True,
            )
            row = _summary(result, spec, run_started)
        except Exception as exc:  # one failed screen must not stop a resumable campaign
            row = {
                "spec_id": spec.spec_id,
                "stage": spec.stage,
                "source": spec.source,
                "run_id": f"overnight-{spec.spec_id}",
                "status": "FAILED",
                "mode": spec.mas_mode,
                "error_type": type(exc).__name__,
                "error": str(exc)[:500],
                "runtime_ms": (time.perf_counter() - run_started) * 1000.0,
                "physical_status": "NOT_RUN_PHYSICAL_RUNNER_UNAVAILABLE",
            }
        screen_rows.append(row)
        print(json.dumps({"event": "screen_finished", "spec_id": spec.spec_id, "status": row.get("status"), "predicted_best_chdd_m": row.get("predicted_best_chdd_m"), "runtime_ms": row.get("runtime_ms")}, ensure_ascii=False), flush=True)
        _write_json(TESTED_PATH, {"schema_version": "aios.track2.overnight-tested-candidates.v1", "screening": screen_rows, "physical": physical_rows})
        shortlist = [item for item in screen_rows if item.get("status") != "FAILED" and item.get("predicted_best_chdd_m") is not None]
        _write_shortlist(shortlist)
        _write_json(
            MAS_PATH,
            {
                "schema_version": "aios.track2.overnight-mas-hypotheses.v1",
                "live_mas_available": live_available,
                "plans": [
                    {
                        "spec_id": item.get("spec_id"),
                        "source": item.get("source"),
                        "stage": item.get("stage"),
                        "run_id": item.get("run_id"),
                        "mode": item.get("mode"),
                        "status": item.get("status"),
                        "intent_types": item.get("intent_types", []),
                        "allowed_events": item.get("allowed_events", []),
                        "candidate_wells": item.get("candidate_wells", []),
                        "schedule_sha256": item.get("schedule_sha256"),
                    }
                    for item in screen_rows
                    if item.get("source") in {"LIVE_MAS", "OFFLINE_MAS"}
                ],
            },
        )
        state["screening_runs_completed"] = len(screen_rows)
        state["completed_spec_ids"] = sorted(item.get("spec_id") for item in screen_rows if item.get("status") != "FAILED")
        state["last_completed_spec_id"] = spec.spec_id
        state["last_completed_status"] = row.get("status")
        state["wall_time_seconds"] = time.perf_counter() - start_clock
        _write_json(STATE_PATH, state)

    rejected = {
        "schema_version": "aios.track2.overnight-rejected-candidates.v1",
        "physical_runner_available": False,
        "physical_rejections": [
            row for row in physical_rows if row.get("official_chdd_m") is not None and float(row["official_chdd_m"]) <= float(current_snapshot["current_chdd"])
        ],
        "screening_failures": [row for row in screen_rows if row.get("status") == "FAILED"],
        "not_promoted": [
            "Every new screening schedule remains unverified because Strict OPM runner is unavailable.",
            "Surrogate predicted CHDD is not a physical rejection or promotion decision.",
        ],
    }
    _write_json(REJECTED_PATH, rejected)
    _write_json(TESTED_PATH, {"schema_version": "aios.track2.overnight-tested-candidates.v1", "screening": screen_rows, "physical": physical_rows})
    _write_shortlist([item for item in screen_rows if item.get("status") != "FAILED" and item.get("predicted_best_chdd_m") is not None])
    recorded_runtime_seconds = sum(float(item.get("runtime_ms") or 0.0) for item in screen_rows) / 1000.0
    campaign_wall_time = max(time.perf_counter() - start_clock, recorded_runtime_seconds)
    _write_json(
        STATS_PATH,
        {
            "schema_version": "aios.track2.overnight-runtime-stats.v1",
            "campaign_wall_time_seconds": campaign_wall_time,
            "physical_runner_available": False,
            "physical_run_count": 0,
            "physical_failed_count": 0,
            "screening_run_count": len(screen_rows),
            "screening_failed_count": sum(item.get("status") == "FAILED" for item in screen_rows),
            "screening_total_runtime_ms": sum(float(item.get("runtime_ms") or 0.0) for item in screen_rows),
            "screening_average_runtime_ms": (
                sum(float(item.get("runtime_ms") or 0.0) for item in screen_rows) / len(screen_rows)
                if screen_rows
                else 0.0
            ),
            "live_mas_available": live_available,
            "live_mas_runs": sum(item.get("source") == "LIVE_MAS" for item in screen_rows),
            "offline_mas_runs": sum(item.get("source") == "OFFLINE_MAS" for item in screen_rows),
            "surrogate_artifact_changed": False,
            "official_chdd_changed": False,
            "current_incumbent_changed": False,
        },
    )
    state["status"] = "screening_complete_physical_runner_unavailable"
    state["finished_at"] = previous.get("finished_at") if resume_noop else _now()
    state["wall_time_seconds"] = (
        max(float(previous.get("wall_time_seconds") or 0.0), recorded_runtime_seconds)
        if resume_noop
        else campaign_wall_time
    )
    _write_json(STATE_PATH, state)
    REPORT_PATH.write_text(
        _campaign_report(
            state=state,
            incumbent=incumbent,
            physical_rows=physical_rows,
            screen_rows=screen_rows,
            capability=capability,
        ),
        encoding="utf-8",
    )
    print(json.dumps({
        "status": state["status"],
        "physical_runner_available": False,
        "screening_runs": len(screen_rows),
        "screening_failed": sum(item.get("status") == "FAILED" for item in screen_rows),
        "campaign_wall_time_seconds": state["wall_time_seconds"],
        "current_incumbent": current_snapshot["candidate_id"],
        "current_chdd": current_snapshot["current_chdd"],
        "top_screened": sorted(
            (
                {"candidate_id": item.get("candidate_id"), "source": item.get("source"), "predicted_best_chdd_m": item.get("predicted_best_chdd_m")}
                for item in screen_rows
                if item.get("predicted_best_chdd_m") is not None
            ),
            key=lambda item: float(item["predicted_best_chdd_m"]),
            reverse=True,
        )[:5],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
