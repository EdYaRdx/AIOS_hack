from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
from threading import Event
from types import SimpleNamespace

from fastapi.testclient import TestClient

from aios_track2.api.server import ExperimentService, _html, _public_run_payload, create_app
from aios_track2.runtime.physical import load_current_physical_incumbent


ROOT = Path(__file__).resolve().parents[1]


def _fake_optimize(scenario, *, search_preset):
    return SimpleNamespace(
        to_dict=lambda: {
            "run_id": scenario.run_id,
            "scenario_id": scenario.scenario_id,
            "trajectory_provider": scenario.provider.type,
            "mas_enabled": False,
            "seed": scenario.optimizer.seed,
            "baseline_npv_m": 1.0,
            "optimized_npv_m": 1.5,
            "delta_npv_m": 0.5,
            "optimizer_diagnostics": {"budget_accounting": {}},
        }
    )


def test_ui_release_contract_exposes_provider_preflight_progress_and_safe_run_id() -> None:
    html = _html().decode("utf-8")

    assert "provider-help" in html
    assert "available===true" in html
    assert "x.type===p.provider&&x.available===true" in html
    assert "x.type===p.provider&&!x.disabled" not in html
    assert "requested_run_id" in html
    assert "/status" in html
    assert "run-progress" in html
    assert "фактический run report" in html


def test_ui_presentation_contract_has_human_friendly_navigation_and_results() -> None:
    html = _html().decode("utf-8")

    assert "run-cards" in html
    assert "technical-history" in html
    assert "inspector-toggle" in html
    assert "aria-current" in html
    assert "\u041f\u043e\u043a\u0430\u0437\u0430\u0442\u044c \u0441\u0432\u0435\u0434\u0435\u043d\u0438\u044f \u043e \u0441\u0446\u0435\u043d\u0430\u0440\u0438\u0438" in html
    assert "\u0420\u0435\u043b\u0438\u0437-\u043a\u0430\u043d\u0434\u0438\u0434\u0430\u0442" in html
    assert "\u0414\u043e\u0441\u0442\u0443\u043f\u0435\u043d \u00b7 \u043f\u0440\u043e\u0433\u043d\u043e\u0437\u043d\u044b\u0439" in html
    assert "MAS OFF" in html
    assert "status-icon" in html
    assert "replay-integrity" in html
    assert "Изменено скважин" in html
    assert "Выберите завершённый запуск" in html
    assert "VALIDATION_READY" in html


def test_physical_and_predicted_schedule_downloads_are_explicit_and_separate(tmp_path: Path) -> None:
    html = _html().decode("utf-8")
    registry = load_current_physical_incumbent(ROOT)
    final_schedule = ROOT / "experiments" / "final_submission" / "wells_schedule.inc"

    assert "Скачать physical reference" in html
    assert "Скачать FINAL wells_schedule.inc для сдачи" in html
    assert "/api/physical-incumbent/schedule" in html
    assert "Обычный запуск выполняет MAS + numerical optimization на surrogate и формирует прогнозный результат." in html
    assert "Он не заменяет current physical incumbent без отдельного Strict OPM replay." in html
    assert "PRE-FINAL-CONSTRAINTS PHYSICAL REFERENCE" in html
    assert "Повторный Strict OPM replay в текущем Docker environment недоступен" in html
    assert "Это schedule конкретного predicted run. Он не является current physical submission candidate." in html
    assert ("1" + ".29%") not in html
    assert ("1" + ",29%") not in html
    assert "$('download').href=`/api/runs/${encodeURIComponent(p.run_id)}/schedule`" in html

    client = TestClient(create_app(repo_root=ROOT, output_root=tmp_path / "runs"))
    physical = client.get("/api/physical-incumbent/schedule")
    assert physical.status_code == 200, physical.text
    assert physical.content == final_schedule.read_bytes()
    assert physical.headers["x-aios-physical-candidate"] == registry["candidate_id"]
    assert physical.headers["x-aios-physical-chdd-m"] == str(registry["expected_result"]["official_chdd_m"])
    assert physical.headers["x-aios-physical-sha256"] == registry["schedule"]["sha256"]
    assert hashlib.sha256(physical.content).hexdigest() == registry["schedule"]["sha256"]

    predicted_schedule = tmp_path / "runs" / "predicted-ui-contract" / "wells_schedule.inc"
    predicted_bytes = b"-- predicted run schedule, intentionally not the physical submission\n"
    predicted_schedule.parent.mkdir(parents=True)
    predicted_schedule.write_bytes(predicted_bytes)
    predicted = client.get("/api/runs/predicted-ui-contract/schedule")
    assert predicted.status_code == 200, predicted.text
    assert predicted.content == predicted_bytes
    assert predicted.content != physical.content
    assert str(physical.url).endswith("/api/physical-incumbent/schedule")
    assert str(predicted.url).endswith("/api/runs/predicted-ui-contract/schedule")


