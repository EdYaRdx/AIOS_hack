"""Inject a product-generated management schedule into the strict OPM deck."""

from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re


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
_REPLAY_BLOCKS = ("WCONPROD", "WCONINJE", "WELOPEN")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def _content(line: str) -> str:
    return line.split("--", 1)[0].strip()


def _parse_date(segment: list[str]) -> date:
    for line in segment:
        match = _DATE_LINE.fullmatch(_content(line))
        if match:
            return date(int(match.group(3)), _MONTHS[match.group(2).upper()], int(match.group(1)))
    raise ValueError("schedule segment has no DATES value")


def _split_segments(lines: list[str]) -> tuple[list[str], list[list[str]]]:
    starts = [index for index, line in enumerate(lines) if _content(line).upper() == "DATES"]
    if not starts:
        raise ValueError("schedule has no DATES blocks")
    prefix = lines[: starts[0]]
    segments = [lines[start:end] for start, end in zip(starts, starts[1:] + [len(lines)], strict=True)]
    return prefix, segments


def _block_end(segment: list[str], start: int) -> int:
    for index in range(start + 1, len(segment)):
        if _content(segment[index]) == "/":
            return index + 1
    raise ValueError(f"unterminated schedule block {segment[start].strip()!r}")


def _blocks(segment: list[str]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    index = 0
    while index < len(segment):
        header = _content(segment[index]).upper()
        if header in _REPLAY_BLOCKS:
            if header in result:
                raise ValueError(f"duplicate {header} block in one date segment")
            end = _block_end(segment, index)
            result[header] = segment[index:end]
            index = end
        else:
            index += 1
    return result


def _replace_blocks(segment: list[str], replacements: dict[str, list[str]]) -> list[str]:
    output: list[str] = []
    present: set[str] = set()
    index = 0
    while index < len(segment):
        header = _content(segment[index]).upper()
        if header in _REPLAY_BLOCKS:
            end = _block_end(segment, index)
            output.extend(replacements.get(header, segment[index:end]))
            present.add(header)
            index = end
        else:
            output.append(segment[index])
            index += 1
    # A product schedule can introduce a management block that was not
    # present in the original date section (notably WELOPEN for a mode
    # transition).  Append such blocks instead of silently dropping them.
    for header in _REPLAY_BLOCKS:
        if header in replacements and header not in present:
            output.extend(replacements[header])
    return output


def prepare_replay(base_schedule: Path, product_schedule: Path, output: Path) -> dict[str, object]:
    base_schedule = base_schedule.resolve()
    product_schedule = product_schedule.resolve()
    output = output.resolve()
    if base_schedule == output:
        raise ValueError("base_schedule and output must be different paths")

    # Hash the immutable inputs before creating the derived replay.  Besides
    # making provenance explicit, this prevents an in-place invocation from
    # silently recording the rewritten schedule as its own base.
    base_schedule_sha256 = _sha256(base_schedule)
    product_schedule_sha256 = _sha256(product_schedule)
    base_prefix, base_segments = _split_segments(base_schedule.read_text(encoding="utf-8").splitlines(keepends=True))
    _, product_segments = _split_segments(product_schedule.read_text(encoding="utf-8").splitlines(keepends=True))
    product_by_date: dict[date, dict[str, list[str]]] = {}
    product_date_segments: dict[date, int] = {}
    for segment in product_segments:
        current_date = _parse_date(segment)
        product_date_segments[current_date] = product_date_segments.get(current_date, 0) + 1
        if product_date_segments[current_date] > 1:
            raise ValueError(
                "ambiguous same-date product schedule segments: "
                f"{current_date.isoformat()} appears more than once"
            )
        blocks = _blocks(segment)
        missing = [name for name in _REPLAY_BLOCKS if name not in blocks]
        if missing:
            raise ValueError(f"product schedule {current_date.isoformat()} is missing blocks: {missing}")
        product_by_date[current_date] = blocks
    if not product_by_date:
        raise ValueError("product schedule has no replay dates")

    base_dates: dict[date, list[str]] = {}
    for segment in base_segments:
        current_date = _parse_date(segment)
        if current_date in base_dates:
            raise ValueError(
                "ambiguous same-date base schedule segments: "
                f"{current_date.isoformat()} appears more than once"
            )
        base_dates[current_date] = segment
    missing_dates = sorted(set(product_by_date) - set(base_dates))
    if missing_dates:
        raise ValueError(
            "base OPM schedule has no matching product date(s): "
            + ", ".join(value.isoformat() for value in missing_dates)
        )

    rewritten: list[str] = list(base_prefix)
    replaced_dates: list[str] = []
    for segment in base_segments:
        current_date = _parse_date(segment)
        if current_date in product_by_date:
            rewritten.extend(_replace_blocks(segment, product_by_date[current_date]))
            replaced_dates.append(current_date.isoformat())
        else:
            rewritten.extend(segment)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(rewritten), encoding="utf-8", newline="\n")
    manifest = {
        "schema_version": "aios.track2.opm-product-replay.v1",
        "base_schedule_sha256": base_schedule_sha256,
        "product_schedule_sha256": product_schedule_sha256,
        "replay_schedule_sha256": _sha256(output),
        "replaced_dates": replaced_dates,
        "replaced_block_names": list(_REPLAY_BLOCKS),
        "physics_preserved": ["COMPDAT", "GRID", "EDIT", "PROPS", "SOLUTION", "WELOPEN outside product dates"],
        "semantic_status": "validated_unique_date_segments",
        "ambiguous_same_date_commands": False,
        "product_date_segment_count": len(product_segments),
        "base_date_segment_count": len(base_segments),
    }
    output.with_name("replay_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-schedule", type=Path, required=True)
    parser.add_argument("--product-schedule", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare_replay(args.base_schedule, args.product_schedule, args.output), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
