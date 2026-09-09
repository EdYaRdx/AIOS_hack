from pathlib import Path

from fastapi.testclient import TestClient

from aios_track2.api.server import _html, create_app


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_phase15_ui_exposes_operator_workflow_and_evidence_boundaries() -> None:
    html = _html().decode("utf-8")

    for marker in (
        "Evaluator snapshot",
        "Evaluator path",
        "provider-availability",
        "Artifact status",
        "What is ready to share",
        "Tracker handoff",
        "PREDICTED_SURROGATE / PROVISIONAL",
        "Readiness gates",
        "Strict OPM evidence status",
        "Pre-run context",
        "Technical scenario JSON",
        "Predicted baseline CHDD",
        "Changed wells",
        "Planning committee",
        "Technical provenance",
        "Economic basis and replay",
        "Official CHDD decomposition",
        "Top candidates",
        "MAS trace",
        "Run history",
        "Physical candidate replay",
        "aria-live",
        "table-scroll",
    ):
        assert marker in html

    assert "POLZA_API_KEY" not in html
    assert "confirmed strict-OPM uplift = 0.0%" not in html
    assert html.count("id='physical-reference'") == 1
    assert "item.before_mode" in html
    assert "item.after_mode" in html


def test_phase15_ui_status_and_scenario_catalog_are_available(tmp_path: Path) -> None:
    client = TestClient(create_app(repo_root=REPO_ROOT, output_root=tmp_path / "runs"))

    status = client.get("/api/status")
    assert status.status_code == 200
    payload = status.json()
    assert payload["flags"]["experiment_ui_ready"] is True
    assert payload["model_z_high_fidelity"]["available"] is False
    assert "POLZA_API_KEY" not in status.text

    scenarios = client.get("/api/scenarios")
    assert scenarios.status_code == 200
    scenario_ids = {item["id"] for item in scenarios.json()}
    assert scenario_ids == {
        "phase1-known-stub",
        "kt2-surrogate-demo",
        "baseline-real-initial-state-v1",
    }


def test_phase15_ui_uses_product_views_and_keeps_completed_runs_separate() -> None:
    html = _html().decode("utf-8")

    for view in ("overview", "optimize", "runs", "physical", "setup", "technical"):
        assert f'id="view-{view}"' in html
    assert "Previous result" in html or "Предыдущий result" in html
    assert "неизменяемый отчёт запуска" in html
    assert "MAS OFF — трасса агентов не запускалась." in html
    assert "$('search-width').oninput=()=>{$('search-preset').value='custom'" in html
