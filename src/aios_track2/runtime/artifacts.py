"""Secret-free status checks for the repository artifact delivery contract."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from aios_track2.paths import discover_repo_root


ARTIFACT_MANIFEST_RELATIVE = Path("experiments/phase17/artifact_manifest.json")
ARTIFACT_SCHEMA = "aios.track2.artifact-delivery.v1"


@dataclass(frozen=True, slots=True)
class ArtifactCheck:
    artifact_id: str
    status: str
    required: bool
    install_path: str
    detail: str
    checkpoint_sha256: str | None = None
    size_bytes: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": self.artifact_id,
            "status": self.status,
            "required": self.required,
            "install_path": self.install_path,
            "detail": self.detail,
            "checkpoint_sha256": self.checkpoint_sha256,
            "size_bytes": self.size_bytes,
        }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_path(root: Path, relative: str) -> Path | None:
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        return None
    resolved = (root / path).resolve()
    try:
        resolved.relative_to(root)
    except ValueError:
        return None
    return resolved


def load_artifact_manifest(repo_root: str | Path | None = None) -> dict[str, Any]:
    root = Path(repo_root or discover_repo_root()).resolve()
    try:
        payload = json.loads((root / ARTIFACT_MANIFEST_RELATIVE).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("artifact delivery manifest is unavailable") from exc
    if not isinstance(payload, dict) or payload.get("schema_version") != ARTIFACT_SCHEMA:
        raise ValueError("unsupported artifact delivery manifest")
    if not isinstance(payload.get("artifacts"), list) or not payload["artifacts"]:
        raise ValueError("artifact delivery manifest has no artifacts")
    return payload


def check_artifacts(repo_root: str | Path | None = None) -> dict[str, Any]:
    root = Path(repo_root or discover_repo_root()).resolve()
    manifest = load_artifact_manifest(root)
    checks: list[ArtifactCheck] = []
    for item in manifest["artifacts"]:
        if not isinstance(item, Mapping):
            raise ValueError("artifact manifest entry must be an object")
        artifact_id = str(item.get("artifact_id", ""))
        relative = str(item.get("install_path", ""))
        required = bool(item.get("required", False))
        checkpoint = str(item.get("checkpoint_sha256")) if item.get("checkpoint_sha256") else None
        manifest_hash = str(item.get("manifest_sha256")) if item.get("manifest_sha256") else None
        path = _safe_path(root, relative)
        if not artifact_id or path is None:
            checks.append(ArtifactCheck(artifact_id or "<invalid>", "invalid", required, relative, "unsafe manifest entry"))
            continue
        model_manifest = path / "manifest.json"
        checkpoint_path = path / "model_state_dict.pt"
        if not path.is_dir() or not model_manifest.is_file() or not checkpoint_path.is_file():
            checks.append(ArtifactCheck(artifact_id, "missing", required, relative, "artifact directory or required files are missing", checkpoint, None))
            continue
        try:
            actual_manifest = json.loads(model_manifest.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            checks.append(ArtifactCheck(artifact_id, "corrupt", required, relative, "manifest.json is not valid JSON", checkpoint, None))
            continue
        actual_id = actual_manifest.get("artifact_id") if isinstance(actual_manifest, Mapping) else None
        actual_hash = _sha256(checkpoint_path)
        actual_manifest_hash = _sha256(model_manifest)
        total_size = sum(file.stat().st_size for file in path.rglob("*") if file.is_file())
        if manifest_hash and actual_manifest_hash.lower() != manifest_hash.lower():
            detail = "manifest.json hash does not match the delivery manifest"
            status = "hash_mismatch"
        elif actual_id != artifact_id:
            detail = "artifact_id does not match the delivery manifest"
            status = "hash_mismatch"
        elif checkpoint and actual_hash.lower() != checkpoint.lower():
            detail = "model_state_dict.pt hash does not match the delivery manifest"
            status = "hash_mismatch"
        elif item.get("size_bytes") is not None and total_size != int(item["size_bytes"]):
            detail = "artifact size does not match the delivery manifest"
            status = "hash_mismatch"
        else:
            detail = "artifact identity and checkpoint hash verified"
            status = "ready"
        checks.append(ArtifactCheck(artifact_id, status, required, relative, detail, checkpoint, total_size))
    return {
        "schema_version": "aios.track2.artifact-status.v1",
        "manifest": ARTIFACT_MANIFEST_RELATIVE.as_posix(),
        "checks": [item.to_dict() for item in checks],
        "required_ready": all(item.status == "ready" for item in checks if item.required),
        "all_ready": all(item.status == "ready" for item in checks),
    }


__all__ = ["ARTIFACT_MANIFEST_RELATIVE", "ArtifactCheck", "check_artifacts", "load_artifact_manifest"]
