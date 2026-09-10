from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tomllib
from io import BytesIO
import zipfile
from typing import Iterable


@dataclass(frozen=True, slots=True)
class PackageResult:
    output: Path
    file_count: int
    package_sha256: str
    manifest: dict[str, object]

    def to_dict(self) -> dict[str, object]:
        return {
            "output": str(self.output),
            "file_count": self.file_count,
            "package_sha256": self.package_sha256,
            "canonical_package_sha256": canonical_package_sha256(self.output),
            "manifest": self.manifest,
        }


_ALLOWLIST = (
    "README.md",
    "AGENTS.md",
    ".gitattributes",
    ".env.example",
    ".dockerignore",
    "Dockerfile",
    "compose.yaml",
    "pyproject.toml",
    ".gitlab-ci.yml",
    "src",
    "configs",
    "docs/README.md",
    "docs/getting-started.md",
    "docs/user-guide.md",
    "docs/evaluator_ui_runbook.md",
    "docs/evaluator-briefing.md",
    "docs/demo-and-defense.md",
    "docs/judge-qa.md",
    "docs/evidence-map.md",
    "docs/operator-guide.md",
    "docs/physical-verification.md",
    "docs/h14-evidence.md",
    "docs/economics-and-chdd.md",
    "docs/artifacts.md",
    "docs/api.md",
    "docs/troubleshooting.md",
    "docs/requirements-compliance.md",
    "docs/limitations.md",
    "docs/release-readiness.md",
    "docs/documentation-map.md",
    "docs/release-candidate-runbook.md",
    "docs/EVALUATOR_BRIEF.md",
    "docs/JUDGE_QA.md",
    "docs/DEMO_5_MIN.md",
    "docs/decisions",
    "docs/KT2_STATUS.md",
    "docs/KT2_SURROGATE_STATUS.md",
    "docs/KT2_DEMO.md",
    "docs/KT2_CHECKLIST.md",
    "docs/aios_architecture.md",
    "docs/architecture.md",
    "docs/data_contracts.md",
    "docs/domain.md",
    "docs/constraints.md",
    "docs/experiments.md",
    "docs/reproducibility.md",
    "docs/autonomous_npv_campaign.md",
    "docs/PROJECT_STATUS.md",
    "docs/RELEASE_READINESS.md",
    "docs/final_status.md",
    "docs/progress.md",
    "docs/repository_release.md",
    "docs/strict_opm_replay.md",
    "docs/phase15_ui_review.md",
    "docs/phase16_final_review.md",
    "docs/phase16_requirements_matrix.md",
    "docs/VNEXT_INTEGRATION_RUNBOOK.md",
    "docs/CHDD_AND_REPLAY.md",
    "docs/trajectory_provider_contract.md",
    "docs/llm_runtime.md",
    "docs/mas_architecture.md",
    "docs/mas_tool_contract.md",
    "docs/optimizer_search.md",
    "docs/surrogate_integration.md",
    "docs/surrogate_upstream.md",
    "experiments/campaign",
    "experiments/final_claim_manifest.json",
    "experiments/chdd_parity",
    "experiments/phase14",
    "experiments/phase16",
    "experiments/phase17",
    "experiments/phase18",
    "experiments/phase19",
    "experiments/phase20",
    "experiments/submission_dry_run",
    "experiments/pre_model_integration_review",
    "external/organizer/chdd/original/extracted/CHDD_PYTHON/chdd_model.py",
    "external/organizer/chdd/original/extracted/CHDD_PYTHON/excel_io.py",
    "external/organizer/model_z/original/archive/Model_Z_final_OPM.zip",
    "external/organizer/model_z/original/extracted/Model_Z/Model_Z_sch.inc",
)
_API_KEY_NAME = "POLZA_API" + "_KEY"
_SECRET_VALUE = re.compile(
    rf"(?i)(?:{re.escape(_API_KEY_NAME)}[ \t]*=[ \t]*\S+|Bearer[ \t]+[A-Za-z0-9._~+/=-]{{12,}})"
)
_CONFIGURED_KEY = re.compile(rf"{re.escape(_API_KEY_NAME)}[ \t]*=[ \t]*\S+")
_ACTIVE_CLAIM_MANIFEST = "experiments/final_claim_manifest.json"
_ORGANIZER_MODEL_Z_ARCHIVE = "external/organizer/model_z/original/archive/Model_Z_final_OPM.zip"


