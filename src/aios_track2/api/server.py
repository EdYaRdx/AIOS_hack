from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from dataclasses import replace
import json
import logging
from pathlib import Path
import re
from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from aios_track2.demo import run_synthetic_demo
from aios_track2.config import get_polza_settings
from aios_track2.economics import OfficialChddAdapter
from aios_track2.runtime import (
    ArtifactConfig,
    MasConfig,
    ProviderConfig,
    load_optimization_scenario,
    optimize_scenario,
    trajectory_provider_catalog,
    build_readiness_snapshot,
)
from aios_track2.runtime.explanation import build_scenario_inspector
from aios_track2.paths import discover_repo_root
from aios_track2.runtime.search_presets import (
    SEARCH_PRESETS,
    SearchPreset,
    infer_search_preset,
    resolve_search_preset,
)
from aios_track2.mas.llm import (
    LlmConfigurationError,
    LlmError,
    LlmOutputInvalid,
    LlmProviderUnavailable,
)
from aios_track2.simulator import ProviderUnavailableError, UnavailableModelZTruthEngine


logger = logging.getLogger(__name__)


def _public_provider_item(item: dict[str, Any], repo_root: str | Path) -> dict[str, Any]:
    """Keep local artifact locations out of the browser-facing provider catalog."""
    root = Path(repo_root).resolve()
    result = dict(item)
    artifact_path = result.get("artifact_path")
    if artifact_path:
        public_path = _public_repo_relative_path(artifact_path, root)
        if public_path is not None:
            result["artifact_path"] = public_path
        else:
            result["artifact_path"] = None
    artifact_paths = result.get("artifact_paths")
    if isinstance(artifact_paths, list):
        public_paths = []
        for value in artifact_paths:
            public_paths.append(_public_repo_relative_path(value, root) or "<external-artifact>")
        result["artifact_paths"] = public_paths
    return result


def _public_repo_relative_path(value: object, root: Path) -> str | None:
    try:
        path = Path(str(value)).expanduser()
        if not path.is_absolute():
            path = root / path
        return path.resolve().relative_to(root).as_posix()
    except (OSError, RuntimeError, TypeError, ValueError):
        return None


def build_status_payload() -> dict[str, Any]:
    snapshot = build_readiness_snapshot()
    simulator = UnavailableModelZTruthEngine().status()
    chdd = OfficialChddAdapter()
    polza = get_polza_settings()
    root = discover_repo_root()
    surrogate = next(
        _public_provider_item(item, root)
        for item in trajectory_provider_catalog(root)
        if item["type"] == "team_surrogate"
    )
    return {
        "project": "AIOS Hackathon Track 2",
        "implementation_status": "COMPLETE_WITH_EXTERNAL_BLOCKERS",
        "readiness": snapshot.to_dict(),
        "official_chdd": {"available": True, "version": chdd.official_version},
        "model_z_high_fidelity": {
            "available": simulator.available,
            "authoritative": simulator.authoritative,
            "blocker_id": simulator.blocker_id,
            "detail": simulator.detail,
        },
        "demo": "SYNTHETIC/MOCK only",
        "kt2_demo": "provisional surrogate available when the local artifact is installed; not Model Z verified",
        "live_llm": {
            "provider": "polza",
            "configured": polza.api_key_configured,
            "model": polza.model,
            "provider_route": polza.provider,
            "routing_mode": polza.routing_mode,
            "allow_fallbacks": polza.allow_fallbacks,
        },
        "team_surrogate": surrogate,
        "flags": dict(snapshot.flags),
    }


