from __future__ import annotations

from dataclasses import dataclass, field, replace

from aios_track2.domain import ControlSchedule, ScheduleStep, WellControl, WellMode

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
    mode_locks: dict[str, tuple[str, ...]] = field(default_factory=dict)
    well_availability: dict[str, bool] = field(default_factory=dict)
    required_unknown_constraints: tuple[str, ...] = ("max_producer_liquid_rate", "max_injection_rate")

    def __post_init__(self) -> None:
        for name in (
            "max_producer_liquid_rate", "max_injection_rate", "max_rate_change",
            "bhp_min", "bhp_max", "thp_min", "thp_max",
            "field_production_cap", "field_injection_cap",
        ):
            value = getattr(self, name)
            if value is not None and value <= 0:
                raise ValueError(f"{name} must be positive when configured")
        if self.bhp_min is not None and self.bhp_max is not None and self.bhp_min > self.bhp_max:
            raise ValueError("bhp_min must not exceed bhp_max")
        if self.thp_min is not None and self.thp_max is not None and self.thp_min > self.thp_max:
            raise ValueError("thp_min must not exceed thp_max")
        for mapping_name in ("producer_rate_caps", "injection_rate_caps"):
            mapping = getattr(self, mapping_name)
            if any(float(value) <= 0 for value in mapping.values()):
                raise ValueError(f"{mapping_name} values must be positive")
        object.__setattr__(self, "producer_rate_caps", dict(self.producer_rate_caps))
        object.__setattr__(self, "injection_rate_caps", dict(self.injection_rate_caps))
        object.__setattr__(self, "mode_locks", {str(key): tuple(str(item) for item in value) for key, value in self.mode_locks.items()})
        object.__setattr__(self, "well_availability", dict(self.well_availability))
        object.__setattr__(self, "required_unknown_constraints", tuple(str(item) for item in self.required_unknown_constraints))