def build_submission(
    *,
    repo_root: str | Path | None = None,
    output: str | Path = "outputs/submission.zip",
    include_artifact: str | Path | None = None,
) -> PackageResult:
    root = Path(repo_root or Path.cwd()).resolve()
    target = Path(output)
    if not target.is_absolute():
        target = (root / target).resolve()
    files = _collect_allowlist(root)
    if include_artifact:
        artifact = Path(include_artifact)
        if not artifact.is_absolute():
            artifact = (root / artifact).resolve()
        _validate_included_artifact(artifact)
        files.extend((path, Path("artifact") / path.relative_to(artifact)) for path in sorted(artifact.rglob("*")) if path.is_file())
    files = sorted(files, key=lambda item: item[1].as_posix())
    for source, name in files:
        _scan_file(source, name, allow_example=name.as_posix() == ".env.example")
    commit = _git_value(root, "rev-parse", "HEAD")
    worktree_status = _git_value(root, "status", "--porcelain=v1")
    manifest = {
        "schema_version": "aios.track2.submission-manifest.v1",
        "product_commit": commit,
        "worktree_dirty": None if worktree_status is None else bool(worktree_status),
        "worktree_status_sha256": (
            None
            if worktree_status is None
            else hashlib.sha256(worktree_status.encode("utf-8")).hexdigest()
        ),
        "artifact_included": bool(include_artifact),
        "files": [
            {"path": name.as_posix(), "sha256": _sha256(source), "size": source.stat().st_size}
            for source, name in files
        ],
        "source_tree": "src/aios_track2",
        "organizer_originals_modified": False,
        "official_chdd_modified": False,
    }
    manifest.update(_repository_metadata(root, files, include_artifact))
    manifest_bytes = json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2).encode("utf-8") + b"\n"
    checksums = "\n".join(f"{item['sha256']}  {item['path']}" for item in manifest["files"]) + "\n"
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for source, name in files:
            _write_zip_entry(archive, name.as_posix(), source.read_bytes())
        _write_zip_entry(archive, "package_manifest.json", manifest_bytes)
        _write_zip_entry(archive, "checksums.sha256", checksums.encode("utf-8"))
    return PackageResult(target, len(files), _sha256(target), manifest)


def _validate_included_artifact(path: Path) -> None:
    """Reject an empty or incomplete opt-in artifact package before writing ZIP metadata."""
    if not path.is_dir():
        raise ValueError(f"included artifact directory does not exist: {path}")
    required = ("manifest.json", "model_state_dict.pt")
    missing = [name for name in required if not (path / name).is_file()]
    if missing:
        raise ValueError(
            "included artifact is incomplete; missing required files: " + ", ".join(missing)
        )


def canonical_package_sha256(path: str | Path) -> str:
    """Hash a package with its embedded release receipt normalized.

    Release receipts may record this digest without making the ZIP hash
    circular. The canonical stream preserves every archive entry and ZIP
    metadata, while normalizing receipt fields, the generated commit pointer,
    and their manifest/checksum references to the same null-receipt content.
    """

    archive_path = Path(path)
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        entries = {name: archive.read(name) for name in names}
    receipt_names = {
        name
        for name in (_ACTIVE_CLAIM_MANIFEST, "experiments/phase18/final_status.json")
        if name in entries
    }
    if not receipt_names:
        return _sha256(archive_path)

    normalized_receipts: dict[str, bytes] = {}
    for name in receipt_names:
        normalized_receipts[name] = _normalized_claim_manifest(entries[name])
        entries[name] = normalized_receipts[name]
    package_manifest_name = "package_manifest.json"
    if package_manifest_name in entries:
        package_manifest = json.loads(entries[package_manifest_name].decode("utf-8"))
        package_manifest["product_commit"] = None
        for item in package_manifest.get("files", []):
            name = item.get("path")
            if name in normalized_receipts:
                normalized_receipt = normalized_receipts[name]
                item["sha256"] = hashlib.sha256(normalized_receipt).hexdigest()
                item["size"] = len(normalized_receipt)
        entries[package_manifest_name] = (
            json.dumps(package_manifest, ensure_ascii=False, sort_keys=True, indent=2).encode("utf-8") + b"\n"
        )
        entries["checksums.sha256"] = (
            "\n".join(f"{item['sha256']}  {item['path']}" for item in package_manifest["files"]) + "\n"
        ).encode("utf-8")

    stream = BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as canonical:
        for name in names:
            _write_zip_entry(canonical, name, entries[name])
    return hashlib.sha256(stream.getvalue()).hexdigest()


