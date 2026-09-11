from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
import shlex

from aios_track2.domain import ControlSchedule, Provenance, ScheduleStep, WellControl, WellMode


@dataclass(frozen=True, slots=True)
class WellLocation:
    well_id: str
    group: str
    i: int
    j: int


@dataclass(frozen=True, slots=True)
class SupportedScheduleCommand:
    sequence_index: int
    date: date
    keyword: str
    control: WellControl
    overwritten_by_later_same_date_command: bool = False


@dataclass(frozen=True, slots=True)
class ParsedModelZSchedule:
    schedule: ControlSchedule
    locations: tuple[WellLocation, ...]
    command_events: tuple[SupportedScheduleCommand, ...] = ()


def _tokens(line: str) -> list[str]:
    content = line.split("--", 1)[0].strip()
    if content.endswith("/"):
        content = content[:-1].strip()
    return shlex.split(content, posix=True)


class ModelZScheduleParser:
    """Parse the supported WELSPECS/DATES/WCON subset without altering the deck."""

    _keywords = {"WELSPECS", "DATES", "WCONPROD", "WCONINJE", "WELOPEN", "COMPDAT", "WPIMULT"}
    _months = {
        "JAN": 1,
        "FEB": 2,
        "MAR": 3,
        "APR": 4,
        "MAY": 5,
        "JUN": 6,
        "JUL": 7,
        "AUG": 8,
        "SEP": 9,
        "OCT": 10,
        "NOV": 11,
        "DEC": 12,
    }

    def parse(self, path: str | Path) -> ParsedModelZSchedule:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
        return self.parse_text(text, name=Path(path).stem)

    def parse_text(self, text: str, *, name: str = "model_z") -> ParsedModelZSchedule:
        block: str | None = None
        current_date = None
        locations: dict[str, WellLocation] = {}
        controls_by_date: dict[object, dict[str, WellControl]] = {}
        command_events: list[SupportedScheduleCommand] = []
        active_command_index: dict[tuple[date, str], int] = {}

        for raw_line in text.splitlines():
            line = raw_line.split("--", 1)[0].strip()
            if not line:
                continue
            upper = line.upper()
            if upper in self._keywords:
                block = upper
                continue
            if line == "/":
                block = None
                continue
            values = _tokens(line)
            if not values:
                continue

            if block == "WELSPECS" and len(values) >= 4:
                well_id, group = values[0], values[1]
                try:
                    locations[well_id] = WellLocation(well_id, group, int(values[2]), int(values[3]))
                except ValueError:
                    continue
            elif block == "DATES" and len(values) >= 3:
                current_date = date(int(values[2]), self._months[values[1].upper()], int(values[0]))
                controls_by_date.setdefault(current_date, {})
            elif block == "WCONPROD" and current_date is not None and len(values) >= 3:
                well_id, status = values[0], values[1].upper()
                if status == "SHUT":
                    control = WellControl(well_id, WellMode.SHUT)
                else:
                    rate = self._first_number(values[6:7] or values[3:])
                    control = WellControl(well_id, WellMode.PRODUCER, rate, values[2].upper())
                self._record_command(
                    command_events, active_command_index, controls_by_date, current_date, "WCONPROD", control
                )
            elif block == "WELOPEN" and current_date is not None and len(values) >= 2:
                if values[1].upper() == "SHUT":
                    self._record_command(
                        command_events,
                        active_command_index,
                        controls_by_date,
                        current_date,
                        "WELOPEN",
                        WellControl(values[0], WellMode.SHUT),
                    )
            elif block == "WCONINJE" and current_date is not None and len(values) >= 4:
                well_id, status = values[0], values[2].upper()
                if status == "SHUT":
                    control = WellControl(well_id, WellMode.SHUT)
                else:
                    rate = self._first_number(values[4:5])
                    control = WellControl(well_id, WellMode.INJECTOR, rate, values[3].upper())
                self._record_command(
                    command_events, active_command_index, controls_by_date, current_date, "WCONINJE", control
                )

        steps = tuple(
            ScheduleStep(step_date, tuple(sorted(controls.values(), key=lambda item: item.well_id)))
            for step_date, controls in sorted(controls_by_date.items())
            if controls
        )
        return ParsedModelZSchedule(
            schedule=ControlSchedule(steps, name=name, provenance=Provenance.ORGANIZER),
            locations=tuple(sorted(locations.values(), key=lambda item: item.well_id)),
            command_events=tuple(command_events),
        )

    @staticmethod
    def _first_number(values: list[str]) -> float:
        for value in values:
            if value.endswith("*"):
                continue
            try:
                return float(value)
            except ValueError:
                continue
        return 0.0

    @staticmethod
    def _record_command(
        command_events: list[SupportedScheduleCommand],
        active_command_index: dict[tuple[date, str], int],
        controls_by_date: dict[object, dict[str, WellControl]],
        command_date: date,
        keyword: str,
        control: WellControl,
    ) -> None:
        key = (command_date, control.well_id)
        previous_index = active_command_index.get(key)
        if previous_index is not None:
            previous = command_events[previous_index]
            command_events[previous_index] = SupportedScheduleCommand(
                previous.sequence_index,
                previous.date,
                previous.keyword,
                previous.control,
                overwritten_by_later_same_date_command=True,
            )
        active_command_index[key] = len(command_events)
        command_events.append(
            SupportedScheduleCommand(len(command_events), command_date, keyword, control)
        )
        controls_by_date.setdefault(command_date, {})[control.well_id] = control


class ModelZScheduleWriter:
    """Write a conservative Eclipse/OPM schedule include from typed controls."""

    def render(self, schedule: ControlSchedule) -> str:
        lines = [
            "-- AIOS Track 2 generated schedule",
            f"-- provenance: {schedule.provenance.value}",
            f"-- name: {schedule.name}",
            "",
        ]
        for step in schedule.steps:
            lines.extend(("DATES", f" {step.date.strftime('%d %b %Y').upper()} /", "/", ""))
            producers = [control for control in step.controls if control.mode is WellMode.PRODUCER]
            injectors = [control for control in step.controls if control.mode is WellMode.INJECTOR]
            shut = [control for control in step.controls if control.mode is WellMode.SHUT]
            if producers:
                lines.append("WCONPROD")
                for control in producers:
                    lines.append(
                        f" '{control.well_id}' 'OPEN' 'LRAT' 1* 1* 1* {control.target_rate:.17g} 1* 50 1* 1* /"
                    )
                lines.extend(("/", ""))
            if injectors:
                lines.append("WCONINJE")
                for control in injectors:
                    lines.append(
                        f" '{control.well_id}' 'WATER' 'OPEN' 'RATE' {control.target_rate:.17g} 1* 300 1* 1* /"
                    )
                lines.extend(("/", ""))
            if shut:
                lines.append("WELOPEN")
                for control in shut:
                    lines.append(f" '{control.well_id}' 'SHUT' /" )
                lines.extend(("/", ""))
        return "\n".join(lines).rstrip() + "\n"

    def write(self, schedule: ControlSchedule, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.render(schedule), encoding="utf-8", newline="\n")
        return target