def _html() -> bytes:
    polza = get_polza_settings()
    return """<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>AIOS Track 2 Experiments</title>
<style>
:root{font-family:Inter,system-ui,sans-serif;color:#18222b;background:#f5f7f8}body{margin:0}main{max-width:1280px;margin:0 auto;padding:28px 20px 56px}h1{margin:0 0 8px;font-size:28px}h2{font-size:18px;margin:0 0 16px}section{margin-top:22px}.warning{padding:14px 16px;border-left:4px solid #c43d28;background:#fff0ec;font-weight:650}.reference{margin-top:10px;padding:10px 12px;border-left:4px solid #176b63;background:#eaf5f3;font-size:13px}.provenance{margin-top:12px;padding:10px 12px;background:#eef2f3;font-size:13px;line-height:1.5}.controls{display:grid;grid-template-columns:repeat(4,minmax(150px,1fr));gap:14px;align-items:end}label{display:grid;gap:6px;font-size:13px;font-weight:650}select,input,button{font:inherit;min-height:38px;border:1px solid #bdc7cd;border-radius:5px;background:#fff;padding:8px 10px}button{background:#176b63;color:white;border-color:#176b63;font-weight:700;cursor:pointer}button:disabled{opacity:.55;cursor:wait}.status{margin-top:14px;font-size:13px}.metrics{display:grid;grid-template-columns:repeat(5,minmax(130px,1fr));gap:10px}.metric{background:white;border:1px solid #dce3e7;padding:14px}.metric strong{display:block;font-size:22px;margin-top:5px}.badges{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}.badge{padding:6px 9px;border-radius:12px;background:#e5ecee;font-size:12px}.badge.ok{background:#d9f0e5;color:#12583f}.badge.no{background:#ffe1db;color:#82271b}table{border-collapse:collapse;width:100%;background:#fff;font-size:13px}th,td{text-align:left;border-bottom:1px solid #e3e8ea;padding:9px 8px;vertical-align:top}th{background:#edf2f3;font-weight:700}.split{display:grid;grid-template-columns:1fr 1fr;gap:18px}pre{margin:0;background:#162127;color:#e6eff0;padding:14px;overflow:auto;max-height:360px;font-size:12px}.muted{color:#5e6d74}@media(max-width:800px){.controls,.metrics,.split{grid-template-columns:1fr 1fr}}@media(max-width:520px){main{padding:20px 12px}.controls,.metrics,.split{grid-template-columns:1fr}}
</style></head><body><main>
<h1>AIOS Track 2 experiment console</h1>
<div class='warning'>DEVELOPMENT / PROVISIONAL RUN: surrogate predictions are not strict OPM verified and are not submission NPV.</div>
<div class='reference'>Canonical physical reference: strict OPM + Official CHDD = 11773.948156824054; confirmed strict-OPM uplift = 0.0%.</div>
<section><h2>Run controls</h2><div class='controls'>
<label>Scenario<select id='scenario'></select></label><label>Trajectory provider<select id='provider'></select></label>
<label>MAS<select id='mas'><option value='false'>OFF</option><option value='true'>ON</option></select></label>
<label>LLM model<input id='model' value='deepseek/deepseek-v4-flash-0731' readonly></label>
<label>LLM provider<input id='llm-provider' value='fireworks' readonly></label><label>Seed<input id='seed' type='number' value='42'></label>
<label>Optimization budget<input id='budget' type='number' min='1' value='256'></label><label>Search preset<select id='search-preset'><option value='benchmark_narrow'>Benchmark / Narrow (frozen Phase-10)</option><option value='recommended_wide_16'>Recommended Wide-16 (evidence)</option></select></label><label>Search width / max discrete candidates (effective)<input id='search-width' type='number' min='1' max='256' value='2'></label><label>Search profile<select id='search-profile'><option value='normal' selected>Normal</option><option value='conservative'>Conservative</option><option value='wide'>Wide</option></select></label><button id='run'>Run experiment</button>
</div><div class='status' id='status'>Ready</div></section>
<section><h2>Scenario inspector</h2><pre id='scenario-inspector'>Loading...</pre></section>
<section id='result' hidden><h2>Result summary</h2><div class='metrics'><div class='metric'>Predicted baseline CHDD<strong id='baseline'>-</strong></div><div class='metric'>Predicted optimized CHDD<strong id='optimized'>-</strong></div><div class='metric'>Predicted delta CHDD<strong id='delta'>-</strong></div><div class='metric'>Predicted uplift %<strong id='uplift'>-</strong></div><div class='metric'>Runtime<strong id='runtime'>-</strong></div></div><p class='provenance' id='run-provenance'></p><div class='badges' id='badges'></div><p class='muted' id='provider-status'></p><p class='muted' id='search-accounting'></p><p class='muted' id='warning'></p><pre id='explanation'></pre><p><a id='download' href='#'>Download wells_schedule.inc</a></p></section>
<section id='economics' hidden><h2>Economic basis and replay</h2><p class='muted' id='economic-summary'></p><pre id='economic-details'></pre></section>
<section id='candidates' hidden><h2>Top candidates</h2><table><thead><tr><th>Rank</th><th>Candidate</th><th>CHDD</th><th>Delta</th><th>Search</th><th>Validation</th><th>Trajectory</th><th>Changes</th></tr></thead><tbody id='candidate-body'></tbody></table></section>
<section id='trace' hidden><h2>MAS trace</h2><div class='split'><pre id='trace-data'></pre><pre id='diagnostics'></pre></div></section>
<section><h2>Run history</h2><table><thead><tr><th>Run</th><th>Time</th><th>Scenario</th><th>Provider</th><th>MAS</th><th>LLM</th><th>Profile</th><th>Seed</th><th>Budget</th><th>Preset</th><th>Width</th><th>Pred. baseline CHDD</th><th>Pred. best CHDD</th><th>Pred. delta CHDD</th><th>Runtime</th><th>Validation</th></tr></thead><tbody id='history-body'></tbody></table></section>
<script>
const $=id=>document.getElementById(id); const fmt=v=>v===null||v===undefined?'-':typeof v==='number'?v.toFixed(2):v;
async function get(url,options){const r=await fetch(url,options);const p=await r.json();if(!r.ok)throw new Error(p.detail?.message||p.detail||'Request failed');return p}
function scenarioLabel(x){return x.label||x.id}
const SEARCH_PRESET_DEFAULTS={benchmark_narrow:{label:'Benchmark / Narrow',width:2},recommended_wide_16:{label:'Recommended Wide-16',width:16}}
function applySearchPreset(id){const preset=SEARCH_PRESET_DEFAULTS[id];if(preset)$('search-width').value=preset.width}
async function load(){const [scenarios,providers]=await Promise.all([get('/api/scenarios'),get('/api/providers')]);$('scenario').innerHTML=scenarios.map(x=>`<option value='${x.id}'>${scenarioLabel(x)}</option>`).join('');$('provider').innerHTML=providers.map(x=>`<option value='${x.type}' ${x.available?'':'disabled'}>${x.type}${x.available?'':' (unavailable)'}</option>`).join('');$('scenario').onchange=inspector;$('search-preset').onchange=()=>applySearchPreset($('search-preset').value);await inspector();await history()}
async function inspector(){const p=await get('/api/scenarios/'+encodeURIComponent($('scenario').value));const providerOption=[...$('provider').options].find(x=>x.value===p.provider&&!x.disabled);if(providerOption)$('provider').value=p.provider;const preset=p.recommended_search_preset||'benchmark_narrow';$('search-preset').value=preset;applySearchPreset(preset);$('scenario-inspector').textContent=JSON.stringify(p,null,2)}
function badge(name,value){return `<span class='badge ${value?'ok':'no'}'>${name}: ${value?'YES':'NO'}</span>`}
function render(p){$('result').hidden=false;$('economics').hidden=false;$('candidates').hidden=false;$('trace').hidden=false;$('baseline').textContent=fmt(p.baseline_npv_m);$('optimized').textContent=fmt(p.optimized_npv_m);$('delta').textContent=fmt(p.delta_npv_m);$('uplift').textContent=fmt(p.uplift_percent);$('runtime').textContent=fmt(p.runtime_ms)+' ms';const inspector=p.scenario_inspector||{};const horizon=inspector.optimization_horizon||{};const initial=inspector.initial_state||{};const artifact=p.provider_status?.artifact||{};const canonical=p.scenario_id==='baseline-real-initial-state-v1';$('run-provenance').textContent=[`Scenario: ${canonical?'Canonical 224-month benchmark':'Quick Demo / smoke'}`,`Horizon: ${horizon.months||'-'} months`,`Initial state: ${canonical?'real state '+(initial.date||'2007-01-01'):'demo initial state'}`,`Wells: ${inspector.well_count||'-'}`,`Trajectory: ${p.trajectory_provider||'-'}`,`Surrogate artifact: ${artifact.artifact_id||'-'}`,`Economic authority: ${p.economic_authority||p.official_chdd_authority||'Official CHDD'}`,`Value status: ${p.optimized_economic_value_status||'predicted, unverified'}`].join(' | ');$('badges').innerHTML=[badge('Trajectory Validated',p.trajectory_validated),badge('Search Feasible',p.search_feasible),badge('Validation Ready',p.validation_ready),badge('Surrogate Loaded',p.team_surrogate_provider_ready),badge('High Fidelity Verified',p.high_fidelity_verified)].join('');$('provider-status').textContent=[p.trajectory_provider||'-',artifact.artifact_id,artifact.dataset_version,artifact.fidelity,artifact.device].filter(Boolean).join(' | ');const accounting=p.optimizer_diagnostics?.budget_accounting||{};const candidateWells=accounting.candidate_wells_considered||[];const preset=accounting.search_preset||'custom';$('search-accounting').textContent=Object.keys(accounting).length?[`Search preset: ${SEARCH_PRESET_DEFAULTS[preset]?.label||preset}`,`Candidate wells considered: ${candidateWells.length?candidateWells.join(', '):'field-wide / none explicit'}`,`Budget requested/effective: ${accounting.requested_evaluation_budget}/${accounting.effective_evaluation_budget}`,`raw/unique/admitted: ${accounting.generated_candidates}/${accounting.unique_candidates_after_dedup}/${accounting.candidates_admitted_to_evaluation}`,`baseline/challenger evaluations: ${accounting.baseline_evaluations}/${accounting.evaluated_challengers}`,`surrogate/Official CHDD calls: ${accounting.surrogate_calls}/${accounting.official_chdd_calls}`,`beam/iterations: ${accounting.beam_width}/${accounting.iterations}`,`discrete cap/selected wells: ${accounting.max_discrete_candidates}/${accounting.max_selected_wells}`,`budget exhausted: ${accounting.budget_exhausted?'YES':'NO'}`].join(' | '):'';$('warning').textContent=(p.warnings||[]).join(' ');$('explanation').textContent=JSON.stringify({decision:p.decision_explanation,changes:p.candidate_change_summary,constraints:p.constraint_summary},null,2);const economics=p.economics||{};const physical=economics.physical||{};const replay=p.replay||{};$('economic-summary').textContent=[`Predicted CHDD: ${fmt(p.optimized_npv_m)} (Official CHDD on provider trajectory)`,`Physical reference: ${fmt(physical.baseline?.chdd_m)} (${physical.status||'reference only'})`,`Replay: ${replay.semantic_status||'unknown'}`,`Physical candidate replay: ${replay.physical_replay_verified?'YES':'NO'}`].join(' | ');$('economic-details').textContent=JSON.stringify({predicted:economics.predicted,reference:economics.reference,decomposition:economics.decomposition,replay:replay},null,2);$('download').href='/api/runs/'+encodeURIComponent(p.run_id)+'/schedule';$('candidate-body').innerHTML=(p.top_candidates||[]).map((x,i)=>`<tr><td>${i+1}</td><td>${x.candidate_id}</td><td>${fmt(x.predicted_chdd_m)}</td><td>${fmt(x.delta_chdd_m)}</td><td>${x.search_feasible?'YES':'NO'}</td><td>${x.validation_ready?'YES':'NO'}</td><td>${x.trajectory_provider||'-'}</td><td>${(x.schedule_changes||[]).length}</td></tr>`).join('');$('trace-data').textContent=JSON.stringify(p.agent_trace||p.traces||[],null,2);$('diagnostics').textContent=JSON.stringify(p.optimizer_diagnostics||p.llm_diagnostics||{},null,2)}
async function history(){const rows=await get('/api/runs');$('history-body').innerHTML=rows.map(x=>`<tr><td><a href='/api/runs/${x.run_id}'>${x.run_id}</a></td><td>${x.timestamp||'-'}</td><td>${x.scenario_id}</td><td>${x.trajectory_provider||'-'}</td><td>${x.mas_enabled?'ON':'OFF'}</td><td>${x.llm_model||'-'}</td><td>${x.search_profile||'normal'}</td><td>${x.seed??'-'}</td><td>${x.budget??'-'}</td><td>${SEARCH_PRESET_DEFAULTS[x.search_preset]?.label||x.search_preset||'custom'}</td><td>${x.search_width??'-'}</td><td>${fmt(x.baseline_npv_m)}</td><td>${fmt(x.optimized_npv_m)}</td><td>${fmt(x.delta_npv_m)}</td><td>${fmt(x.runtime_ms)} ms</td><td>${x.validation_status}</td></tr>`).join('')}
 $('run').onclick=async()=>{ $('run').disabled=true;$('status').textContent='Running...';try{const p=await get('/api/runs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({scenario:$('scenario').value,trajectory_provider:$('provider').value,mas_enabled:$('mas').value==='true',seed:Number($('seed').value),optimization_budget:Number($('budget').value),search_preset:$('search-preset').value,search_width:Number($('search-width').value),search_profile:$('search-profile').value,llm_model:$('model').value,llm_provider:$('llm-provider').value})});render(p);$('status').textContent='Completed';await history()}catch(e){$('status').textContent=e.message}finally{$('run').disabled=false}};load().catch(e=>$('status').textContent=e.message);
 </script></main></body></html>""".replace("deepseek/deepseek-v4-flash-0731", polza.model).replace("fireworks", polza.provider).encode("utf-8")


