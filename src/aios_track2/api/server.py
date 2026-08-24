from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from typing import Any

from aios_track2.demo import run_synthetic_demo
from aios_track2.economics import OfficialChddAdapter
from aios_track2.simulator import UnavailableModelZTruthEngine


def build_status_payload() -> dict[str, Any]:
    simulator = UnavailableModelZTruthEngine().status()
    chdd = OfficialChddAdapter()
    return {
        "project": "AIOS Hackathon Track 2",
        "implementation_status": "COMPLETE_WITH_EXTERNAL_BLOCKERS",
        "official_chdd": {"available": True, "version": chdd.official_version},
        "model_z_high_fidelity": {
            "available": simulator.available,
            "authoritative": simulator.authoritative,
            "blocker_id": simulator.blocker_id,
            "detail": simulator.detail,
        },
        "demo": "SYNTHETIC/MOCK only",
    }


def _html() -> bytes:
    return b"""<!doctype html><html><head><meta charset='utf-8'><title>AIOS Track 2</title>
<style>body{font-family:system-ui;max-width:900px;margin:3rem auto;padding:0 1rem}pre{background:#f4f4f4;padding:1rem;white-space:pre-wrap}.warning{border-left:5px solid #c33;padding:1rem;background:#fff4f4}</style></head>
<body><h1>AIOS Track 2</h1><p class='warning'><strong>Important:</strong> Model Z high-fidelity execution is unverified. Demo outputs are synthetic/mock and are not organizer NPV.</p><button id='run'>Run deterministic synthetic demo</button><h2>Status</h2><pre id='status'>Loading...</pre><script>
async function status(){document.getElementById('status').textContent=JSON.stringify(await (await fetch('/api/status')).json(),null,2)}
document.getElementById('run').onclick=async()=>{document.getElementById('status').textContent='Running...';document.getElementById('status').textContent=JSON.stringify(await (await fetch('/api/demo',{method:'POST'})).json(),null,2)};status();</script></body></html>"""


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
    _Handler.output_root = Path(output_root)
    server = ThreadingHTTPServer((host, port), _Handler)
    print(f"AIOS Track 2 local UI: http://{host}:{port}")
    server.serve_forever()