class ConstraintEngine:
    def __init__(self, config: ConstraintConfig | None = None) -> None:
        self.config = config or ConstraintConfig()

    def evaluate_and_repair(self, schedule: ControlSchedule) -> ConstraintReport:
        violations: list[ConstraintViolation] = []
        repairs: list[RepairOperation] = []
        repaired_steps: list[ScheduleStep] = []
        previous: dict[str, WellControl] = {}
        statuses: dict[str, ConstraintStatus] = {}
        unknown_constraints: list[str] = []

        def mark_unknown(name: str, message: str) -> None:
            if name not in self.config.required_unknown_constraints:
                return
            statuses[name] = ConstraintStatus.UNKNOWN
            unknown_constraints.append(name)
            violations.append(
                ConstraintViolation(
                    name,
                    ConstraintKind.UNKNOWN_UNCONFIGURED,
                    ConstraintStatus.UNKNOWN,
                    message,
                    knowledge=ConstraintKnowledge.UNKNOWN,
                )
            )

        has_producer = any(
            control.mode is WellMode.PRODUCER for step in schedule.steps for control in step.controls
        )
        has_injector = any(
            control.mode is WellMode.INJECTOR for step in schedule.steps for control in step.controls
        )
        if self.config.max_producer_liquid_rate is None and has_producer:
            mark_unknown("max_producer_liquid_rate", "Organizer producer-rate limit is not configured.")
        else:
            statuses["max_producer_liquid_rate"] = ConstraintStatus.SATISFIED if has_producer else ConstraintStatus.NOT_APPLICABLE
        if self.config.max_injection_rate is None and has_injector:
            mark_unknown("max_injection_rate", "Organizer validation limit is not configured.")
        else:
            statuses["max_injection_rate"] = ConstraintStatus.SATISFIED if has_injector else ConstraintStatus.NOT_APPLICABLE
        statuses["max_rate_change"] = (
            ConstraintStatus.SATISFIED if self.config.max_rate_change is not None else ConstraintStatus.NOT_APPLICABLE
        )
        statuses["producer_to_injector_conversion"] = ConstraintStatus.SATISFIED

        for step in schedule.steps:
            repaired_controls: list[WellControl] = []
            for control in step.controls:
                updated = control
                limit = self._rate_limit(control)
                if limit is not None and control.target_rate > limit:
                    violations.append(
                        ConstraintViolation(
                            "rate_limit",
                            ConstraintKind.REPAIRABLE,
                            ConstraintStatus.VIOLATED,
                            "Target rate exceeds configured limit and was clipped.",
                            control.well_id,
                            control.target_rate,
                            limit,
                            limit - control.target_rate,
                            knowledge=ConstraintKnowledge.KNOWN,
                        )
                    )
                    updated = replace(control, target_rate=limit)
                    repairs.append(
                        RepairOperation("rate_limit", control.well_id, step.date.isoformat(), control.target_rate, limit)
                    )

                prior = previous.get(control.well_id)
                if (
                    prior is not None
                    and prior.mode is WellMode.PRODUCER
                    and updated.mode is WellMode.INJECTOR
                    and not self.config.allow_producer_to_injector_conversion
                ):
                    violations.append(
                        ConstraintViolation(
                            "producer_to_injector_conversion",
                            ConstraintKind.HARD_REJECT,
                            ConstraintStatus.VIOLATED,
                            "Producer-to-injector conversion is disabled by configuration.",
                            control.well_id,
                            knowledge=ConstraintKnowledge.KNOWN,
                        )
                    )

                if (
                    self.config.max_rate_change is not None
                    and prior is not None
                    and prior.mode is not WellMode.SHUT
                    and updated.mode is not WellMode.SHUT
                ):
                    delta = abs(updated.target_rate - prior.target_rate)
                    if delta > self.config.max_rate_change:
                        direction = 1.0 if updated.target_rate >= prior.target_rate else -1.0
                        clipped = max(0.0, prior.target_rate + direction * self.config.max_rate_change)
                        violations.append(
                            ConstraintViolation(
                                "max_rate_change",
                                ConstraintKind.REPAIRABLE,
                                ConstraintStatus.VIOLATED,
                                "Rate change exceeds configured limit and was clipped.",
                                control.well_id,
                                delta,
                                self.config.max_rate_change,
                                self.config.max_rate_change - delta,
                            )
                        )
                        repairs.append(
                            RepairOperation(
                                "max_rate_change", control.well_id, step.date.isoformat(), updated.target_rate, clipped
                            )
                        )
                        updated = replace(updated, target_rate=clipped)

                allowed_modes = self.config.mode_locks.get(control.well_id)
                if allowed_modes and updated.mode.value not in set(allowed_modes):
                    statuses["mode_lock"] = ConstraintStatus.VIOLATED
                    violations.append(
                        ConstraintViolation(
                            "mode_lock",
                            ConstraintKind.HARD_REJECT,
                            ConstraintStatus.VIOLATED,
                            "Well mode is not permitted by the configured mode lock.",
                            control.well_id,
                            knowledge=ConstraintKnowledge.KNOWN,
                        )
                    )
                if control.well_id in self.config.well_availability and not self.config.well_availability[control.well_id]:
                    statuses["well_availability"] = ConstraintStatus.VIOLATED
                    violations.append(
                        ConstraintViolation(
                            "well_availability",
                            ConstraintKind.HARD_REJECT,
                            ConstraintStatus.VIOLATED,
                            "Well is marked unavailable in the scenario.",
                            control.well_id,
                            knowledge=ConstraintKnowledge.KNOWN,
                        )
                    )

                repaired_controls.append(updated)
                previous[control.well_id] = updated
            repaired_steps.append(ScheduleStep(step.date, tuple(repaired_controls)))

        repaired_schedule = ControlSchedule(
            tuple(repaired_steps), name=schedule.name, provenance=schedule.provenance
        )
        hard = any(item.kind is ConstraintKind.HARD_REJECT for item in violations)
        unknown = tuple(dict.fromkeys(unknown_constraints))
        if any(item.constraint == "producer_to_injector_conversion" and item.status is ConstraintStatus.VIOLATED for item in violations):
            statuses["producer_to_injector_conversion"] = ConstraintStatus.VIOLATED
        if any(item.constraint == "rate_limit" and item.status is ConstraintStatus.VIOLATED for item in violations):
            statuses["rate_limit"] = ConstraintStatus.VIOLATED
        return ConstraintReport(
            feasible=not hard,
            validation_ready=not hard and not unknown,
            schedule=repaired_schedule,
            violations=tuple(violations),
            repairs=tuple(repairs),
            constraint_status=statuses,
            unknown_constraints=unknown,
        )

    def _rate_limit(self, control: WellControl) -> float | None:
        if control.mode is WellMode.PRODUCER:
            values = [self.config.max_producer_liquid_rate, self.config.producer_rate_caps.get(control.well_id)]
        elif control.mode is WellMode.INJECTOR:
            values = [self.config.max_injection_rate, self.config.injection_rate_caps.get(control.well_id)]
        else:
            return None
        configured = [float(value) for value in values if value is not None]
        return min(configured) if configured else None
