from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Mapping

from aios_track2.domain import ControlSchedule, ScheduleStep, WellControl, WellMode

from .final_profile import get_final_constraint_profile
from .models import (
    ConstraintKind,
    ConstraintKnowledge,
    ConstraintReport,
    ConstraintStatus,
    ConstraintViolation,
    RepairOperation,
)


@dataclass(frozen=True, slots=True)
class ConstraintConfig:
    max_producer_liquid_rate: float | None = 500.0
    max_injection_rate: float | None = None
    max_rate_change: float | None = None
    allow_producer_to_injector_conversion: bool = True
    producer_rate_caps: dict[str, float] = field(default_factory=dict)
    injection_rate_caps: dict[str, float] = field(default_factory=dict)
    bhp_min: float | None = None
    bhp_max: float | None = None
    thp_min: float | None = None
    thp_max: float | None = None
    field_production_cap: float | None = None
    field_injection_cap: float | None = None
    producer_bhp_min: float | None = None
    injector_bhp_max: float | None = None
    reservoir_pressure_min: float | None = None
    compensation_lower: float | None = None
    compensation_upper: float | None = None
    compensation_window_months: int = 3
    constraint_profile_id: str | None = None
    mode_locks: dict[str, tuple[str, ...]] = field(default_factory=dict)
    well_availability: dict[str, bool] = field(default_factory=dict)
    required_unknown_constraints: tuple[str, ...] = ("max_producer_liquid_rate", "max_injection_rate")

    def __post_init__(self) -> None:
        for name in (
            "max_producer_liquid_rate", "max_injection_rate", "max_rate_change",
            "bhp_min", "bhp_max", "thp_min", "thp_max",
            "field_production_cap", "field_injection_cap", "producer_bhp_min",
            "injector_bhp_max", "reservoir_pressure_min", "compensation_lower",
            "compensation_upper",
        ):
            value = getattr(self, name)
            if value is not None and value <= 0:
                raise ValueError(f"{name} must be positive when configured")
        if self.bhp_min is not None and self.bhp_max is not None and self.bhp_min > self.bhp_max:
            raise ValueError("bhp_min must not exceed bhp_max")
        if self.thp_min is not None and self.thp_max is not None and self.thp_min > self.thp_max:
            raise ValueError("thp_min must not exceed thp_max")
        if self.compensation_lower is not None and self.compensation_upper is not None and self.compensation_lower > self.compensation_upper:
            raise ValueError("compensation_lower must not exceed compensation_upper")
        if self.compensation_window_months < 1:
            raise ValueError("compensation_window_months must be positive")
        for mapping_name in ("producer_rate_caps", "injection_rate_caps"):
            mapping = getattr(self, mapping_name)
            if any(float(value) <= 0 for value in mapping.values()):
                raise ValueError(f"{mapping_name} values must be positive")
        if self.constraint_profile_id is not None:
            get_final_constraint_profile(self.constraint_profile_id)
        object.__setattr__(self, "producer_rate_caps", dict(self.producer_rate_caps))
        object.__setattr__(self, "injection_rate_caps", dict(self.injection_rate_caps))
        object.__setattr__(self, "mode_locks", {str(key): tuple(str(item) for item in value) for key, value in self.mode_locks.items()})
        object.__setattr__(self, "well_availability", dict(self.well_availability))
        object.__setattr__(self, "required_unknown_constraints", tuple(str(item) for item in self.required_unknown_constraints))


def constraint_config_from_payload(payload: Mapping[str, Any]) -> ConstraintConfig:
    values = dict(payload)
    profile = get_final_constraint_profile(values.get("constraint_profile_id"))
    if profile is not None:
        configured = profile.constraint_config_kwargs()
        configured.update(values)
        values = configured
    return ConstraintConfig(**values)