def test_api_run_status_and_public_payload_are_safe(monkeypatch, tmp_path: Path) -> None:
    import aios_track2.api.server as server_module

    monkeypatch.setattr(server_module, "optimize_scenario", _fake_optimize)
    client = TestClient(create_app(repo_root=ROOT, output_root=tmp_path / "runs"))
    run_id = "ui-corrective-001"

    response = client.post(
        "/api/runs",
        json={
            "scenario": "phase1-known-stub",
            "trajectory_provider": "known_stub",
            "mas_enabled": False,
            "seed": 42,
            "optimization_budget": 1,
            "search_width": 1,
            "requested_run_id": run_id,
        },
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["run_id"] == run_id
    assert payload["schedule_path"] == f"/api/runs/{run_id}/schedule"
    assert payload["report_path"] == f"/api/runs/{run_id}"
    assert str(tmp_path) not in response.text

    status = client.get(f"/api/runs/{run_id}/status")
    assert status.status_code == 200
    assert status.json()["state"] == "completed"
    assert str(tmp_path) not in status.text

    report = client.get(f"/api/runs/{run_id}")
    assert report.status_code == 200
    assert str(tmp_path) not in report.text
    trace = client.get(f"/api/runs/{run_id}/trace")
    assert trace.status_code == 200
    assert str(tmp_path) not in trace.text

    conflict = client.post(
        "/api/runs",
        json={"scenario": "phase1-known-stub", "trajectory_provider": "known_stub", "requested_run_id": run_id},
    )
    assert conflict.status_code == 409
    assert conflict.json()["detail"]["code"] == "RUN_ID_CONFLICT"


def test_run_status_is_observable_while_runtime_is_in_progress(monkeypatch, tmp_path: Path) -> None:
    import aios_track2.api.server as server_module

    started = Event()
    release = Event()

    def blocking_optimize(scenario, *, search_preset):
        started.set()
        assert release.wait(timeout=5)
        return _fake_optimize(scenario, search_preset=search_preset)

    monkeypatch.setattr(server_module, "optimize_scenario", blocking_optimize)
    service = ExperimentService(ROOT, tmp_path / "runs")
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(
            service.run,
            scenario_spec="phase1-known-stub",
            trajectory_provider="known_stub",
            mas_enabled=False,
            seed=42,
            optimization_budget=1,
            search_width=1,
            search_preset=None,
            search_profile="normal",
            llm_model=None,
            llm_provider=None,
            routing_mode=None,
            requested_run_id="ui-corrective-running",
        )
        assert started.wait(timeout=5)
        assert service.run_status("ui-corrective-running")["state"] == "running"
        release.set()
        assert future.result(timeout=5)["run_id"] == "ui-corrective-running"
    assert service.run_status("ui-corrective-running")["state"] == "completed"


def test_public_run_projection_removes_nested_local_paths() -> None:
    projected = _public_run_payload(
        {
            "run_id": "projection-001",
            "artifact": {"schedule": "C:/private/run/wells_schedule.inc"},
            "provider_status": {"artifact_path": "/private/artifact"},
            "diagnostics": [{"path": "/private/debug.json"}],
        }
    )

    assert projected["schedule_path"] == "/api/runs/projection-001/schedule"
    assert "C:/private" not in str(projected)
    assert "/private" not in str(projected)


def test_unavailable_provider_writes_failed_status_without_fallback(monkeypatch, tmp_path: Path) -> None:
    import aios_track2.api.server as server_module

    monkeypatch.setattr(
        server_module.ExperimentService,
        "providers",
        lambda self: [
            {"type": "known_stub", "available": True},
            {"type": "team_surrogate", "available": False, "detail": "artifact missing"},
        ],
    )
    client = TestClient(create_app(repo_root=ROOT, output_root=tmp_path / "runs"))
    run_id = "ui-corrective-failed"

    response = client.post(
        "/api/runs",
        json={
            "scenario": "baseline-real-initial-state-v1",
            "trajectory_provider": "team_surrogate",
            "requested_run_id": run_id,
        },
    )

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "PROVIDER_UNAVAILABLE"
    status = client.get(f"/api/runs/{run_id}/status")
    assert status.status_code == 200
    assert status.json()["state"] == "failed"
    assert status.json()["error_code"] == "PROVIDER_UNAVAILABLE"
    assert "artifact missing" not in status.text


def test_history_endpoint_has_bounded_read_surface(monkeypatch, tmp_path: Path) -> None:
    import aios_track2.api.server as server_module

    monkeypatch.setattr(server_module, "optimize_scenario", _fake_optimize)
    client = TestClient(create_app(repo_root=ROOT, output_root=tmp_path / "runs"))
    for index in range(3):
        response = client.post(
            "/api/runs",
            json={
                "scenario": "phase1-known-stub",
                "trajectory_provider": "known_stub",
                "optimization_budget": 1,
                "requested_run_id": f"ui-history-{index}",
            },
        )
        assert response.status_code == 200

    response = client.get("/api/runs?limit=2")
    assert response.status_code == 200
    assert len(response.json()) == 2
