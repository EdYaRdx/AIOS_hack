from __future__ import annotations

from collections import defaultdict
from typing import Any

from aios_track2.domain import Trajectory, WellMode

from .engine import ConstraintConfig
from .models import (
    ConstraintKind,
    ConstraintKnowledge,
    ConstraintStatus,
    ConstraintViolation,
    TrajectoryConstraintReport,
)


class TrajectoryConstraintEngine:
    """Evaluate configured post-provider limits without duplicating schema validation."""

    def __init__(self, config: ConstraintConfig) -> None:
        self.config = config

    def evaluate(self, trajectory: Trajectory) -> TrajectoryConstraintReport:
        violations: list[ConstraintViolation] = []
        statuses: dict[str, ConstraintStatus] = {}
        monthly_liquid: dict[Any, float] = defaultdict(float)
        monthly_injection: dict[Any, float] = defaultdict(float)
        for point in trajectory.points:
            monthly_liquid[point.date] += float(point.monthly_liquid)
            monthly_injection[point.date] += float(point.monthly_injection)
            if point.mode is WellMode.PRODUCER and self.config.max_producer_liquid_rate is not None:
                statuses.setdefault("trajectory_producer_rate", ConstraintStatus.SATISFIED)
                if point.wlpr > self.config.max_producer_liquid_rate:
                    statuses["trajectory_producer_rate"] = ConstraintStatus.VIOLATED
                    violations.append(
                        self._rate_failure(
                            "trajectory_producer_rate",
                            point.well_id,
                            point.wlpr,
                            self.config.max_producer_liquid_rate,
                        )
                    )
            if point.mode is WellMode.INJECTOR and self.config.max_injection_rate is not None:
                statuses.setdefault("trajectory_injection_rate", ConstraintStatus.SATISFIED)
                if point.wwir > self.config.max_injection_rate:
                    statuses["trajectory_injection_rate"] = ConstraintStatus.VIOLATED
                    violations.append(
                        self._rate_failure(
                            "trajectory_injection_rate",
                            point.well_id,
                            point.wwir,
                            self.config.max_injection_rate,
                        )
                    )
            for name, value, lower, upper in (
                ("bhp_range", point.bhp, self.config.bhp_min, self.config.bhp_max),
                ("thp_range", point.thp, self.config.thp_min, self.config.thp_max),
            ):
                if lower is None and upper is None:
                    continue
                statuses.setdefault(name, ConstraintStatus.SATISFIED)
                out_of_range = (
                    lower is not None and point.mode is not WellMode.SHUT and value < lower
                ) or (upper is not None and value > upper)
                if out_of_range:
                    statuses[name] = ConstraintStatus.VIOLATED
                    violations.append(
                        ConstraintViolation(
                            name,
                            ConstraintKind.HARD_REJECT,
                            ConstraintStatus.VIOLATED,
                            "Trajectory pressure value is outside the configured range.",
                            point.well_id,
                            value,
                            upper if upper is not None and value > upper else lower,
                            knowledge=ConstraintKnowledge.KNOWN,
                        )
                    )
        for name, values, limit in (
            ("field_production_cap", monthly_liquid, self.config.field_production_cap),
            ("field_injection_cap", monthly_injection, self.config.field_injection_cap),
        ):
            if limit is None:
                statuses[name] = ConstraintStatus.NOT_APPLICABLE
                continue
            statuses[name] = ConstraintStatus.SATISFIED
            for observed in values.values():
                if observed > limit:
                    statuses[name] = ConstraintStatus.VIOLATED
                    violations.append(
                        ConstraintViolation(
                            name,
                            ConstraintKind.HARD_REJECT,
                            ConstraintStatus.VIOLATED,
                            "Trajectory monthly total exceeds the configured field cap.",
                            observed=observed,
                            limit=limit,
                            margin=limit - observed,
                            knowledge=ConstraintKnowledge.KNOWN,
                        )
                    )
        return TrajectoryConstraintReport(
            feasible=not any(item.kind is ConstraintKind.HARD_REJECT for item in violations),
            constraint_status=statuses,
            violations=tuple(violations),
        )

    @staticmethod
    def _rate_failure(name: str, well_id: str, observed: float, limit: float) -> ConstraintViolation:
        return ConstraintViolation(
            name,
            ConstraintKind.HARD_REJECT,
            ConstraintStatus.VIOLATED,
            "Predicted trajectory rate exceeds the configured limit.",
            well_id,
            observed,
            limit,
            limit - observed,
            ConstraintKnowledge.KNOWN,
        )
