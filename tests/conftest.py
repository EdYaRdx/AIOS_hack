from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
CHDD_MODULE = (
    REPO_ROOT
    / "external"
    / "organizer"
    / "chdd"
    / "original"
    / "extracted"
    / "CHDD_PYTHON"
    / "chdd_model.py"
)

# These modules exercise the organizer CHDD boundary directly or through the
# runnable integration paths. A public-safe checkout can skip them explicitly.
ORGANIZER_CHDD_TESTS = {
    "test_active_learning.py",
    "test_chdd_adapter.py",
    "test_cli_api.py",
    "test_mas.py",
    "test_optimization.py",
    "test_phase1_integration.py",
    "test_sparse_optimizer.py",
}


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    if CHDD_MODULE.is_file():
        return
    skip = pytest.mark.skip(
        reason="official organizer CHDD assets are not bootstrapped in this checkout"
    )
    for item in items:
        if Path(str(item.fspath)).name in ORGANIZER_CHDD_TESTS:
            item.add_marker(skip)
