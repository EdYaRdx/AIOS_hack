from __future__ import annotations

import argparse
from dataclasses import asdict, replace
import json
import os
from pathlib import Path
from typing import Any, Mapping

from pydantic import BaseModel, ConfigDict

from aios_track2.api import build_status_payload, serve
from aios_track2.config import get_polza_settings
from aios_track2.data import ModelZScheduleParser
from aios_track2.demo import run_synthetic_demo
from aios_track2.mas.llm import LlmConfigurationError, LlmError, LlmOutputInvalid, LlmRequest, LlmResponse, PolzaLlmProvider
from aios_track2.mas.live import _tool
from aios_track2.mas.structured import StructuredOutputFailure, parse_structured_output, parse_with_repair
from aios_track2.paths import discover_repo_root
from aios_track2.runtime.search_presets import resolve_search_preset
from aios_track2.runtime import (
    ExperimentSpec,
    build_submission,
    check_artifacts,
    load_optimization_scenario,
    optimize_scenario,
    record_opm_replay,
    record_surrogate_run,
    run_experiment,
    run_full_horizon_acceptance,
    run_surrogate_acceptance,
    OPM_IMAGE,
    check_strict_opm_capability,
    run_strict_opm_replay,
    run_upstream_strict_opm_replay,
    PhysicalVerificationError,
    PhysicalVerificationService,
)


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
    optimize_parser = subparsers.add_parser("optimize", help="Run a scenario-driven optimization")
    optimize_parser.add_argument("--scenario", type=Path, required=True)
    optimize_parser.add_argument(
        "--search-preset",
        choices=("benchmark_narrow", "recommended_wide_16"),
        default=None,
        help="Apply a tested generator scope and discrete-candidate admission preset",
    )
    optimize_parser.add_argument(
        "--search-width",
        type=int,
        default=None,
        help="Override max_discrete_candidates while keeping the scenario well scope",
    )
    optimize_parser.add_argument(
        "--optimization-budget",
        type=int,
        default=None,
        help="Override total_evaluation_budget",
    )
    optimize_parser.add_argument("--collect-performance", action="store_true")
    serve_parser = subparsers.add_parser("serve", help="Start the local status and synthetic demo UI")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8000)
    serve_parser.add_argument("--output-root", type=Path, default=_repo_root() / "outputs")
    subparsers.add_parser("llm-smoke", help="Run an optional Polza live integration diagnostic")
    subparsers.add_parser("opm-capability", help="Inspect strict OPM prerequisites without running Flow")
    physical_parser = subparsers.add_parser(
        "verify-golden-physical",
        help="Verify the manifest-approved H14-001 incumbent with pinned strict OPM",
    )
    physical_parser.add_argument("--timeout-seconds", type=int, default=3 * 60 * 60)
    artifacts_parser = subparsers.add_parser("artifacts", help="Check externally delivered surrogate artifacts")
    artifacts_subparsers = artifacts_parser.add_subparsers(dest="artifact_action", required=True)
    artifacts_subparsers.add_parser("status", help="Show artifact installation and hash status")
    artifacts_subparsers.add_parser("verify", help="Verify all required artifact hashes")
    full_horizon_parser = subparsers.add_parser("full-horizon", help="Run the deterministic full Model Z scale acceptance")
    full_horizon_parser.add_argument("--provider", default="synthetic_mock", choices=("synthetic_mock", "team_surrogate"))
    full_horizon_parser.add_argument("--output-root", type=Path, default=_repo_root() / "outputs" / "runs")
    surrogate_accept_parser = subparsers.add_parser(
        "surrogate-accept", help="Validate an isolated surrogate artifact against the canonical product path"
    )
    surrogate_accept_parser.add_argument("--artifact-path", type=Path, required=True)
    surrogate_accept_parser.add_argument(
        "--scenario",
        type=Path,
        default=_repo_root() / "experiments" / "campaign" / "configs" / "baseline_real_initial_state_v1.json",
    )
    surrogate_accept_parser.add_argument(
        "--output-root", type=Path, default=_repo_root() / "outputs" / "surrogate_acceptance"
    )
    package_parser = subparsers.add_parser("package", help="Build a deterministic secret-safe submission package")
    package_parser.add_argument("--output", type=Path, default=_repo_root() / "outputs" / "submission.zip")
    package_parser.add_argument("--include-artifact", type=Path, default=None)
    audit_parser = subparsers.add_parser(
        "chdd-audit", help="Audit explicit CHDD basis, decomposition, and replay status in a run report"
    )
    audit_parser.add_argument("--report", type=Path, required=True)
    experiment_parser = subparsers.add_parser("experiment", help="Run one reproducible experiment record")
    experiment_parser.add_argument("--scenario", type=Path, required=True)
    experiment_parser.add_argument("--experiment-id", required=True)
    experiment_parser.add_argument("--provider", default="synthetic_mock")
    experiment_parser.add_argument("--seed", type=int, default=None)
    experiment_parser.add_argument("--budget", type=int, default=None)
    experiment_parser.add_argument("--profile", default=None)
    experiment_parser.add_argument("--mas", action="store_true")
    experiment_parser.add_argument("--output-root", type=Path, default=_repo_root() / "outputs" / "experiments")
    replay_parser = subparsers.add_parser("replay-opm", help="Run an explicitly configured strict OPM replay lane")
    replay_parser.add_argument("--schedule", type=Path, required=True)
    replay_parser.add_argument("--output", type=Path, default=_repo_root() / "experiments" / "campaign" / "replays" / "latest.json")
    replay_parser.add_argument("--runner-command", default=None, help="Command template containing {schedule} and {result}")
    replay_parser.add_argument(
        "--pipeline",
        choices=("upstream", "external"),
        default="upstream",
        help="Pinned upstream pipeline by default; use external only for the legacy runner boundary",
    )
    replay_parser.add_argument("--source-root", type=Path, default=None)
    replay_parser.add_argument("--base-schedule", type=Path, default=None)
    replay_parser.add_argument("--working-root", type=Path, default=None)
    replay_parser.add_argument("--baseline-record", type=Path, default=None)
    replay_parser.add_argument("--baseline-labels", type=Path, default=None)
    replay_parser.add_argument("--candidate-id", default=None)
    replay_parser.add_argument("--womt-source", choices=("well_volume", "completion_volume"), default="well_volume")
    replay_parser.add_argument("--months", type=int, default=12)
    replay_parser.add_argument("--docker-image", default=OPM_IMAGE)
    replay_parser.add_argument("--timeout-seconds", type=int, default=3 * 60 * 60)
    replay_parser.add_argument("--simulator-name", default="strict-opm-flow")
    replay_parser.add_argument("--simulator-version", default="2026.04")
    replay_parser.add_argument("--campaign-root", type=Path, default=_repo_root() / "experiments" / "campaign")
    replay_parser.add_argument("--experiment-id", default=None)
    replay_parser.add_argument("--cycle", type=int, default=None)
    replay_parser.add_argument("--hypothesis-id", default="OPM-REPLAY")
    replay_parser.add_argument("--verdict", choices=("KEEP", "REJECT", "INCONCLUSIVE", "BLOCKED"), default="KEEP")
    replay_parser.add_argument("--parent-incumbent", default=None)
    replay_parser.add_argument("--surrogate-record", type=Path, default=None)
    campaign_record_parser = subparsers.add_parser("campaign-record", help="Record a secret-free surrogate run in the campaign ledger")
    campaign_record_parser.add_argument("--run-report", type=Path, required=True)
    campaign_record_parser.add_argument("--experiment-id", required=True)
    campaign_record_parser.add_argument("--cycle", type=int, required=True)
    campaign_record_parser.add_argument("--hypothesis-id", default="CONTROL")
    campaign_record_parser.add_argument("--verdict", choices=("KEEP", "REJECT", "INCONCLUSIVE", "BLOCKED"), default="KEEP")
    campaign_record_parser.add_argument("--parent-incumbent", default=None)
    campaign_record_parser.add_argument("--set-baseline", action="store_true")
    campaign_record_parser.add_argument("--campaign-root", type=Path, default=_repo_root() / "experiments" / "campaign")
    campaign_replay_parser = subparsers.add_parser("campaign-record-replay", help="Record a strict OPM replay in the campaign ledger")
    campaign_replay_parser.add_argument("--replay-record", type=Path, required=True)
    campaign_replay_parser.add_argument("--experiment-id", required=True)
    campaign_replay_parser.add_argument("--cycle", type=int, required=True)
    campaign_replay_parser.add_argument("--hypothesis-id", default="OPM-REPLAY")
    campaign_replay_parser.add_argument("--verdict", choices=("KEEP", "REJECT", "INCONCLUSIVE", "BLOCKED"), default="KEEP")
    campaign_replay_parser.add_argument("--parent-incumbent", default=None)
    campaign_replay_parser.add_argument("--surrogate-record", type=Path, default=None)
    campaign_replay_parser.add_argument("--campaign-root", type=Path, default=_repo_root() / "experiments" / "campaign")
    args = parser.parse_args(argv)

    if args.command == "status":
        payload = build_status_payload()
    elif args.command == "inspect-model-z":
        payload = _inspect_model_z(args.path)
    elif args.command == "demo":
        payload = run_synthetic_demo(args.output_root)
    elif args.command == "optimize":
        scenario = load_optimization_scenario(args.scenario)
        if args.search_preset is not None:
            scenario = replace(
                scenario,
                optimizer=resolve_search_preset(args.search_preset).apply(scenario.optimizer),
            )
        elif args.search_width is not None:
            scenario = replace(
                scenario,
                optimizer=replace(scenario.optimizer, max_discrete_candidates=args.search_width),
            )
        if args.optimization_budget is not None:
            scenario = replace(
                scenario,
                optimizer=replace(scenario.optimizer, total_evaluation_budget=args.optimization_budget),
            )
        result = optimize_scenario(
            scenario,
            collect_performance=args.collect_performance,
            search_preset=args.search_preset,
        )
        payload = result.payload
    elif args.command == "llm-smoke":
        payload, code = _llm_smoke()
        print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
        return code
    elif args.command == "opm-capability":
        payload = check_strict_opm_capability(_repo_root()).to_dict()
        print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
        return 0 if payload["STRICT_OPM_EXECUTABLE"] else 2
    elif args.command == "verify-golden-physical":
        try:
            payload = PhysicalVerificationService(_repo_root()).verify_golden(
                timeout_seconds=args.timeout_seconds,
            ).to_dict()
        except PhysicalVerificationError as exc:
            payload = {"status": "INVALID", "failure_code": exc.code, "failure_reason": str(exc)}
        print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
        return 0 if payload.get("status") == "SUCCEEDED" else 2
    elif args.command == "artifacts":
        try:
            payload = check_artifacts(_repo_root())
        except ValueError as exc:
            payload = {"status": "INVALID", "detail": str(exc), "required_ready": False}
        print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
        return 0 if payload.get("required_ready", False) else 2
    elif args.command == "full-horizon":
        payload = run_full_horizon_acceptance(output_root=args.output_root, provider_type=args.provider)
    elif args.command == "surrogate-accept":
        payload = run_surrogate_acceptance(
            args.artifact_path,
            repo_root=_repo_root(),
            scenario_path=args.scenario,
            output_root=args.output_root,
        )
    elif args.command == "package":
        payload = build_submission(output=args.output, include_artifact=args.include_artifact).to_dict()
    elif args.command == "chdd-audit":
        from aios_track2.runtime import audit_report

        payload = audit_report(args.report)
        print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
        return 0 if payload.get("valid") else 2
    elif args.command == "experiment":
        payload = run_experiment(
            ExperimentSpec(
                args.experiment_id,
                args.scenario,
                provider=args.provider,
                seed=args.seed,
                budget=args.budget,
                profile=args.profile,
                mas_enabled=args.mas,
                output_root=args.output_root,
            )
        )
    elif args.command == "replay-opm":
        if args.pipeline == "external":
            result = run_strict_opm_replay(
                args.schedule,
                args.output,
                runner_command=args.runner_command,
                simulator_name=args.simulator_name,
                simulator_version=args.simulator_version,
            )
        else:
            if args.runner_command:
                parser.error("--runner-command requires --pipeline external")
            result = run_upstream_strict_opm_replay(
                args.schedule,
                args.output,
                source_root=args.source_root,
                base_schedule=args.base_schedule,
                working_root=args.working_root,
                baseline_record_path=args.baseline_record,
                baseline_labels_path=args.baseline_labels,
                candidate_id=args.candidate_id,
                womt_source=args.womt_source,
                months=args.months,
                docker_image=args.docker_image,
                simulator_name=args.simulator_name,
                simulator_version=args.simulator_version,
                timeout_seconds=args.timeout_seconds,
            )
        payload = result.to_dict()
        campaign_args = (args.experiment_id, args.cycle)
        if any(value is not None for value in campaign_args):
            if not all(value is not None for value in campaign_args):
                parser.error("--experiment-id and --cycle must be supplied together")
            payload["campaign_record"] = record_opm_replay(
                args.output,
                campaign_root=args.campaign_root,
                experiment_id=args.experiment_id,
                cycle=args.cycle,
                hypothesis_id=args.hypothesis_id,
                verdict=args.verdict,
                parent_incumbent=args.parent_incumbent,
                surrogate_record_path=args.surrogate_record,
            )
        print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
        return 0 if result.success else 2 if result.failure_code and result.failure_code.startswith(("OPM_", "STRICT_OPM", "RUNNER", "SCHEDULE")) else 1
    elif args.command == "campaign-record":
        payload = record_surrogate_run(
            args.run_report,
            campaign_root=args.campaign_root,
            experiment_id=args.experiment_id,
            cycle=args.cycle,
            hypothesis_id=args.hypothesis_id,
            verdict=args.verdict,
            parent_incumbent=args.parent_incumbent,
            set_baseline=args.set_baseline,
        )
    elif args.command == "campaign-record-replay":
        payload = record_opm_replay(
            args.replay_record,
            campaign_root=args.campaign_root,
            experiment_id=args.experiment_id,
            cycle=args.cycle,
            hypothesis_id=args.hypothesis_id,
            verdict=args.verdict,
            parent_incumbent=args.parent_incumbent,
            surrogate_record_path=args.surrogate_record,
        )
    else:
        serve(host=args.host, port=args.port, output_root=args.output_root)
        return 0
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
    if args.command == "surrogate-accept" and payload.get("recommendation") == "REJECT":
        return 2
    return 0


