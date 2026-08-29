from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
from typing import Any


POLZA_DEFAULT_BASE_URL = "https://polza.ai/api/v1"
POLZA_DEFAULT_MODEL = "deepseek/deepseek-v4-flash-0731"
POLZA_DEFAULT_PROVIDER = "fireworks"
POLZA_DEFAULT_ROUTING_MODE = "auto"
POLZA_DEFAULT_ALLOW_FALLBACKS = True
_ENV_KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


@dataclass(frozen=True, slots=True)
class PolzaSettings:
    """Non-secret Polza settings resolved from process environment or .env."""

    base_url: str
    model: str
    provider: str
    routing_mode: str
    allow_fallbacks: bool
    api_key_configured: bool


def load_local_env(path: str | Path | None = None) -> Path | None:
    """Load one repository-local .env without overriding process variables."""
    env_path = Path(path) if path is not None else _default_env_path()
    if not env_path.is_file():
        return None
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not _ENV_KEY.fullmatch(key) or key in os.environ:
            continue
        os.environ[key] = _parse_env_value(value)
    return env_path


def get_polza_settings() -> PolzaSettings:
    """Resolve safe Polza metadata; the API key value never crosses this boundary."""
    routing_mode = os.environ.get("POLZA_ROUTING_MODE", POLZA_DEFAULT_ROUTING_MODE).strip().lower()
    if routing_mode not in {"auto", "strict"}:
        raise ValueError("POLZA_ROUTING_MODE must be auto or strict")
    allow_fallbacks = _parse_bool(
        os.environ.get("POLZA_ALLOW_FALLBACKS"),
        default=routing_mode == "auto" and POLZA_DEFAULT_ALLOW_FALLBACKS,
    )
    if allow_fallbacks != (routing_mode == "auto"):
        raise ValueError("POLZA_ALLOW_FALLBACKS must match POLZA_ROUTING_MODE")
    return PolzaSettings(
        base_url=os.environ.get("POLZA_BASE_URL", POLZA_DEFAULT_BASE_URL).strip() or POLZA_DEFAULT_BASE_URL,
        model=os.environ.get("POLZA_MODEL", POLZA_DEFAULT_MODEL).strip() or POLZA_DEFAULT_MODEL,
        provider=os.environ.get("POLZA_PROVIDER", POLZA_DEFAULT_PROVIDER).strip() or POLZA_DEFAULT_PROVIDER,
        routing_mode=routing_mode,
        allow_fallbacks=allow_fallbacks,
        api_key_configured=bool(os.environ.get("POLZA_API_KEY")),
    )


def _default_env_path() -> Path:
    candidates = []
    configured_root = os.environ.get("AIOS_REPO_ROOT")
    if configured_root:
        candidates.append(Path(configured_root) / ".env")
    candidates.extend((Path.cwd() / ".env", Path(__file__).resolve().parents[2] / ".env"))
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return candidates[0] if candidates else Path.cwd() / ".env"


def _parse_env_value(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def _parse_bool(value: str | None, *, default: bool) -> bool:
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError("POLZA_ALLOW_FALLBACKS must be a boolean")


def load_json_config(path: str | Path) -> dict[str, Any]:
    config_path = Path(path)
    data = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("configuration root must be an object")
    return data
