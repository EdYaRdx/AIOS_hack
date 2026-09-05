from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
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
    # These fields are extracted from the organizer result and make the
    # economic basis explicit without exposing the calculator implementation.
    basis: Mapping[str, Any] = field(default_factory=dict)
    decomposition: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ChddRuntimeConfig:
    """Explicit inputs passed to the official CHDD implementation.

    The project owns this configuration boundary; assumptions and pump rows
    are forwarded to organizer code without reimplementing its economics.
    """

    calculation_start_date: date | str | None = None
    assumptions: Mapping[str, Any] = field(default_factory=dict)
    pumps: tuple[Mapping[str, Any], ...] = ()
    norms_path: Path | None = None

    def __post_init__(self) -> None:
        if self.calculation_start_date is not None:
            try:
                value = (
                    self.calculation_start_date.isoformat()
                    if isinstance(self.calculation_start_date, date)
                    else str(self.calculation_start_date)
                )
                date.fromisoformat(value)
            except ValueError as exc:
                raise ValueError("economic.calculation_start_date must be ISO date") from exc
        if not isinstance(self.assumptions, Mapping):
            raise ValueError("economic.assumptions must be an object")
        if any(not isinstance(pump, Mapping) for pump in self.pumps):
            raise ValueError("economic.pumps must contain objects")
        if self.norms_path is not None and (self.assumptions or self.pumps):
            raise ValueError("economic.norms_path cannot be combined with inline assumptions or pumps")

    def to_dict(self) -> dict[str, Any]:
        return {
            "calculation_start_date": _iso_date(self.calculation_start_date),
            "assumptions": dict(self.assumptions),
            "pumps": [dict(pump) for pump in self.pumps],
            "norms_path": str(self.norms_path) if self.norms_path is not None else None,
        }


class OfficialChddAdapter:
    """Thin project-owned adapter; formulas remain in the immutable package."""

    def __init__(
        self,
        module_path: str | Path | None = None,
        *,
        runtime_config: ChddRuntimeConfig | None = None,
    ) -> None:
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
        self.runtime_config = runtime_config or ChddRuntimeConfig()
        self._resolved_configuration: dict[str, Any] | None = None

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
        configuration = self.effective_configuration()
        result = self._module.compute_calculation(
            normalized,
            headers=self.required_columns,
            assumptions=dict(configuration["assumptions"] if assumptions is None else assumptions),
            pumps=list(configuration["pumps"] if pumps is None else pumps),
            start_date=start_date if start_date is not None else configuration["calculation_start_date"],
            name=name,
            source_file="project-owned adapter",
        )
        return ChddResult(
            total_chdd_m=float(result["summary"]["totalChddM"]),
            summary=result["summary"],
            annual=tuple(result["annual"]),
            diagnostics=result["diagnostics"],
            official_version=self.official_version,
            basis={
                "authority": "OfficialChddAdapter/Official CHDD",
                "calculator": "official-organizer-python",
                "official_version": self.official_version,
                "provenance": "official-organizer-python",
                "source_file": "project-owned adapter",
                "period": {
                    "source_start": result.get("minDate"),
                    "source_end": result.get("maxDate"),
                    "calculation_start": result.get("startDate"),
                },
                "discounting": {
                    "origin": "calculation_start_year",
                    "start_year_factor": 1.0,
                    "wacc_rate": configuration["assumptions"].get("waccRate"),
                },
                "economic_basis": (
                    "optimization_rebased_2007"
                    if str(result.get("startDate", ""))[:4] == "2007"
                    else "official_chdd_calculation"
                ),
            },
            decomposition=_decomposition(result),
        )

    def effective_configuration(self) -> dict[str, Any]:
        """Return the exact serializable inputs used for an evaluation.

        Organizer methodology locks and calculation formulas remain in the
        immutable organizer module. This method only resolves input sources so
        reports cannot hide which defaults or explicit values were used.
        """
        if self._resolved_configuration is not None:
            return self._resolved_configuration
        config = self.runtime_config
        if config.norms_path is not None:
            assumptions, pumps = self.load_norms(config.norms_path)
            source = "norms_file"
            assumptions_source = str(config.norms_path)
            pumps_source = str(config.norms_path)
        else:
            assumptions = dict(self._module.DEFAULT_ASSUMPTIONS)
            pumps = [dict(pump) for pump in self._module.DEFAULT_PUMPS]
            if config.assumptions:
                assumptions.update(config.assumptions)
            if config.pumps:
                pumps = [dict(pump) for pump in config.pumps]
            source = "scenario_inline" if config.assumptions or config.pumps else "official_defaults"
            assumptions_source = "scenario_inline" if config.assumptions else "official_defaults"
            pumps_source = "scenario_inline" if config.pumps else "official_defaults"
        self._resolved_configuration = {
            "source": source,
            "assumptions_source": assumptions_source,
            "pumps_source": pumps_source,
            "calculation_start_date": _iso_date(config.calculation_start_date),
            "assumptions": assumptions,
            "pumps": pumps,
            "norms_path": str(config.norms_path) if config.norms_path is not None else None,
            "official_version": self.official_version,
            "provenance": "official-organizer-python",
        }
        return self._resolved_configuration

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


def _iso_date(value: date | str | None) -> str | None:
    if value is None:
        return None
    return value.isoformat() if isinstance(value, date) else str(value)


def _decomposition(result: Mapping[str, Any]) -> dict[str, Any]:
    """Expose exact calculator totals; this function intentionally has no formula."""
    monthly = result.get("fieldMonthly", ())
    totals = {
        "discounted_inflow_m": sum(float(item.get("discountedInflowM", 0.0)) for item in monthly),
        "discounted_outflow_m": sum(float(item.get("discountedOutflowM", 0.0)) for item in monthly),
        "revenue_m": sum(float(item.get("revenueM", 0.0)) for item in monthly),
        "capex_m": sum(float(item.get("capexM", 0.0)) for item in monthly),
        "opex_m": sum(float(item.get("opexM", 0.0)) for item in monthly),
        "deductions_m": sum(float(item.get("deductionsM", 0.0)) for item in monthly),
        "profit_tax_m": sum(float(item.get("profitTaxM", 0.0)) for item in monthly),
        "fcf_m": sum(float(item.get("fcfM", 0.0)) for item in monthly),
        "chdd_m": sum(float(item.get("chddM", 0.0)) for item in monthly),
    }
    summary = result.get("summary", {})
    events = result.get("events", ())
    event_counts: dict[str, int] = {}
    for event in events:
        event_type = str(event.get("type", "unknown"))
        event_counts[event_type] = event_counts.get(event_type, 0) + 1
    return {
        "periods": len(monthly),
        "components": totals,
        "event_counts": dict(sorted(event_counts.items())),
        "summary_event_counts": {
            "pump_changes": summary.get("pumpChanges", 0),
            "start_stop": summary.get("startStopCount", 0),
            "conversions": summary.get("conversionCount", 0),
        },
        "negative_rows_excluded": result.get("diagnostics", {}).get("excludedNegativeRows", 0),
    }