def _llm_smoke() -> tuple[dict[str, Any], int]:
    settings = get_polza_settings()
    if not settings.api_key_configured:
        return {
            "status": "SKIPPED",
            "reason": "POLZA_API_KEY is not configured",
            "secret_exposed": False,
        }, 0
    model = settings.model
    route = settings.provider
    routing_mode = settings.routing_mode
    allow_fallbacks = settings.allow_fallbacks
    try:
        provider = PolzaLlmProvider()
        models = provider.list_models()
        model_items = models.get("data", ()) if isinstance(models, dict) else ()
        model_available = not model_items or any(
            isinstance(item, dict) and item.get("id") == model for item in model_items
        )
        if not model_available:
            return {
                "status": "FAILED",
                "model": model,
                "requested_provider_route": route,
                "model_available": False,
                "checks": {
                    "config_loaded": True,
                    "model_available": False,
                },
                "secret_exposed": False,
            }, 1

        tool = _tool("smoke_echo", "Return the supplied text.", {"text": {"type": "string"}})
        schema = SmokePayload.model_json_schema()
        responses = []
        simple_response = _smoke_complete(
            provider,
            model=model,
            route=route,
            routing_mode=routing_mode,
            allow_fallbacks=allow_fallbacks,
            messages=(
                {"role": "system", "content": "Reply with a short health-check response."},
                {"role": "user", "content": "Reply with OK."},
            ),
        )
        responses.append(simple_response)
        simple_completed = bool(simple_response.content and simple_response.content.strip())

        structured_response, structured_result = _smoke_structured_call(
            provider,
            model=model,
            route=route,
            routing_mode=routing_mode,
            allow_fallbacks=allow_fallbacks,
            messages=(
                {"role": "system", "content": "Return only the requested JSON object."},
                {"role": "user", "content": "Return exactly {\"ok\":true}."},
            ),
            response_schema=schema,
            responses=responses,
        )

        tool_response = _smoke_complete(
            provider,
            model=model,
            route=route,
            routing_mode=routing_mode,
            allow_fallbacks=allow_fallbacks,
            messages=(
                {"role": "system", "content": "Use the supplied tool exactly once; do not answer yet."},
                {"role": "user", "content": "Call smoke_echo with text 'ok'."},
            ),
            tools=(tool,),
        )
        responses.append(tool_response)
        if len(tool_response.tool_calls) != 1:
            raise LlmOutputInvalid("smoke tool-call response did not contain exactly one tool call")
        call = tool_response.tool_calls[0]
        if call.name != "smoke_echo" or call.arguments.get("text") != "ok":
            raise LlmOutputInvalid("smoke tool-call response did not match smoke_echo contract")

        continuation_messages = [
            {"role": "system", "content": "Return only the requested JSON object after the tool result."},
            {"role": "user", "content": "Complete the smoke test."},
            {
                "role": "assistant",
                "content": tool_response.content or "",
                "tool_calls": [
                    {
                        "id": call.call_id,
                        "type": "function",
                        "function": {
                            "name": call.name,
                            "arguments": json.dumps(dict(call.arguments), separators=(",", ":")),
                        },
                    }
                ],
            },
            {
                "role": "tool",
                "tool_call_id": call.call_id,
                "name": call.name,
                "content": json.dumps({"text": call.arguments["text"]}, separators=(",", ":")),
            },
        ]
        continuation_response, continuation_result = _smoke_structured_call(
            provider,
            model=model,
            route=route,
            routing_mode=routing_mode,
            allow_fallbacks=allow_fallbacks,
            messages=tuple(continuation_messages),
            response_schema=schema,
            responses=responses,
        )

        reported_routes = [response.provider_route for response in responses if response.provider_route]
        reported_provider_routes = [
            response.reported_provider_route for response in responses if response.reported_provider_route
        ]
        reported_models = [response.model for response in responses if response.model]
        provider_statuses = [response.provider_match_status for response in responses]
        provider_verification_status = "reported" if reported_provider_routes else "unverified"
        provider_match_status = (
            "fallback"
            if any(response.fallback_used for response in responses)
            else "matched"
            if provider_statuses and all(status == "matched" for status in provider_statuses)
            else "unverified"
        )
        provenance_ok = bool(reported_provider_routes) if routing_mode == "auto" else provider_match_status == "matched"
        all_checks_passed = all(
            (
                simple_completed,
                bool(structured_response.content),
                bool(tool_response.tool_calls),
                bool(continuation_response.content),
                provenance_ok,
            )
        )
        return {
            "status": "PASSED" if all_checks_passed else "FAILED",
            "model": reported_models[-1] if reported_models else model,
            "requested_model": model,
            "actual_model": reported_models[-1] if reported_models else model,
            "routing_mode": routing_mode,
            "configured_provider_route": route,
            "requested_provider_route": route if routing_mode == "strict" else None,
            "reported_provider_route": reported_provider_routes[-1] if reported_provider_routes else None,
            "actual_provider_route": reported_routes[-1] if reported_routes else None,
            "provider_verification_status": provider_verification_status,
            "provider_match_status": provider_match_status,
            "fallback_allowed": allow_fallbacks,
            "model_available": model_available,
            "structured_response": bool(structured_response.content),
            "tool_calling": bool(tool_response.tool_calls),
            "tool_result_return": bool(continuation_response.content),
            "schema_validation": True,
            "checks": {
                "config_loaded": True,
                "model_available": model_available,
                "simple_completion": simple_completed,
                "structured_json": True,
                "tool_calling": True,
                "tool_result_continuation": True,
                "schema_validation": True,
                "provider_provenance": provider_verification_status,
            },
            "usage": continuation_response.usage.to_dict(),
            "usage_by_stage": [response.usage.to_dict() for response in responses],
            "latency_ms_by_stage": [response.latency_ms for response in responses],
            "fallback_used": any(response.fallback_used for response in responses),
            "network_retries": sum(response.network_retry_count for response in responses),
            "structured_repairs": int(structured_result.repair_attempted) + int(continuation_result.repair_attempted),
            "secret_exposed": False,
        }, 0 if model_available and all_checks_passed else 1
    except LlmConfigurationError as exc:
        return {"status": "SKIPPED", "reason": str(exc), "secret_exposed": False}, 0
    except LlmError as exc:
        payload = {"status": "FAILED", "code": exc.code, "message": str(exc), "secret_exposed": False}
        if exc.details:
            payload["details"] = exc.details
        if exc.network_retry_count:
            payload["network_retries"] = exc.network_retry_count
        return payload, 1
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        return {"status": "FAILED", "code": "LLM_SMOKE_INVALID_RESPONSE", "message": str(exc), "secret_exposed": False}, 1