_SAFE_RUN_ID = re.compile(r"^[A-Za-z0-9_.-]+$")
_CANONICAL_SCENARIO_ID = "baseline-real-initial-state-v1"
_RECOMMENDED_CANONICAL_SEARCH_WIDTH = resolve_search_preset("recommended_wide_16").max_discrete_candidates

_SCENARIO_CATALOG = (
    ("configs/phase1.known_stub.json", "phase1-known-stub (Smoke, 1 month, demo initial state)"),
    ("configs/kt2_surrogate_demo.json", "kt2-surrogate-demo (Quick Demo, 4 months, demo initial state)"),
    (
        "experiments/campaign/configs/baseline_real_initial_state_v1.json",
        "baseline-real-initial-state-v1 (Canonical, 224 months, 103 wells, real initial state 2007-01-01)",
    ),
)


class ExperimentService:
    def __init__(self, repo_root: str | Path, output_root: str | Path) -> None:
        self.repo_root = Path(repo_root).resolve()
        self.output_root = Path(output_root).resolve()
        self.output_root.mkdir(parents=True, exist_ok=True)
        self.history_path = self.output_root / "run_history.jsonl"
        self._results: dict[str, Any] = {}

    def scenarios(self) -> list[dict[str, Any]]:
        result = []
        for path, label in self._scenario_catalog_entries():
            try:
                scenario = load_optimization_scenario(path)
            except (ValueError, KeyError, TypeError):
                continue
            result.append(
                {
                    "id": scenario.scenario_id,
                    "filename": path.name,
                    "label": label,
                    "catalog_path": path.relative_to(self.repo_root).as_posix(),
                    "provider": scenario.provider.type,
                    "recommended_search_width": (
                        _RECOMMENDED_CANONICAL_SEARCH_WIDTH
                        if scenario.scenario_id == _CANONICAL_SCENARIO_ID
                        else scenario.optimizer.max_discrete_candidates
                    ),
                    "recommended_search_preset": (
                        "recommended_wide_16"
                        if scenario.scenario_id == _CANONICAL_SCENARIO_ID
                        else "benchmark_narrow"
                    ),
                }
            )
        return result

    def _scenario_catalog_paths(self) -> tuple[Path, ...]:
        return tuple(path for path, _ in self._scenario_catalog_entries())

    def _scenario_catalog_entries(self) -> tuple[tuple[Path, str], ...]:
        return tuple(
            ((self.repo_root / relative_path).resolve(), label)
            for relative_path, label in _SCENARIO_CATALOG
        )

    def scenario_inspector(self, spec: str) -> dict[str, Any]:
        path = self._resolve_catalog_path(spec)
        scenario = load_optimization_scenario(path)
        catalog_item = next(
            (item for item in self.providers() if item.get("type") == scenario.provider.type),
            {"name": scenario.provider.type},
        )
        inspector = build_scenario_inspector(
            scenario,
            provider_status=self._provider_inspector_status(catalog_item),
        )
        inspector["catalog_path"] = path.relative_to(self.repo_root).as_posix()
        inspector["recommended_search_width"] = (
            _RECOMMENDED_CANONICAL_SEARCH_WIDTH
            if scenario.scenario_id == _CANONICAL_SCENARIO_ID
            else scenario.optimizer.max_discrete_candidates
        )
        inspector["recommended_search_preset"] = (
            "recommended_wide_16"
            if scenario.scenario_id == _CANONICAL_SCENARIO_ID
            else "benchmark_narrow"
        )
        inspector["search_preset"] = self._preset_for_optimizer(scenario.optimizer)
        inspector["search_presets"] = self.search_presets()
        inspector["search_controls"] = {
            "requested_evaluation_budget": scenario.optimizer.total_evaluation_budget,
            "effective_evaluation_budget": scenario.optimizer.total_evaluation_budget,
            "search_width": scenario.optimizer.max_discrete_candidates,
            "max_discrete_candidates": scenario.optimizer.max_discrete_candidates,
            "max_selected_wells": scenario.optimizer.max_selected_wells,
            "beam_width": scenario.optimizer.beam_width,
            "iterations": scenario.optimizer.iterations,
            "search_preset": self._preset_for_optimizer(scenario.optimizer),
        }
        return inspector

    @staticmethod
    def _provider_inspector_status(catalog_item: dict[str, Any]) -> dict[str, Any]:
        result = dict(catalog_item)
        artifact_path = result.get("artifact_path")
        single_artifact_types = {
            "team_surrogate",
            "team_surrogate_challenger",
        }
        if result.get("type") in single_artifact_types and artifact_path:
            try:
                manifest = json.loads((Path(str(artifact_path)) / "manifest.json").read_text(encoding="utf-8"))
            except (OSError, TypeError, UnicodeDecodeError, json.JSONDecodeError):
                return result
            metadata = manifest.get("metadata", {})
            if not isinstance(metadata, dict):
                metadata = {}
            try:
                model_config = json.loads(
                    (Path(str(artifact_path)) / "model_config.json").read_text(encoding="utf-8")
                )
            except (OSError, TypeError, UnicodeDecodeError, json.JSONDecodeError):
                model_config = {}
            if not isinstance(model_config, dict):
                model_config = {}
            artifact = {
                "artifact_id": manifest.get("artifact_id"),
                "checkpoint_sha256": manifest.get("checkpoint_sha256"),
                "dataset_manifest_hash": manifest.get("dataset_manifest_hash"),
                "dataset_version": metadata.get("dataset_version"),
                "fidelity": metadata.get("fidelity", "provisional_pretrain"),
                "prediction_mode": model_config.get("prediction_mode", "unknown"),
            }
            result["artifact"] = {key: value for key, value in artifact.items() if value is not None}
            return result
        if result.get("type") == "team_surrogate_ensemble":
            members = []
            for value in result.get("artifact_paths", []):
                try:
                    member_path = Path(str(value))
                    manifest = json.loads((member_path / "manifest.json").read_text(encoding="utf-8"))
                    metadata = manifest.get("metadata", {})
                    members.append(
                        {
                            "artifact_id": manifest.get("artifact_id"),
                            "checkpoint_sha256": manifest.get("checkpoint_sha256"),
                            "dataset_version": metadata.get("dataset_version") if isinstance(metadata, dict) else None,
                            "fidelity": metadata.get("fidelity", "provisional_pretrain") if isinstance(metadata, dict) else None,
                        }
                    )
                except (OSError, TypeError, UnicodeDecodeError, json.JSONDecodeError):
                    return result
            result["artifact"] = {
                "artifact_id": [item["artifact_id"] for item in members],
                "member_artifacts": members,
                "ensemble_members": len(members),
                "fidelity": "provisional_pretrain",
            }
        return result

    def providers(self) -> list[dict[str, Any]]:
        return [dict(item) for item in trajectory_provider_catalog(self.repo_root)]

    def public_providers(self) -> list[dict[str, Any]]:
        return [_public_provider_item(item, self.repo_root) for item in self.providers()]

    @staticmethod
    def search_presets() -> list[dict[str, Any]]:
        return [item.to_dict() for item in SEARCH_PRESETS]

    @staticmethod
    def _preset_for_optimizer(optimizer: Any) -> str:
        return infer_search_preset(optimizer)

    @staticmethod
    def _resolve_search_preset(search_preset: str) -> SearchPreset:
        return resolve_search_preset(search_preset)

    def resolve_scenario(self, spec: str):
        return load_optimization_scenario(self._resolve_catalog_path(spec))

    def _resolve_catalog_path(self, spec: str) -> Path:
        paths = self._scenario_catalog_paths()
        path = next((item for item in paths if item.name == spec), None)
        if path is None:
            for candidate in paths:
                try:
                    if load_optimization_scenario(candidate).scenario_id == spec:
                        path = candidate
                        break
                except (ValueError, KeyError, TypeError):
                    continue
        if path is None or not path.is_file():
            raise ValueError("scenario is outside the config catalog")
        return path.resolve()

    def run(
        self,
        *,
        scenario_spec: str,
        trajectory_provider: str | None,
        mas_enabled: bool,
        seed: int | None,
        optimization_budget: int | None,
        search_width: int | None,
        search_preset: str | None,
        search_profile: str | None,
        llm_model: str | None,
        llm_provider: str | None,
        routing_mode: str | None,
    ) -> dict[str, Any]:
        scenario = self.resolve_scenario(scenario_spec)
        run_id = f"{scenario.scenario_id}-{uuid4().hex[:10]}"
        artifacts = replace(scenario.artifacts, output_root=self.output_root)
        optimizer = scenario.optimizer
        if seed is not None:
            optimizer = replace(optimizer, seed=seed)
        if optimization_budget is not None:
            optimizer = replace(optimizer, total_evaluation_budget=optimization_budget)
        effective_search_preset = self._preset_for_optimizer(optimizer)
        if search_preset is not None:
            preset = self._resolve_search_preset(search_preset)
            optimizer = preset.apply(optimizer)
            effective_search_preset = preset.preset_id
        elif search_width is not None:
            optimizer = replace(optimizer, max_discrete_candidates=search_width)
            effective_search_preset = self._preset_for_optimizer(optimizer)
        if search_profile is not None:
            optimizer = replace(optimizer, search_profile=search_profile)
        provider_type = trajectory_provider or scenario.provider.type
        provider_catalog = self.providers()
        if provider_type not in {item["type"] for item in provider_catalog}:
            raise ValueError(f"unsupported trajectory_provider: {provider_type}")
        effective_routing_mode = routing_mode or ("auto" if mas_enabled else scenario.mas.routing_mode)
        mas = MasConfig(
            mode="live" if mas_enabled else "offline_deterministic",
            llm_model=llm_model or scenario.mas.llm_model,
            llm_provider=llm_provider or scenario.mas.llm_provider,
            llm_base_url=scenario.mas.llm_base_url,
            routing_mode=effective_routing_mode,
            allow_fallbacks=effective_routing_mode == "auto",
            reasoning=scenario.mas.reasoning,
            max_llm_calls=scenario.mas.max_llm_calls,
            max_tool_calls_per_agent=scenario.mas.max_tool_calls_per_agent,
            max_output_tokens=scenario.mas.max_output_tokens,
            timeout_seconds=scenario.mas.timeout_seconds,
            max_retries=scenario.mas.max_retries,
        )
        provider_settings = scenario.provider.settings if provider_type == scenario.provider.type else {}
        if not provider_settings:
            catalog_item = next(item for item in provider_catalog if item["type"] == provider_type)
            if catalog_item.get("artifact_path"):
                provider_settings = {"artifact_path": catalog_item["artifact_path"]}
            elif catalog_item.get("artifact_paths"):
                provider_settings = {"artifact_paths": catalog_item["artifact_paths"]}
        scenario = replace(
            scenario,
            run_id=run_id,
            provider=ProviderConfig(provider_type, provider_settings),
            optimizer=optimizer,
            mas=mas,
            artifacts=artifacts,
        )
        result = optimize_scenario(scenario, search_preset=effective_search_preset)
        payload = result.to_dict()
        self._results[run_id] = result
        self._append_history(payload)
        return payload

    def get(self, run_id: str) -> dict[str, Any]:
        self._validate_run_id(run_id)
        if run_id in self._results:
            return self._results[run_id].to_dict()
        report_path = self.output_root / run_id / "run_report.json"
        if report_path.parent.parent != self.output_root or not report_path.is_file():
            raise KeyError(run_id)
        return json.loads(report_path.read_text(encoding="utf-8"))

    def schedule_path(self, run_id: str) -> Path:
        self._validate_run_id(run_id)
        result = self._results.get(run_id)
        path = result.schedule_path if result is not None else self.output_root / run_id / "wells_schedule.inc"
        path = Path(path).resolve()
        run_dir = (self.output_root / run_id).resolve()
        if path.parent != run_dir or not path.is_file():
            raise KeyError(run_id)
        return path

    def history(self) -> list[dict[str, Any]]:
        records: dict[str, dict[str, Any]] = {}
        if self.history_path.is_file():
            for line in self.history_path.read_text(encoding="utf-8").splitlines():
                try:
                    item = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(item, dict) and item.get("run_id"):
                    records[str(item["run_id"])] = item
        return sorted(records.values(), key=lambda item: str(item.get("timestamp", "")), reverse=True)

    def _append_history(self, payload: Mapping[str, Any]) -> None:
        record = {
            "run_id": payload.get("run_id"),
            "timestamp": payload.get("timestamp") or datetime.now(timezone.utc).isoformat(),
            "scenario_id": payload.get("scenario_id"),
            "trajectory_provider": payload.get("trajectory_provider"),
            "mas_enabled": payload.get("mas_enabled", False),
            "llm_model": payload.get("llm_provenance", {}).get("model") if isinstance(payload.get("llm_provenance"), dict) else None,
            "seed": payload.get("seed"),
            "budget": (
                payload.get("search_plan", {}).get("budget", {}).get("total_evaluation_budget")
                if isinstance(payload.get("search_plan"), dict)
                else None
            ),
            "search_width": (
                payload.get("optimizer_diagnostics", {})
                .get("budget_accounting", {})
                .get("max_discrete_candidates")
                if isinstance(payload.get("optimizer_diagnostics"), dict)
                else None
            ),
            "search_preset": (
                payload.get("optimizer_diagnostics", {}).get("search_preset")
                if isinstance(payload.get("optimizer_diagnostics"), dict)
                else None
            ),
            "search_profile": payload.get("optimizer_diagnostics", {}).get("search_profile", "normal"),
            "baseline_npv_m": payload.get("baseline_npv_m"),
            "optimized_npv_m": payload.get("optimized_npv_m"),
            "delta_npv_m": payload.get("delta_npv_m"),
            "runtime_ms": payload.get("runtime_ms"),
            "validation_status": payload.get("validation_status", "NOT_VALIDATION_READY"),
        }
        with self.history_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")

    @staticmethod
    def _validate_run_id(run_id: str) -> None:
        if not _SAFE_RUN_ID.fullmatch(run_id):
            raise KeyError(run_id)


