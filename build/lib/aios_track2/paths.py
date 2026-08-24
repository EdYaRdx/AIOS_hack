from __future__ import annotations

import os
from pathlib import Path


def discover_repo_root() -> Path:
    configured = os.environ.get("AIOS_REPO_ROOT")
    candidates = [Path(configured)] if configured else []
    candidates.extend((Path.cwd(), *Path(__file__).resolve().parents))
    for candidate in candidates:
        if (candidate / "external" / "organizer").is_dir() and (candidate / "configs").is_dir():
            return candidate.resolve()
    raise FileNotFoundError(
        "AIOS repository root not found; run inside the repository or set AIOS_REPO_ROOT"
    )
