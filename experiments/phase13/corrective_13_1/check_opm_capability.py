"""Write the bounded strict-OPM capability record for Phase 13.1."""

from __future__ import annotations

import json
from pathlib import Path

from aios_track2.runtime import check_strict_opm_capability


ROOT = Path(__file__).resolve().parents[3]
OUTPUT = Path(__file__).resolve().parent / "opm_capability.json"


if __name__ == "__main__":
    payload = check_strict_opm_capability(ROOT).to_dict()
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True))