class _Handler(BaseHTTPRequestHandler):
    output_root = Path("outputs")

    def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
        if self.path == "/":
            body = _html()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/status":
            self._send_json(build_status_payload())
        else:
            self._send_json({"error": "not found"}, 404)

    def do_POST(self) -> None:  # noqa: N802 - stdlib handler API
        if self.path == "/api/demo":
            self._send_json(run_synthetic_demo(self.output_root))
        else:
            self._send_json({"error": "not found"}, 404)

    def log_message(self, format: str, *args: object) -> None:
        return


def serve(*, host: str = "127.0.0.1", port: int = 8000, output_root: str | Path = "outputs") -> None:
    try:
        import uvicorn
    except ImportError as exc:
        raise RuntimeError("FastAPI UI dependencies are missing; install the project dependencies") from exc
    print(f"AIOS Track 2 experiment UI: http://{host}:{port}")
    uvicorn.run(create_app(output_root=output_root), host=host, port=port, log_level="warning")


def create_app(*, repo_root: str | Path | None = None, output_root: str | Path = "outputs") -> Any:
    """Build the single FastAPI application used by CLI and local experiments."""
    try:
        from fastapi import Body, FastAPI, HTTPException
        from fastapi.responses import FileResponse
        from pydantic import BaseModel, ConfigDict, Field, ValidationError
    except ImportError as exc:
        raise RuntimeError("FastAPI UI dependencies are missing; install the project dependencies") from exc

    root = Path(repo_root).resolve() if repo_root is not None else Path.cwd().resolve()
    if not (root / "configs").is_dir():
        from aios_track2.paths import discover_repo_root

        root = discover_repo_root()
    output = Path(output_root)
    if output.name != "runs":
        output = output / "runs"
    service = ExperimentService(root, output)
    app = FastAPI(title="AIOS Track 2 Experiment API", version="1")
    app.state.experiment_service = service

    class RunRequest(BaseModel):
        model_config = ConfigDict(extra="forbid")

        scenario: str = "phase1.known_stub.json"
        trajectory_provider: str | None = None
        mas_enabled: bool = False
        seed: int | None = None
        optimization_budget: int | None = Field(default=None, ge=1)
        search_width: int | None = Field(default=None, ge=1, le=256)
        search_preset: Literal["benchmark_narrow", "recommended_wide_16"] | None = None
        search_profile: str = "normal"
        llm_model: str | None = None
        llm_provider: str | None = None
        routing_mode: str | None = None

    @app.get("/")
    def index() -> Any:
        from fastapi.responses import HTMLResponse

        return HTMLResponse(_html())

    @app.get("/api/status")
    def status() -> dict[str, Any]:
        return build_status_payload()

    @app.get("/api/scenarios")
    def scenarios() -> list[dict[str, Any]]:
        return service.scenarios()

    @app.get("/api/scenarios/{scenario_id}")
    def scenario_inspector(scenario_id: str) -> dict[str, Any]:
        try:
            return service.scenario_inspector(scenario_id)
        except (KeyError, ValueError) as exc:
            raise HTTPException(status_code=404, detail={"code": "SCENARIO_NOT_FOUND", "message": "scenario not found"}) from exc

    @app.get("/api/providers")
    def providers() -> list[dict[str, Any]]:
        return service.public_providers()

    @app.get("/api/search-presets")
    def search_presets() -> list[dict[str, Any]]:
        return service.search_presets()

    @app.get("/api/llm/models")
    def llm_models() -> dict[str, Any]:
        polza = get_polza_settings()
        return {
            "models": [{"id": polza.model, "default": True}],
            "provider": "polza",
            "provider_route": polza.provider,
            "routing_mode": polza.routing_mode,
            "allow_fallbacks": polza.allow_fallbacks,
            "configured": polza.api_key_configured,
        }

    @app.post("/api/runs")
    def create_run(request: Any = Body(...)) -> dict[str, Any]:
        try:
            request = RunRequest.model_validate(request)
            return service.run(
                scenario_spec=request.scenario,
                trajectory_provider=request.trajectory_provider,
                mas_enabled=request.mas_enabled,
                seed=request.seed,
                optimization_budget=request.optimization_budget,
                search_width=request.search_width,
                search_preset=request.search_preset,
                search_profile=request.search_profile,
                llm_model=request.llm_model,
                llm_provider=request.llm_provider,
                routing_mode=request.routing_mode,
            )
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail={"code": "REQUEST_INVALID", "message": "invalid run request"}) from exc
        except LlmConfigurationError as exc:
            raise HTTPException(status_code=400, detail={"code": exc.code, "message": str(exc)}) from exc
        except LlmOutputInvalid as exc:
            raise HTTPException(status_code=422, detail={"code": exc.code, "message": str(exc)}) from exc
        except LlmProviderUnavailable as exc:
            raise HTTPException(status_code=503, detail={"code": exc.code, "message": str(exc)}) from exc
        except LlmError as exc:
            raise HTTPException(status_code=422, detail={"code": exc.code, "message": str(exc)}) from exc
        except ProviderUnavailableError as exc:
            raise HTTPException(status_code=503, detail={"code": getattr(exc, "code", "PROVIDER_UNAVAILABLE"), "message": str(exc)}) from exc
        except Exception as exc:
            logger.exception("experiment run failed", extra={"error_type": type(exc).__name__})
            raise HTTPException(
                status_code=400,
                detail={"code": "RUN_FAILED", "message": "run failed", "detail_type": type(exc).__name__},
            ) from exc

    @app.get("/api/runs")
    def list_or_create_runs() -> list[dict[str, Any]]:
        return service.history()

    @app.get("/api/runs/{run_id}/schedule")
    def download_schedule(run_id: str) -> Any:
        try:
            return FileResponse(service.schedule_path(run_id), filename="wells_schedule.inc", media_type="text/plain")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail={"code": "RUN_NOT_FOUND", "message": "run not found"}) from exc

    @app.get("/api/runs/{run_id}/trace")
    def get_trace(run_id: str) -> Any:
        try:
            payload = service.get(run_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail={"code": "RUN_NOT_FOUND", "message": "run not found"}) from exc
        return {"run_id": run_id, "agent_trace": payload.get("agent_trace", payload.get("traces", []))}

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: str) -> dict[str, Any]:
        try:
            return service.get(run_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail={"code": "RUN_NOT_FOUND", "message": "run not found"}) from exc

    return app
