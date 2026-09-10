from pathlib import Path
import zipfile

from aios_track2.runtime.packaging import build_submission


REPO_ROOT = Path(__file__).resolve().parents[1]
ACTIVE_DOCS = (
    "docs/README.md",
    "docs/getting-started.md",
    "docs/architecture.md",
    "docs/user-guide.md",
    "docs/operator-guide.md",
    "docs/physical-verification.md",
    "docs/h14-evidence.md",
    "docs/economics-and-chdd.md",
    "docs/artifacts.md",
    "docs/reproducibility.md",
    "docs/api.md",
    "docs/troubleshooting.md",
    "docs/requirements-compliance.md",
    "docs/limitations.md",
    "docs/release-readiness.md",
    "docs/documentation-map.md",
    "docs/release-candidate-runbook.md",
    "docs/evaluator-briefing.md",
    "docs/EVALUATOR_BRIEF.md",
    "docs/JUDGE_QA.md",
    "docs/DEMO_5_MIN.md",
)


def test_active_documentation_is_present_and_linked_from_the_hub() -> None:
    hub = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")
    for relative_path in ACTIVE_DOCS:
        assert (REPO_ROOT / relative_path).is_file()
        assert relative_path.removeprefix("docs/") in hub


def test_release_package_contains_active_documentation_without_local_env(tmp_path: Path) -> None:
    result = build_submission(output=tmp_path / "submission.zip")
    with zipfile.ZipFile(result.output) as archive:
        names = set(archive.namelist())

    assert set(ACTIVE_DOCS).issubset(names)
    assert "docs/decisions/0008-physical-verification-lane.md" in names
    assert ".env" not in names
    assert all(not name.startswith("artifact/") for name in names)
