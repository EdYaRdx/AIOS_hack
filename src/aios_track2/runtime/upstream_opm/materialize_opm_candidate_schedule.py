"""Materialize one saved product candidate into an OPM management schedule."""

from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import shlex
from typing import Any


_DATE_LINE = re.compile(r"^(\d{1,2})\s+([A-Za-z]{3})\s+(\d{4})\s*/$")
_MONTHS = {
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
_RATE_INDEX = {"WCONPROD": 6, "WCONINJE": 4}
_STATUS_INDEX = {"WCONPROD": 1, "WCONINJE": 2}
_MODE_BLOCK = {"producer": "WCONPROD", "injector": "WCONINJE"}
_SHUT_MODE = "shut"
_NUMBER = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?$")


def _content(line: str) -> str:
    return line.split("--", 1)[0].strip()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def _render(tokens: list[str], indent: str) -> str:
    rendered: list[str] = []
    for index, token in enumerate(tokens):
        if index == 0 or (not _NUMBER.fullmatch(token) and "*" not in token):
            rendered.append(f"'{token}'")
        else:
            rendered.append(token)
    return f"{indent}{' '.join(rendered)} /"


def _parse_date(line: str) -> date | None:
    match = _DATE_LINE.fullmatch(_content(line))
    if match is None:
        return None
    return date(int(match.group(3)), _MONTHS[match.group(2).upper()], int(match.group(1)))


def _candidate_changes(report: Path, candidate_id: str) -> tuple[dict[tuple[date, str], dict[str, Any]], str]:
    payload = json.loads(report.read_text(encoding="utf-8"))
    candidates = list(payload.get("top_candidates", []))
    optimized = payload.get("optimized")
    if isinstance(optimized, dict):
        candidates.append(optimized)
    candidate = next((item for item in candidates if item.get("candidate_id") == candidate_id), None)
    if not isinstance(candidate, dict):
        raise ValueError(f"candidate {candidate_id!r} is not present in {report}")
    changes = candidate.get("schedule_changes")
    if not isinstance(changes, list) or not changes:
        raise ValueError(f"candidate {candidate_id!r} has no schedule_changes")
    result: dict[tuple[date, str], dict[str, Any]] = {}
    for change in changes:
        if not isinstance(change, dict):
            raise ValueError("candidate schedule_changes must contain objects")
        change_date = date.fromisoformat(str(change["date"]))
        well_id = str(change["well_id"])
        key = (change_date, well_id)
        if key in result:
            raise ValueError(f"candidate contains duplicate change {change_date.isoformat()} / {well_id}")
        after = change.get("after")
        before = change.get("before")
        if not isinstance(after, list) or len(after) < 2 or not isinstance(before, list) or len(before) < 2:
            raise ValueError(f"candidate change has invalid before/after values: {change!r}")
        before_mode = str(before[0])
        after_mode = str(after[0])
        if before_mode not in _MODE_BLOCK or (
            after_mode not in _MODE_BLOCK
            and after_mode != _SHUT_MODE
        ) or (
            after_mode != before_mode
            and after_mode != _SHUT_MODE
        ):
            raise ValueError(
                f"candidate change is not a supported active-mode or active-to-shut change "
                f"for {change_date.isoformat()} / {well_id}"
            )
        after_rate = float(after[1])
        if after_mode == _SHUT_MODE and after_rate != 0.0:
            raise ValueError(
                f"shut candidate change must have after rate 0 for {change_date.isoformat()} / {well_id}"
            )
        result[key] = {
            "before_mode": before_mode,
            "after_mode": after_mode,
            "before_rate": float(before[1]),
            "after_rate": after_rate,
        }
    return result, str(candidate["candidate_id"])


def materialize(base_schedule: Path, report: Path, candidate_id: str, output: Path) -> dict[str, Any]:
    changes, resolved_id = _candidate_changes(report, candidate_id)
    current_date: date | None = None
    block: str | None = None
    applied: set[tuple[date, str]] = set()
    rewritten: list[str] = []
    for raw_line in base_schedule.read_text(encoding="utf-8").splitlines():
        content = _content(raw_line)
        upper = content.upper()
        if upper == "DATES":
            block = upper
            rewritten.append(raw_line)
            continue
        parsed_date = _parse_date(raw_line)
        if block == "DATES" and parsed_date is not None:
            current_date = parsed_date
            rewritten.append(raw_line)
            continue
        if upper in (*_RATE_INDEX, "DATES", "COMPDAT", "WELOPEN", "WPIMULT"):
            block = upper
            rewritten.append(raw_line)
            continue
        if content == "/":
            block = None
            rewritten.append(raw_line)
            continue
        if current_date is None or block not in _RATE_INDEX or not content:
            rewritten.append(raw_line)
            continue
        tokens = shlex.split(content.rstrip("/"))
        if not tokens:
            rewritten.append(raw_line)
            continue
        key = (current_date, tokens[0])
        change = changes.get(key)
        if change is None:
            rewritten.append(raw_line)
            continue
        expected_block = _MODE_BLOCK[change["before_mode"]]
        if block != expected_block:
            rewritten.append(raw_line)
            continue
        index = _RATE_INDEX[block]
        if len(tokens) <= index or not _NUMBER.fullmatch(tokens[index]):
            raise ValueError(f"candidate target rate is not a literal number: {raw_line!r}")
        actual_before = float(tokens[index])
        if abs(actual_before - change["before_rate"]) > 1e-8:
            raise ValueError(
                f"base schedule rate mismatch for {current_date.isoformat()} / {tokens[0]}: "
                f"expected {change['before_rate']}, got {actual_before}"
            )
        if change["after_mode"] == _SHUT_MODE:
            status_index = _STATUS_INDEX[block]
            if len(tokens) <= status_index or tokens[status_index].upper() != "OPEN":
                raise ValueError(
                    f"base schedule active status mismatch for {current_date.isoformat()} / {tokens[0]}: "
                    f"expected OPEN, got {tokens[status_index] if len(tokens) > status_index else '<missing>'}"
                )
            tokens[status_index] = "SHUT"
            tokens[index] = "0"
        else:
            tokens[index] = f"{change['after_rate']:.12g}"
        indent = raw_line[: len(raw_line) - len(raw_line.lstrip())]
        rewritten.append(_render(tokens, indent))
        applied.add(key)

    missing = sorted(set(changes) - applied)
    if missing:
        rendered = ", ".join(f"{item[0].isoformat()} / {item[1]}" for item in missing)
        raise ValueError(f"candidate changes were not found in the base schedule: {rendered}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(rewritten) + "\n", encoding="utf-8", newline="\n")
    manifest = {
        "schema_version": "aios.track2.opm-candidate-materialization.v1",
        "base_schedule_sha256": _sha256(base_schedule),
        "product_report_sha256": _sha256(report),
        "candidate_id": resolved_id,
        "materialized_schedule_sha256": _sha256(output),
        "changed_control_count": len(applied),
        "changed_modes": sorted({change["after_mode"] for change in changes.values()}),
        "same_mode_only": all(change["before_mode"] == change["after_mode"] for change in changes.values()),
    }
    output.with_name("candidate_materialization.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-schedule", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--candidate-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(materialize(**vars(args)), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
