import json
from pathlib import Path
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.request import urlopen

from aios_track2.api import build_status_payload
from aios_track2.api.server import _Handler
from aios_track2.cli import main
from aios_track2.demo import run_synthetic_demo


def test_status_exposes_high_fidelity_blocker() -> None:
    status = build_status_payload()
    assert status["official_chdd"]["available"]
    assert status["model_z_high_fidelity"]["blocker_id"] == "BLK-001"
    assert not status["model_z_high_fidelity"]["authoritative"]


def test_demo_writes_only_explicit_provisional_synthetic_artifacts(tmp_path: Path) -> None:
    payload = run_synthetic_demo(tmp_path)
    assert payload["accepted_by_demo_pipeline"]
    assert not payload["high_fidelity_verified"]
    assert payload["schedule_status"] == "PROVISIONAL_SYNTHETIC_NOT_MODEL_Z_VERIFIED"
    schedule = Path(payload["schedule_path"])
    report = Path(payload["report_path"])
    assert schedule.is_file() and report.is_file()
    assert "provenance: synthetic_mock" in schedule.read_text(encoding="utf-8")
    assert json.loads(report.read_text(encoding="utf-8"))["organizer_validation_ready"] is False


def test_cli_inspects_actual_model_z(capsys) -> None:
    assert main(["inspect-model-z"]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["wells"] == 103
    assert output["provenance"] == "organizer"


def test_local_http_status_endpoint() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with urlopen(f"http://127.0.0.1:{server.server_port}/api/status", timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
        assert payload["model_z_high_fidelity"]["authoritative"] is False
        assert payload["demo"] == "SYNTHETIC/MOCK only"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
