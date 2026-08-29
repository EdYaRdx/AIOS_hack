from __future__ import annotations

import os
from pathlib import Path

from aios_track2.config import get_polza_settings, load_local_env


def test_local_env_loads_once_and_process_environment_wins(tmp_path: Path, monkeypatch) -> None:
    env_path = tmp_path / ".env"
    env_path.write_text(
        "POLZA_API_KEY=file-secret\n"
        "POLZA_BASE_URL=https://file.example/api/v1\n"
        "POLZA_MODEL=file-model\n"
        "POLZA_PROVIDER=file-provider\n",
        encoding="utf-8",
    )
    keys = ("POLZA_API_KEY", "POLZA_BASE_URL", "POLZA_MODEL", "POLZA_PROVIDER")
    previous = {key: os.environ.get(key) for key in keys}
    for key in keys:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("POLZA_PROVIDER", "process-provider")

    try:
        assert load_local_env(env_path) == env_path
        settings = get_polza_settings()
        assert settings.api_key_configured is True
        assert settings.base_url == "https://file.example/api/v1"
        assert settings.model == "file-model"
        assert settings.provider == "process-provider"
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
