from __future__ import annotations

from dataclasses import dataclass
import importlib.util
from pathlib import Path
import sys
from types import ModuleType
from typing import Any, Iterable, Mapping

from aios_track2.domain import Trajectory
from aios_track2.paths import discover_repo_root


@dataclass(frozen=True, slots=True)
class ChddResult:
    total_chdd_m: float
    summary: Mapping[str, Any]
    annual: tuple[Mapping[str, Any], ...]
    diagnostics: Mapping[str, Any]
    official_version: str
    provenance: str = "official-organizer-python"


class OfficialChddAdapter:
    """Thin project-owned adapter; formulas remain in the immutable package."""

    def __init__(self, module_path: str | Path | None = None) -> None:
        if module_path is None:
            repo_root = discover_repo_root()
            module_path = (
                repo_root
                / "external"
                / "organizer"
                / "chdd"
                / "original"
                / "extracted"
                / "CHDD_PYTHON"
                / "chdd_model.py"
            )
        self.module_path = Path(module_path)
        self._module = self._load_module(self.module_path)
        self._excel_module: ModuleType | None = None

    @staticmethod
    def _load_module(path: Path) -> ModuleType:
        if not path.is_file():
            raise FileNotFoundError(f"official CHDD module not found: {path}")
        spec = importlib.util.spec_from_file_location("aios_official_chdd", path)
        if spec is None or spec.loader is None:
            raise ImportError(f"cannot load official CHDD module: {path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    @property
    def required_columns(self) -> tuple[str, ...]:
        return tuple(self._module.REQUIRED_COLUMNS)

    @property
    def official_version(self) -> str:
        return str(self._module.VERSION)

    def evaluate(
        self,
        records: Iterable[Mapping[str, Any]],
        *,
        assumptions: Mapping[str, Any] | None = None,
        pumps: list[dict[str, Any]] | None = None,
        start_date: str | None = None,
        name: str = "AIOS candidate",
    ) -> ChddResult:
        normalized = [dict(record) for record in records]
        result = self._module.compute_calculation(
            normalized,
            headers=self.required_columns,
            assumptions=dict(assumptions or {}),
            pumps=pumps,
            start_date=start_date,
            name=name,
            source_file="project-owned adapter",
        )
        return ChddResult(
            total_chdd_m=float(result["summary"]["totalChddM"]),
            summary=result["summary"],
            annual=tuple(result["annual"]),
            diagnostics=result["diagnostics"],
            official_version=self.official_version,
        )

    def records_from_trajectory(self, trajectory: Trajectory) -> list[dict[str, Any]]:
        """Map explicit monthly quantities to official columns without estimating physics."""
        cumulative: dict[str, dict[str, float]] = {}
        records: list[dict[str, Any]] = []
        for point in trajectory.points:
            totals = cumulative.setdefault(point.well_id, {"liquid": 0.0, "oil": 0.0, "injection": 0.0})
            totals["liquid"] += point.monthly_liquid
            totals["oil"] += point.monthly_oil
            totals["injection"] += point.monthly_injection
            records.append(
                {
                    "DATA": point.date.isoformat(),
                    "well": point.well_id,
                    "WLPT": totals["liquid"],
                    "WLPR": point.wlpr,
                    "WOMT": totals["oil"],
                    "WOMR": point.womr,
                    "WWIR": point.wwir,
                    "WWIT": totals["injection"],
                    "THP": point.thp,
                    "BHP": point.bhp,
                    "WEFF": point.weff,
                    "WLPT_Diff": point.monthly_liquid,
                    "WOMT_Diff": point.monthly_oil,
                    "WWIT_Diff": point.monthly_injection,
                }
            )
        return records

    def load_source_records(self, path: str | Path) -> tuple[list[str], list[dict[str, Any]]]:
        """Delegate workbook/CSV parsing to the organizer-provided loader."""
        module = self._load_excel_module()
        return module.load_source_records(path)

    def load_norms(self, path: str | Path) -> tuple[dict[str, Any], list[dict[str, float]]]:
        """Delegate normative workbook parsing to the organizer-provided loader."""
        module = self._load_excel_module()
        return module.load_norms(path)

    def _load_excel_module(self) -> ModuleType:
        if self._excel_module is not None:
            return self._excel_module
        path = self.module_path.with_name("excel_io.py")
        spec = importlib.util.spec_from_file_location("aios_official_chdd_excel_io", path)
        if spec is None or spec.loader is None:
            raise ImportError(f"cannot load official CHDD Excel adapter: {path}")
        module = importlib.util.module_from_spec(spec)
        previous = sys.modules.get("chdd_model")
        sys.modules["chdd_model"] = self._module
        try:
            spec.loader.exec_module(module)
        finally:
            if previous is None:
                sys.modules.pop("chdd_model", None)
            else:
                sys.modules["chdd_model"] = previous
        self._excel_module = module
        return module
