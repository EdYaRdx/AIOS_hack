from __future__ import annotations

from dataclasses import dataclass, replace

from aios_track2.domain import ControlSchedule, ScheduleStep, WellControl, WellMode

from .models import ConstraintKind, ConstraintReport, ConstraintStatus, ConstraintViolation, RepairOperation


@dataclass(frozen=True, slots=True)
class ConstraintConfig:
    max_producer_liquid_rate: float | None = 500.0
    max_injection_rate: float | None = None
    max_rate_change: float | None = None
    allow_producer_to_injector_conversion: bool = True

    def __post_init__(self) -> None:
        for name in ("max_producer_liquid_rate", "max_injection_rate", "max_rate_change"):
            value = getattr(self, name)
            if value is not None and value <= 0:
                raise ValueError(f"{name} must be positive when configured")


class ConstraintEngine:
    def __init__(self, config: ConstraintConfig | None = None) -> None:
        self.config = config or ConstraintConfig()

    def evaluate_and_repair(self, schedule: ControlSchedule) -> ConstraintReport:
        violations: list[ConstraintViolation] = []
        repairs: list[RepairOperation] = []
        repaired_steps: list[ScheduleStep] = []
        previous: dict[str, WellControl] = {}

        has_injector = any(
            control.mode is WellMode.INJECTOR for step in schedule.steps for control in step.controls
        )
        if self.config.max_injection_rate is None and has_injector:
            violations.append(
                ConstraintViolation(
                    "max_injection_rate",
                    ConstraintKind.UNKNOWN_UNCONFIGURED,
                    ConstraintStatus.UNKNOWN,
                    "Organizer validation limit is not configured.",
                )
            )

        for step in schedule.steps:
            repaired_controls: list[WellControl] = []
            for control in step.controls:
                updated = control
                limit = (
                    self.config.max_producer_liquid_rate
                    if control.mode is WellMode.PRODUCER
                    else self.config.max_injection_rate
                    if control.mode is WellMode.INJECTOR
                    else None
                )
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

                repaired_controls.append(updated)
                previous[control.well_id] = updated
            repaired_steps.append(ScheduleStep(step.date, tuple(repaired_controls)))

        repaired_schedule = ControlSchedule(
            tuple(repaired_steps), name=schedule.name, provenance=schedule.provenance
        )
        hard = any(item.kind is ConstraintKind.HARD_REJECT for item in violations)
        unknown = any(item.kind is ConstraintKind.UNKNOWN_UNCONFIGURED for item in violations)
        return ConstraintReport(
            feasible=not hard,
            validation_ready=not hard and not unknown,
            schedule=repaired_schedule,
            violations=tuple(violations),
            repairs=tuple(repairs),
        )