def _smoke_complete(
    provider: PolzaLlmProvider,
    *,
    model: str,
    route: str,
    routing_mode: str,
    allow_fallbacks: bool,
    messages: tuple[Mapping[str, Any], ...],
    response_schema: Mapping[str, Any] | None = None,
    tools: tuple[Mapping[str, Any], ...] = (),
) -> LlmResponse:
    return provider.complete(
        LlmRequest(
            messages=messages,
            model=model,
            provider_route=route,
            allow_fallbacks=allow_fallbacks,
            temperature=0.0,
            reasoning="low",
            max_output_tokens=128,
            timeout_seconds=15.0,
            response_schema=response_schema,
            tools=tools,
            routing_mode=routing_mode,
        )
    )


def _validate_smoke_json(content: str | None, schema: Mapping[str, Any]) -> dict[str, Any]:
    try:
        parsed = parse_structured_output(SmokePayload, content)
    except StructuredOutputFailure as exc:
        raise LlmOutputInvalid("smoke structured response did not match the local schema", details=exc.to_dict()) from exc
    if not parsed.ok:
        raise LlmOutputInvalid("smoke structured response did not match the local schema")
    return parsed.model_dump(mode="json")


class SmokePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ok: bool


def _smoke_structured_call(
    provider: PolzaLlmProvider,
    *,
    model: str,
    route: str,
    routing_mode: str,
    allow_fallbacks: bool,
    messages: tuple[Mapping[str, Any], ...],
    response_schema: Mapping[str, Any],
    responses: list[LlmResponse],
) -> tuple[LlmResponse, Any]:
    response = _smoke_complete(
        provider,
        model=model,
        route=route,
        routing_mode=routing_mode,
        allow_fallbacks=allow_fallbacks,
        messages=messages,
        response_schema=response_schema,
    )
    responses.append(response)
    final_response = response

    def repair_content(raw_output: str, schema: Mapping[str, Any], validation_error: str) -> str | None:
        nonlocal final_response
        final_response = _smoke_complete(
            provider,
            model=model,
            route=route,
            routing_mode=routing_mode,
            allow_fallbacks=allow_fallbacks,
            messages=(
                *messages,
                {"role": "assistant", "content": raw_output},
                {
                    "role": "user",
                    "content": (
                        "Return ONLY corrected JSON matching the schema.\n"
                        f"Schema: {json.dumps(schema, sort_keys=True, separators=(',', ':'))}\n"
                        f"Validation error: {validation_error}"
                    ),
                },
            ),
            response_schema=response_schema,
        )
        responses.append(final_response)
        return final_response.content

    try:
        result = parse_with_repair(
            SmokePayload,
            response.content,
            schema=response_schema,
            repair=repair_content,
            finish_reason=response.finish_reason,
        )
    except StructuredOutputFailure as exc:
        raise LlmOutputInvalid("smoke structured response did not match the local schema", details=exc.to_dict()) from exc
    if not result.value.ok:
        raise LlmOutputInvalid("smoke structured response did not match the local schema")
    return final_response, result


if __name__ == "__main__":
    raise SystemExit(main())