class ConstraintEngine:
    def __init__(self, config: ConstraintConfig | None = None) -> None:
        self.config = config or ConstraintConfig()
        self.profile = get_final_constraint_profile(self.config.constraint_profile_id)

    def evaluate_and_repair(self, schedule: ControlSchedule) -> ConstraintReport:
        violations: list[ConstraintViolation] = []
        repairs: list[RepairOperation] = []
        repaired_steps: list[ScheduleStep] = []
        previous: dict[str, WellControl] = {}
        statuses: dict[str, ConstraintStatus] = {}
        unknown_constraints: list[str] = []
        diagnostics: dict[str, Any] = {}

        def hard(name: str, message: str, *, observed: float | None = None, limit: float | None = None) -> None:
            statuses[name] = ConstraintStatus.VIOLATED
            violations.append(ConstraintViolation(name, ConstraintKind.HARD_REJECT, ConstraintStatus.VIOLATED, message, observed=observed, limit=limit, margin=(limit - observed) if observed is not None and limit is not None else None, knowledge=ConstraintKnowledge.KNOWN))

        def mark_unknown(name: str, message: str) -> None:
            if name not in self.config.required_unknown_constraints:
                return
            statuses[name] = ConstraintStatus.UNKNOWN
            unknown_constraints.append(name)
            violations.append(ConstraintViolation(name, ConstraintKind.UNKNOWN_UNCONFIGURED, ConstraintStatus.UNKNOWN, message, knowledge=ConstraintKnowledge.UNKNOWN))

        has_producer = any(c.mode is WellMode.PRODUCER for s in schedule.steps for c in s.controls)
        has_injector = any(c.mode is WellMode.INJECTOR for s in schedule.steps for c in s.controls)
        if self.config.max_producer_liquid_rate is None and has_producer:
            mark_unknown("max_producer_liquid_rate", "Organizer producer-rate limit is not configured.")
        else:
            statuses["max_producer_liquid_rate"] = ConstraintStatus.SATISFIED if has_producer else ConstraintStatus.NOT_APPLICABLE
        if self.config.max_injection_rate is None and has_injector:
            mark_unknown("max_injection_rate", "Organizer validation limit is not configured.")
        else:
            statuses["max_injection_rate"] = ConstraintStatus.SATISFIED if has_injector else ConstraintStatus.NOT_APPLICABLE
        statuses["max_rate_change"] = ConstraintStatus.SATISFIED if self.config.max_rate_change is not None else ConstraintStatus.NOT_APPLICABLE
        statuses["producer_to_injector_conversion"] = ConstraintStatus.SATISFIED

        if self.profile is not None:
            dates = tuple(step.date for step in schedule.steps)
            period_ok = dates == self.profile.management_dates
            statuses["AIOS_period_only"] = ConstraintStatus.SATISFIED if period_ok else ConstraintStatus.VIOLATED
            diagnostics["schedule_period"] = {
                "min_date": min(dates).isoformat() if dates else None,
                "max_date": max(dates).isoformat() if dates else None,
                "months": len(dates),
                "expected_months": self.profile.management_months,
                "historical_control_rows": sum(1 for step in schedule.steps if step.date < self.profile.management_start for _ in step.controls),
                "AIOS_period_only": period_ok,
            }
            if not period_ok:
                hard("AIOS_period_only", "Schedule must contain exactly the 224 AIOS management months.")

        repair_application_count = 0
        for step in schedule.steps:
            repaired_controls: list[WellControl] = []
            for control in step.controls:
                updated = control
                limit = self._rate_limit(control)
                if limit is not None and control.target_rate > limit:
                    violations.append(ConstraintViolation("rate_limit", ConstraintKind.REPAIRABLE, ConstraintStatus.VIOLATED, "Target rate exceeds configured limit and was clipped.", control.well_id, control.target_rate, limit, limit - control.target_rate))
                    updated = replace(control, target_rate=limit)
                    repairs.append(RepairOperation("rate_limit", control.well_id, step.date.isoformat(), control.target_rate, limit, control.mode.value, control.mode.value))
                prior = previous.get(control.well_id)
                if prior is not None and prior.mode is WellMode.PRODUCER and updated.mode is WellMode.INJECTOR and not self.config.allow_producer_to_injector_conversion:
                    statuses["producer_to_injector_conversion"] = ConstraintStatus.VIOLATED
                    violations.append(ConstraintViolation("producer_to_injector_conversion", ConstraintKind.HARD_REJECT, ConstraintStatus.VIOLATED, "Producer-to-injector conversion is disabled by configuration.", control.well_id))
                if self.config.max_rate_change is not None and prior is not None and prior.mode is not WellMode.SHUT and updated.mode is not WellMode.SHUT:
                    delta = abs(updated.target_rate - prior.target_rate)
                    if delta > self.config.max_rate_change:
                        direction = 1.0 if updated.target_rate >= prior.target_rate else -1.0
                        clipped = max(0.0, prior.target_rate + direction * self.config.max_rate_change)
                        violations.append(ConstraintViolation("max_rate_change", ConstraintKind.REPAIRABLE, ConstraintStatus.VIOLATED, "Rate change exceeds configured limit and was clipped.", control.well_id, delta, self.config.max_rate_change, self.config.max_rate_change - delta))
                        repairs.append(RepairOperation("max_rate_change", control.well_id, step.date.isoformat(), updated.target_rate, clipped, updated.mode.value, updated.mode.value))
                        updated = replace(updated, target_rate=clipped)
                allowed_modes = self.config.mode_locks.get(control.well_id)
                if allowed_modes and updated.mode.value not in set(allowed_modes):
                    statuses["mode_lock"] = ConstraintStatus.VIOLATED
                    violations.append(ConstraintViolation("mode_lock", ConstraintKind.HARD_REJECT, ConstraintStatus.VIOLATED, "Well mode is not permitted by the configured mode lock.", control.well_id))
                if control.well_id in self.config.well_availability and not self.config.well_availability[control.well_id]:
                    statuses["well_availability"] = ConstraintStatus.VIOLATED
                    violations.append(ConstraintViolation("well_availability", ConstraintKind.HARD_REJECT, ConstraintStatus.VIOLATED, "Well is marked unavailable in the scenario.", control.well_id))
                repaired_controls.append(updated)

            if self.profile is not None:
                controls = {item.well_id: item for item in repaired_controls}
                for repair in self.profile.repairs:
                    if not repair.contains(step.date):
                        continue
                    before = controls.get(repair.well_id)
                    if before is None or before.mode is not WellMode.SHUT or before.target_rate != 0.0:
                        controls[repair.well_id] = WellControl(repair.well_id, WellMode.SHUT, 0.0, "SHUT", {"mandatory_repair": True, "constraint_profile_id": self.profile.profile_id})
                        repairs.append(RepairOperation("mandatory_repair", repair.well_id, step.date.isoformat(), before.target_rate if before else 0.0, 0.0, before.mode.value if before else None, WellMode.SHUT.value))
                        repair_application_count += 1
                repaired_controls = sorted(controls.values(), key=lambda item: item.well_id)

            for updated in repaired_controls:
                previous[updated.well_id] = updated
            repaired_steps.append(ScheduleStep(step.date, tuple(repaired_controls)))

        repaired_schedule = ControlSchedule(tuple(repaired_steps), name=schedule.name, provenance=schedule.provenance)
        if self.profile is not None:
            statuses["repair_calendar"] = ConstraintStatus.SATISFIED
            diagnostics["repair_calendar"] = {"mandatory_repairs_count": len(self.profile.repairs), "overlay_application_count": repair_application_count, "interval_semantics": "[start,end)"}

        for name, mode, cap in (
            ("total_liquid", WellMode.PRODUCER, self.config.field_production_cap),
            ("total_injection", WellMode.INJECTOR, self.config.field_injection_cap),
        ):
            if cap is None:
                statuses[name] = ConstraintStatus.NOT_APPLICABLE
                continue
            before_totals = {step.date: sum(control.target_rate for control in step.controls if control.mode is mode) for step in repaired_schedule.steps}
            adjusted_steps: list[ScheduleStep] = []
            scaled_dates = 0
            for step in repaired_schedule.steps:
                total = before_totals[step.date]
                if total <= cap:
                    adjusted_steps.append(step)
                    continue
                scaled_dates += 1
                factor = cap / total
                adjusted: list[WellControl] = []
                for control in step.controls:
                    if control.mode is not mode:
                        adjusted.append(control)
                        continue
                    after = control.target_rate * factor
                    adjusted.append(replace(control, target_rate=after))
                    repairs.append(RepairOperation(f"{name}_control_cap", control.well_id, step.date.isoformat(), control.target_rate, after, control.mode.value, control.mode.value))
                realized = sum(item.target_rate for item in adjusted if item.mode is mode)
                if realized > cap:
                    last_index = max(index for index, item in enumerate(adjusted) if item.mode is mode and item.target_rate > 0)
                    adjusted[last_index] = replace(adjusted[last_index], target_rate=adjusted[last_index].target_rate - (realized - cap))
                adjusted_steps.append(ScheduleStep(step.date, tuple(adjusted)))
                violations.append(ConstraintViolation(f"{name}_control_cap", ConstraintKind.REPAIRABLE, ConstraintStatus.VIOLATED, f"Proposed field total exceeded {cap:g} m3/day and was proportionally scaled.", observed=total, limit=cap, margin=cap - total))
            repaired_schedule = ControlSchedule(tuple(adjusted_steps), name=repaired_schedule.name, provenance=repaired_schedule.provenance)
            totals = {step.date: sum(control.target_rate for control in step.controls if control.mode is mode) for step in repaired_schedule.steps}
            maximum = max(totals.values(), default=0.0)
            maximum_date = min((value for value, total in totals.items() if total == maximum), default=None)
            statuses[name] = ConstraintStatus.SATISFIED
            diagnostics[f"control_{name}"] = {"max": maximum, "date_of_max": maximum_date.isoformat() if maximum_date else None, "violation_count": 0, "pre_repair_max": max(before_totals.values(), default=0.0), "scaled_timestep_count": scaled_dates, "unit": "m3/day"}

        hard_present = any(item.kind is ConstraintKind.HARD_REJECT for item in violations)
        unknown = tuple(dict.fromkeys(unknown_constraints))
        if any(item.constraint == "rate_limit" and item.status is ConstraintStatus.VIOLATED for item in violations):
            statuses["rate_limit"] = ConstraintStatus.VIOLATED
        return ConstraintReport(feasible=not hard_present, validation_ready=not hard_present and not unknown, schedule=repaired_schedule, violations=tuple(violations), repairs=tuple(repairs), constraint_status=statuses, unknown_constraints=unknown, diagnostics=diagnostics)

    def _rate_limit(self, control: WellControl) -> float | None:
        if control.mode is WellMode.PRODUCER:
            values = [self.config.max_producer_liquid_rate, self.config.producer_rate_caps.get(control.well_id)]
        elif control.mode is WellMode.INJECTOR:
            values = [self.config.max_injection_rate, self.config.injection_rate_caps.get(control.well_id)]
        else:
            return None
        configured = [float(value) for value in values if value is not None]
        return min(configured) if configured else None


__all__ = ["ConstraintConfig", "ConstraintEngine", "constraint_config_from_payload"]