def _normalized_claim_manifest(data: bytes) -> bytes:
    payload = json.loads(data.decode("utf-8"))
    release = payload.get("release")
    if isinstance(release, dict):
        release["release_package_sha256"] = None
        release["RELEASE_PACKAGE_SHA256"] = None
    release_package = payload.get("release_package")
    if isinstance(release_package, dict):
        release_package["canonical_sha256"] = None
        release_package["sha256"] = None
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2).encode("utf-8") + b"\n"


def _collect_allowlist(root: Path) -> list[tuple[Path, Path]]:
    result: list[tuple[Path, Path]] = []
    for entry in _ALLOWLIST:
        source = root / entry
        if source.is_dir():
            result.extend(
                (path, path.relative_to(root))
                for path in source.rglob("*")
                if path.is_file()
                and "__pycache__" not in path.parts
                and ".pyc" not in path.suffix
                and not any(part.endswith(".egg-info") for part in path.parts)
            )
        elif source.is_file():
            result.append((source, Path(entry)))
    return result


def _scan_file(path: Path, name: Path, *, allow_example: bool = False) -> None:
    if name.name == ".env" or ".venv" in name.parts or ".git" in name.parts:
        raise ValueError(f"forbidden package path: {name}")
    if (
        path.suffix.lower() in {".pt", ".pth", ".safetensors", ".zip"}
        and not name.parts[:1] == ("artifact",)
        and name.as_posix() != _ORGANIZER_MODEL_Z_ARCHIVE
    ):
        raise ValueError(f"binary artifact is not allowed by default: {name}")
    if path.suffix.lower() not in {".pyc", ".pt", ".pth", ".safetensors"}:
        text = path.read_text(encoding="utf-8", errors="replace")
        if not allow_example and _SECRET_VALUE.search(text):
            raise ValueError(f"secret-like value detected in package file: {name}")
        if _API_KEY_NAME + "=" in text and allow_example and _CONFIGURED_KEY.search(text):
            raise ValueError(f"configured API key detected in {name}")


def _write_zip_entry(archive: zipfile.ZipFile, name: str, data: bytes) -> None:
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 0
    archive.writestr(info, data)


def _repository_metadata(
    root: Path,
    files: Iterable[tuple[Path, Path]],
    include_artifact: str | Path | None,
) -> dict[str, object]:
    config_hashes: dict[str, str] = {}
    scenario_ids: list[str] = []
    provider_types: list[str] = []
    for source, name in files:
        approved_config_root = name.parts[:1] == ("configs",) or name.parts[:3] == (
            "experiments",
            "campaign",
            "configs",
        )
        if not approved_config_root or source.suffix.lower() != ".json":
            continue
        config_hashes[name.as_posix()] = _sha256(source)
        try:
            payload = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(payload, dict):
            if payload.get("scenario_id") is not None:
                scenario_ids.append(str(payload["scenario_id"]))
            provider = payload.get("provider")
            if isinstance(provider, dict) and provider.get("type") is not None:
                provider_types.append(str(provider["type"]))

    metadata: dict[str, object] = {
        "package_version": _project_version(root),
        "official_chdd_version": _literal_value(
            root / "external" / "organizer" / "chdd" / "original" / "extracted" / "CHDD_PYTHON" / "chdd_model.py",
            "VERSION",
        ),
        "config_hashes": dict(sorted(config_hashes.items())),
        "scenario_ids": sorted(set(scenario_ids)),
        "provider_types": sorted(set(provider_types)),
    }
    schedule = root / "external" / "organizer" / "model_z" / "original" / "extracted" / "Model_Z" / "Model_Z_sch.inc"
    if schedule.is_file():
        metadata["baseline_schedule_sha256"] = _sha256(schedule)

    if include_artifact:
        artifact_root = Path(include_artifact)
        if not artifact_root.is_absolute():
            artifact_root = (root / artifact_root).resolve()
        artifact_manifest = artifact_root / "manifest.json"
        if artifact_manifest.is_file():
            try:
                payload = json.loads(artifact_manifest.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                payload = {}
            if isinstance(payload, dict):
                for source_key, target_key in (
                    ("artifact_id", "artifact_id"),
                    ("checkpoint_sha256", "artifact_hash_reference"),
                ):
                    if payload.get(source_key) is not None:
                        metadata[target_key] = str(payload[source_key])
    return metadata


def _project_version(root: Path) -> str | None:
    try:
        payload = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return None
    version = payload.get("project", {}).get("version") if isinstance(payload.get("project"), dict) else None
    return str(version) if version is not None else None


def _literal_value(path: Path, name: str) -> str | None:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    match = re.search(rf"(?m)^{re.escape(name)}\s*=\s*[\"']([^\"']+)[\"']", text)
    return match.group(1) if match else None


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git_value(root: Path, *args: str) -> str | None:
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
