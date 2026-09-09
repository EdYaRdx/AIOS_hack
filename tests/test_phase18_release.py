from __future__ import annotations

import json
from pathlib import Path
import zipfile

import pytest

from aios_track2.runtime.artifacts import check_artifacts
from aios_track2.runtime.packaging import build_submission, canonical_package_sha256


ROOT = Path(__file__).resolve().parents[1]


def test_phase18_has_one_current_manifest_and_marks_prior_snapshots() -> None:
    current = json.loads((ROOT / "experiments" / "final_claim_manifest.json").read_text(encoding="utf-8"))
    phase16 = json.loads((ROOT / "experiments" / "phase16" / "final_claim_manifest.json").read_text(encoding="utf-8"))
    phase17 = json.loads((ROOT / "experiments" / "phase17" / "final_claim_manifest.json").read_text(encoding="utf-8"))

    assert current["status"] == "CURRENT"
    assert current["authoritative_manifest"] == "experiments/final_claim_manifest.json"
    assert phase16["lifecycle"]["status"] == "HISTORICAL_SUPERSEDED"
    assert phase17["lifecycle"]["status"] == "HISTORICAL_SUPERSEDED"


def test_phase18_artifact_identity_is_fail_closed(tmp_path: Path) -> None:
    manifest = ROOT / "experiments" / "phase17" / "artifact_manifest.json"
    (tmp_path / "experiments" / "phase17").mkdir(parents=True)
    (tmp_path / "experiments" / "phase17" / "artifact_manifest.json").write_bytes(manifest.read_bytes())

    missing = check_artifacts(tmp_path)
    assert missing["checks"][0]["status"] == "missing"
    assert missing["required_ready"] is False


def test_phase18_package_contains_current_manifest_and_stable_canonical_hash(tmp_path: Path) -> None:
    first = build_submission(output=tmp_path / "first.zip")
    second = build_submission(output=tmp_path / "second.zip")

    assert canonical_package_sha256(first.output) == canonical_package_sha256(second.output)
    with zipfile.ZipFile(first.output) as archive:
        current = json.loads(archive.read("experiments/final_claim_manifest.json"))
        package = json.loads(archive.read("package_manifest.json"))
        names = set(archive.namelist())
    assert current["status"] == "CURRENT"
    assert "experiments/phase18/final_status.json" in names
    assert "experiments/submission_dry_run/final_status.json" in names
    assert package["product_commit"]
    assert package["worktree_dirty"] is not None
    assert ".env" not in names


def test_phase18_package_contains_evaluator_docs_and_release_receipt(tmp_path: Path) -> None:
    result = build_submission(output=tmp_path / "complete.zip")
    names = {item["path"] for item in result.manifest["files"]}

    assert "docs/evaluator_ui_runbook.md" in names
    assert "docs/demo-and-defense.md" in names
    assert "docs/judge-qa.md" in names
    assert "docs/evidence-map.md" in names
    assert "docs/trajectory_provider_contract.md" in names
    assert "experiments/phase20/release_receipt.json" in names


def test_phase18_package_rejects_missing_opt_in_artifact(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="included artifact directory does not exist"):
        build_submission(output=tmp_path / "invalid.zip", include_artifact=tmp_path / "missing")
