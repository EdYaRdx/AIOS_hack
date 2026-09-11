from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Any, Mapping

from aios_track2.domain import Trajectory, WellMode

from .engine import ConstraintConfig
from .models import ConstraintKind, ConstraintKnowledge, ConstraintStatus, ConstraintViolation, TrajectoryConstraintReport


class TrajectoryConstraintEngine:
    """Deterministic post-provider enforcement for final field constraints."""

    def __init__(self, config: ConstraintConfig) -> None:
        self.config = config

    def evaluate(self, trajectory: Trajectory) -> TrajectoryConstraintReport:
        violations: list[ConstraintViolation] = []
        statuses: dict[str, ConstraintStatus] = {}
        unknown: list[str] = []
        diagnostics: dict[str, Any] = {}
        daily_liquid: dict[date, float] = defaultdict(float)
        daily_injection: dict[date, float] = defaultdict(float)
        monthly_liquid: dict[date, float] = defaultdict(float)
        monthly_injection: dict[date, float] = defaultdict(float)
        fields = _available_fields(trajectory.metadata)
        bhp_available = fields is None or "bhp" in fields
        bhp_unit = _source_unit(trajectory.metadata, "BHP")

        def mark_unknown(name: str, message: str) -> None:
            statuses[name] = ConstraintStatus.UNKNOWN
            unknown.append(name)
            violations.append(ConstraintViolation(name, ConstraintKind.UNKNOWN_UNCONFIGURED, ConstraintStatus.UNKNOWN, message, knowledge=ConstraintKnowledge.UNKNOWN))

        for point in trajectory.points:
            daily_liquid[point.date] += float(point.wlpr)
            daily_injection[point.date] += float(point.wwir)
            monthly_liquid[point.date] += float(point.monthly_liquid)
            monthly_injection[point.date] += float(point.monthly_injection)
            if point.mode is WellMode.PRODUCER and self.config.max_producer_liquid_rate is not None:
                statuses.setdefault("trajectory_producer_rate", ConstraintStatus.SATISFIED)
                if point.wlpr > self.config.max_producer_liquid_rate:
                    statuses["trajectory_producer_rate"] = ConstraintStatus.VIOLATED
                    violations.append(self._hard("trajectory_producer_rate", point.well_id, point.wlpr, self.config.max_producer_liquid_rate, "Predicted producer rate exceeds the configured per-well limit."))
            if point.mode is WellMode.INJECTOR and self.config.max_injection_rate is not None:
                statuses.setdefault("trajectory_injection_rate", ConstraintStatus.SATISFIED)
                if point.wwir > self.config.max_injection_rate:
                    statuses["trajectory_injection_rate"] = ConstraintStatus.VIOLATED
                    violations.append(self._hard("trajectory_injection_rate", point.well_id, point.wwir, self.config.max_injection_rate, "Predicted injector rate exceeds the configured per-well limit."))
            for name, value, lower, upper in (("bhp_range", point.bhp, self.config.bhp_min, self.config.bhp_max), ("thp_range", point.thp, self.config.thp_min, self.config.thp_max)):
                if lower is None and upper is None:
                    continue
                statuses.setdefault(name, ConstraintStatus.SATISFIED)
                out = (lower is not None and point.mode is not WellMode.SHUT and value < lower) or (upper is not None and value > upper)
                if out:
                    statuses[name] = ConstraintStatus.VIOLATED
                    limit = upper if upper is not None and value > upper else lower
                    violations.append(self._hard(name, point.well_id, value, float(limit), "Trajectory pressure value is outside the configured range."))
            if point.mode is WellMode.PRODUCER and self.config.producer_bhp_min is not None and bhp_available:
                statuses.setdefault("producer_bhp", ConstraintStatus.SATISFIED)
                observed = _pressure_atm(point.bhp, bhp_unit)
                if observed < self.config.producer_bhp_min:
                    statuses["producer_bhp"] = ConstraintStatus.VIOLATED
                    violations.append(self._hard("producer_bhp", point.well_id, observed, self.config.producer_bhp_min, "Producer BHP is below the final organizer minimum."))
            if point.mode is WellMode.INJECTOR and self.config.injector_bhp_max is not None and bhp_available:
                statuses.setdefault("injector_bhp", ConstraintStatus.SATISFIED)
                observed = _pressure_atm(point.bhp, bhp_unit)
                if observed > self.config.injector_bhp_max:
                    statuses["injector_bhp"] = ConstraintStatus.VIOLATED
                    violations.append(self._hard("injector_bhp", point.well_id, observed, self.config.injector_bhp_max, "Injector BHP exceeds the final organizer maximum."))

        if self.config.producer_bhp_min is not None and not bhp_available:
            mark_unknown("producer_bhp", "UNVALIDATED_AT_SURROGATE_FIDELITY: BHP is not present in provider output.")
        if self.config.injector_bhp_max is not None and not bhp_available:
            mark_unknown("injector_bhp", "UNVALIDATED_AT_SURROGATE_FIDELITY: BHP is not present in provider output.")
        diagnostics["pressure_units"] = {"source_bhp": bhp_unit or "atm_assumed_for_unlabelled_typed_trajectory", "comparison": "atm"}

        for name, values, limit in (("total_liquid", daily_liquid, self.config.field_production_cap), ("total_injection", daily_injection, self.config.field_injection_cap)):
            if limit is None:
                statuses[name] = ConstraintStatus.NOT_APPLICABLE
                continue
            maximum = max(values.values(), default=0.0)
            maximum_date = min((key for key, value in values.items() if value == maximum), default=None)
            failing = tuple(key for key, value in values.items() if value > limit)
            statuses[name] = ConstraintStatus.VIOLATED if failing else ConstraintStatus.SATISFIED
            diagnostics[name] = {"max": maximum, "date_of_max": maximum_date.isoformat() if maximum_date else None, "violation_count": len(failing), "unit": "m3/day", "basis": "sum_WLPR" if name == "total_liquid" else "sum_WWIR"}
            for value in failing:
                violations.append(self._hard(name, None, values[value], limit, f"Field {name.replace('_', ' ')} exceeds the final organizer cap on {value.isoformat()}."))
            legacy = "field_production_cap" if name == "total_liquid" else "field_injection_cap"
            statuses[legacy] = statuses[name]

        self._evaluate_compensation(monthly_liquid, monthly_injection, statuses, violations, diagnostics)
        self._evaluate_reservoir_pressure(trajectory.metadata, statuses, violations, unknown, diagnostics)
        return TrajectoryConstraintReport(
            feasible=not any(item.kind is ConstraintKind.HARD_REJECT for item in violations),
            constraint_status=statuses,
            violations=tuple(violations),
            unknown_constraints=tuple(dict.fromkeys(unknown)),
            diagnostics=diagnostics,
        )

    def _evaluate_compensation(self, liquid: Mapping[date, float], injection: Mapping[date, float], statuses: dict[str, ConstraintStatus], violations: list[ConstraintViolation], diagnostics: dict[str, Any]) -> None:
        if self.config.compensation_lower is None or self.config.compensation_upper is None:
            statuses["compensation"] = ConstraintStatus.NOT_APPLICABLE
            return
        dates = sorted(set(liquid) | set(injection))
        monthly: list[tuple[date, float | None]] = [(value, injection.get(value, 0.0) / liquid[value] if liquid.get(value, 0.0) > 0 else None) for value in dates]
        rolling: list[tuple[date, float]] = []
        for index, (value, _) in enumerate(monthly):
            window = [ratio for _, ratio in monthly[max(0, index - self.config.compensation_window_months + 1): index + 1] if ratio is not None]
            if window:
                rolling.append((value, sum(window) / len(window)))
        lower, upper = self.config.compensation_lower, self.config.compensation_upper
        outside = [(value, ratio) for value, ratio in rolling if ratio < lower or ratio > upper]
        statuses["compensation"] = ConstraintStatus.VIOLATED if outside else ConstraintStatus.SATISFIED
        for value, ratio in outside:
            violations.append(ConstraintViolation("compensation", ConstraintKind.WARNING, ConstraintStatus.VIOLATED, f"Three-month rolling compensation preference is outside [{lower}, {upper}] on {value.isoformat()}.", observed=ratio, knowledge=ConstraintKnowledge.KNOWN))
        diagnostics["compensation"] = {
            "formula": "field_monthly_water_injection / field_monthly_liquid_production",
            "window_months": self.config.compensation_window_months,
            "initial_window_semantics": "trailing_expanding_1_then_2_then_3_month_arithmetic_mean",
            "months_total": len(dates),
            "months_evaluated": len(rolling),
            "inside_count": len(rolling) - len(outside),
            "outside_count": len(outside),
            "inside_share": (len(rolling) - len(outside)) / len(rolling) if rolling else None,
            "minimum": min((ratio for _, ratio in rolling), default=None),
            "maximum": max((ratio for _, ratio in rolling), default=None),
            "worst_dates": [value.isoformat() for value, _ in outside],
            "enforcement": "preference_warning_not_hard_reject",
        }

    def _evaluate_reservoir_pressure(self, metadata: Mapping[str, Any], statuses: dict[str, ConstraintStatus], violations: list[ConstraintViolation], unknown: list[str], diagnostics: dict[str, Any]) -> None:
        limit = self.config.reservoir_pressure_min
        if limit is None:
            statuses["reservoir_pressure"] = ConstraintStatus.NOT_APPLICABLE
            return
        values = _reservoir_pressure_values(metadata)
        if values is None:
            statuses["reservoir_pressure"] = ConstraintStatus.UNKNOWN
            unknown.append("reservoir_pressure")
            violations.append(ConstraintViolation("reservoir_pressure", ConstraintKind.UNKNOWN_UNCONFIGURED, ConstraintStatus.UNKNOWN, "UNVALIDATED_AT_SURROGATE_FIDELITY: average reservoir pressure is absent from provider output.", knowledge=ConstraintKnowledge.UNKNOWN))
            diagnostics["reservoir_pressure"] = {"status": "UNVALIDATED_AT_SURROGATE_FIDELITY", "minimum": None, "violation_count": None, "unit": "atm"}
            return
        failing = [(key, value) for key, value in values if value < limit]
        statuses["reservoir_pressure"] = ConstraintStatus.VIOLATED if failing else ConstraintStatus.SATISFIED
        diagnostics["reservoir_pressure"] = {"status": statuses["reservoir_pressure"].value, "minimum": min((value for _, value in values), default=None), "violation_count": len(failing), "unit": "atm"}
        for value_date, observed in failing:
            violations.append(self._hard("reservoir_pressure", None, observed, limit, f"Average reservoir pressure is below the final organizer minimum on {value_date}."))

    @staticmethod
    def _hard(name: str, well_id: str | None, observed: float, limit: float, message: str) -> ConstraintViolation:
        return ConstraintViolation(name, ConstraintKind.HARD_REJECT, ConstraintStatus.VIOLATED, message, well_id, observed, limit, limit - observed, ConstraintKnowledge.KNOWN)


def _available_fields(metadata: Mapping[str, Any]) -> set[str] | None:
    values = metadata.get("available_fields")
    return {str(item).lower() for item in values} if isinstance(values, (list, tuple, set)) else None


def _source_unit(metadata: Mapping[str, Any], field: str) -> str | None:
    values = metadata.get("source_units")
    return str(values.get(field)) if isinstance(values, Mapping) and values.get(field) else None


def _pressure_atm(value: float, unit: str | None) -> float:
    normalized = (unit or "atm").upper()
    if normalized in {"BAR", "BARA", "BARSA"}:
        return float(value) / 1.01325
    return float(value)


def _reservoir_pressure_values(metadata: Mapping[str, Any]) -> tuple[tuple[str, float], ...] | None:
    raw = metadata.get("average_reservoir_pressure_atm")
    if isinstance(raw, Mapping):
        return tuple(sorted((str(key), float(value)) for key, value in raw.items()))
    if isinstance(raw, (list, tuple)):
        values: list[tuple[str, float]] = []
        for index, item in enumerate(raw):
            if isinstance(item, Mapping):
                values.append((str(item.get("date", index)), float(item["value"])))
            else:
                values.append((str(index), float(item)))
        return tuple(values)
    return None
