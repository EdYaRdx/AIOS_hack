"""Prepare a reproducible, fail-closed OPM compatibility experiment.

The organizer's extracted Model Z case is immutable input. This tool copies
the complete case into a fresh run directory, removes only the audited
inactive PINCHREG block from the working grid copy, and replaces the empty
SUMMARY include with an observation-only well-summary overlay. It never
changes the organizer source tree and writes a manifest with source and
transformed hashes so that a simulator result can be audited later.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path


EXPECTED_SOURCE_HASHES = {
    "Model_Z.data": "550FC9B4C2103DE76A2F38A9658427EB08071AE777488971BC144C9B1FEADF00",
    "Model_Z_grid.inc": "9EB5FF418BAF863A54C65BE777C8218C86B36EC6C4E341269D0780230E015F46",
    "Model_Z_sch.inc": "1DEBE3FF66CE6EB95293F3C73605FBC77EEB0DFD3531C1888BF0E9C93AA20178",
    "Model_Z_summary.inc": "58917B8AF663E11F0894AEC87ADA823EFB2783B6C475D025C7D69D17E86F15CC",
}
EXPECTED_ARCHIVE_SHA256 = "4AF3B60F8C053B858D52882BC514F2CDF434573C3919574E532E620D06C45AAA"
EXPECTED_PINCHREG_LINES = (682052, 682056)
EXPECTED_WELL_COUNT = 103
SUMMARY_MNEMONICS = ("WLPT", "WLPR", "WOMT", "WOMR", "WWIR", "WWIT", "WBP9", "WBHP", "WEFF")
PROVISIONAL_OPM_SUMMARY_MNEMONICS = ("WLPT", "WLPR", "WOPR", "WOPT", "WWIR", "WWIT", "WBP9", "WBHP")
PROVISIONAL_OPM_COMPLETION_SUMMARY_MNEMONICS = (
    "WLPT",
    "WLPR",
    "WOPR",
    "WOPT",
    "COPR",
    "COPT",
    "WWIR",
    "WWIT",
    "WBP9",
    "WBHP",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def effective_include_paths(root: Path, entry: Path) -> list[Path]:
    include_pattern = re.compile(r"\bINCLUDE\b\s*['\"]([^'\"]+)['\"]\s*/", re.IGNORECASE)
    resolved: list[Path] = []
    visiting: set[Path] = set()
    root = root.resolve()

    def visit(path: Path) -> None:
        path = path.resolve()
        if path in visiting:
            raise RuntimeError(f"recursive INCLUDE detected: {path}")
        if not path.is_file() or (path != root and root not in path.parents):
            raise RuntimeError(f"INCLUDE escapes Model Z source root: {path}")
        if path in resolved:
            return
        visiting.add(path)
        resolved.append(path)
        for name in include_pattern.findall(read_text(path)):
            visit((path.parent / name).resolve())
        visiting.remove(path)

    visit(entry)
    return resolved


def non_comment_lines(text: str) -> list[tuple[int, str]]:
    return [(number, line) for number, line in enumerate(text.splitlines(), 1) if not line.lstrip().startswith("--")]


def find_pinchreg_block(text: str) -> tuple[int, int, str]:
    lines = text.splitlines(keepends=True)
    matches: list[tuple[int, int, str]] = []
    for index, line in enumerate(lines):
        if line.strip().upper() != "PINCHREG":
            continue
        if index + 4 >= len(lines):
            continue
        block = lines[index : index + 5]
        if (
            block[1].strip() == "-- thickness controlling_opt max.empty_gap calc.opt account.opt"
            and block[2].strip() == "2 /"
            and block[3].strip() == "2 /"
            and block[4].strip() == "/"
        ):
            matches.append((index + 1, index + 5, "".join(block)))
    if len(matches) != 1:
        raise RuntimeError(f"expected one audited PINCHREG block, found {len(matches)}")
    start, end, block = matches[0]
    if (start, end) != EXPECTED_PINCHREG_LINES:
        raise RuntimeError(f"PINCHREG moved: expected lines {EXPECTED_PINCHREG_LINES}, found {(start, end)}")
    return start, end, block


def parse_well_names(schedule_text: str) -> list[str]:
    lines = schedule_text.splitlines()
    starts = [index for index, line in enumerate(lines) if line.strip().upper() == "WELSPECS"]
    if len(starts) != 1:
        raise RuntimeError(f"expected one WELSPECS block, found {len(starts)}")
    wells: list[str] = []
    for line in lines[starts[0] + 1 :]:
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        if stripped == "/":
            break
        match = re.match(r"['\"]([^'\"]+)['\"]", stripped)
        if not match:
            raise RuntimeError(f"cannot parse WELSPECS well row: {line!r}")
        wells.append(match.group(1))
    if len(wells) != EXPECTED_WELL_COUNT or len(set(wells)) != len(wells):
        raise RuntimeError(f"expected {EXPECTED_WELL_COUNT} unique WELSPECS wells, found {len(wells)}")
    return wells


def replace_summary_include(data_text: str) -> str:
    pattern = re.compile(r"(INCLUDE\s*\r?\n\s*)['\"]Model_Z_summary\.inc['\"](\s*/)", re.IGNORECASE)
    transformed, count = pattern.subn(r"\1'Model_Z_summary_opm_overlay.inc'\2", data_text)
    if count != 1:
        raise RuntimeError(f"expected one SUMMARY include to replace, found {count}")
    return transformed


def make_summary_overlay(wells: list[str], mnemonics: tuple[str, ...] = SUMMARY_MNEMONICS) -> str:
    quoted_wells = " ".join(f"'{well}'" for well in wells)
    lines = [
        "-- AIOS OPM compatibility experiment: observation-only SUMMARY overlay.",
        "-- This requests raw well-level simulator quantities; it does not alter physics.",
        "-- Organizer mapping: THP is read from WBP9; WBHP remains BHP.",
        "",
    ]
    for mnemonic in mnemonics:
        lines.append(mnemonic)
        if mnemonic.startswith("C"):
            lines.extend(f" '{well}' /" for well in wells)
            lines.extend(("/", ""))
        else:
            lines.extend((f" {quoted_wells} /", ""))
    return "\n".join(lines)


def assert_source(root: Path, archive: Path) -> tuple[list[Path], list[str], int, int, str]:
    if not root.is_dir():
        raise FileNotFoundError(root)
    for name, expected in EXPECTED_SOURCE_HASHES.items():
        path = root / name
        actual = sha256(path)
        if actual != expected:
            raise RuntimeError(f"immutable source hash mismatch for {name}: {actual} != {expected}")
    if not archive.is_file():
        raise FileNotFoundError(archive)
    actual_archive = sha256(archive)
    if actual_archive != EXPECTED_ARCHIVE_SHA256:
        raise RuntimeError(f"immutable archive hash mismatch: {actual_archive} != {EXPECTED_ARCHIVE_SHA256}")

    effective = effective_include_paths(root, root / "Model_Z.data")
    effective_text = "\n".join(read_text(path) for path in effective)
    forbidden = [(number, line) for number, line in non_comment_lines(effective_text) if re.search(r"\b(?:PINCHNUM|FLUXNUM)\b", line, re.IGNORECASE)]
    if forbidden:
        raise RuntimeError(f"active PINCHNUM/FLUXNUM found in effective deck: {forbidden[:3]}")
    start, end, block = find_pinchreg_block(read_text(root / "Model_Z_grid.inc"))
    wells = parse_well_names(read_text(root / "Model_Z_sch.inc"))
    if "01 JAN 2007" not in read_text(root / "Model_Z_sch.inc").upper():
        raise RuntimeError("schedule does not contain the required 01 JAN 2007 boundary")
    return effective, wells, start, end, block


def prepare(source_root: Path, output_root: Path, *, surface: str = "exact") -> Path:
    source_root = source_root.resolve()
    archive = source_root.parent.parent / "archive" / "Model_Z_final_OPM.zip"
    effective, wells, pinch_start, pinch_end, original_pinch = assert_source(source_root, archive)
    if output_root.exists() and any(output_root.iterdir()):
        raise FileExistsError(f"refusing to overwrite non-empty output: {output_root}")
    output_root.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source_root, output_root, dirs_exist_ok=True)

    grid_path = output_root / "Model_Z_grid.inc"
    grid_text = read_text(grid_path)
    _, _, working_pinch = find_pinchreg_block(grid_text)
    newline = "\r\n" if "\r\n" in grid_text else "\n"
    original_lines = [line.rstrip("\r\n") for line in working_pinch.splitlines(keepends=True)]
    replacement = newline.join(
        (
            "-- AIOS OPM compatibility experiment: audited inactive PINCHREG removed from working copy.",
            "-- Original block was:",
            *[f"-- {line}" for line in original_lines],
        )
    ) + newline
    transformed_grid = grid_text.replace(working_pinch, replacement, 1)
    if re.search(r"^\s*PINCHREG\s*$", transformed_grid, re.IGNORECASE | re.MULTILINE):
        raise RuntimeError("PINCHREG transform left an active keyword in the working copy")
    grid_path.write_text(transformed_grid, encoding="utf-8", newline="")

    overlay_path = output_root / "Model_Z_summary_opm_overlay.inc"
    if surface == "exact":
        output_mnemonics = SUMMARY_MNEMONICS
    elif surface == "provisional_opm_volume":
        output_mnemonics = PROVISIONAL_OPM_SUMMARY_MNEMONICS
    elif surface == "provisional_opm_completion_volume":
        output_mnemonics = PROVISIONAL_OPM_COMPLETION_SUMMARY_MNEMONICS
    else:
        raise ValueError(f"unsupported summary surface: {surface}")
    overlay_path.write_text(make_summary_overlay(wells, output_mnemonics), encoding="utf-8", newline="\n")
    data_path = output_root / "Model_Z.data"
    data_text = read_text(data_path)
    data_path.write_text(replace_summary_include(data_text), encoding="utf-8", newline="")

    source_hashes = {name: sha256(source_root / name) for name in EXPECTED_SOURCE_HASHES}
    transformed_hashes = {name: sha256(output_root / name) for name in ("Model_Z.data", "Model_Z_grid.inc")}
    well_order_hash = hashlib.sha256("\n".join(wells).encode("utf-8")).hexdigest().upper()
    manifest = {
        "schema_version": "opm-compatibility-manifest-v1",
        "transform_id": "remove_audited_inactive_pinchreg_add_observation_summary_overlay",
        "output_surface": surface,
        "status": "prepared",
        "provenance": "opm_strict_candidate_not_verified_high_fidelity",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_root": str(source_root),
        "source_archive": str(archive),
        "source_archive_sha256": sha256(archive),
        "source_file_sha256": source_hashes,
        "effective_include_files": [str(path.relative_to(source_root)) for path in effective],
        "well_count": len(wells),
        "well_names": wells,
        "well_order_sha256": well_order_hash,
        "required_schedule_boundary": "01 JAN 2007",
        "pinchreg_source_line_range": [pinch_start, pinch_end],
        "pinchreg_source_sha256": hashlib.sha256(original_pinch.encode("utf-8")).hexdigest().upper(),
        "transformed_file_sha256": transformed_hashes,
        "summary_overlay": {
            "path": overlay_path.name,
            "sha256": sha256(overlay_path),
            "mnemonics": list(output_mnemonics),
            "thp_source_mnemonic": "WBP9",
            "bhp_source_mnemonic": "WBHP",
            "well_order_sha256": well_order_hash,
        },
        "notes": [
            "Original organizer files were hash-checked and left untouched.",
            "This is a strict-OPM compatibility candidate only; no HF authority is inferred.",
            "Low-strictness output and organizer global diff/shift output are excluded from labels.",
        ],
    }
    manifest_path = output_root / "opm_compatibility_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-root",
        type=Path,
        default=Path("romashka_misis_guap_udgu_izhgtu/external/organizer/model_z/original/extracted/Model_Z"),
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("romashka_misis_guap_udgu_izhgtu/outputs/runs/model_z_opm_strict_candidate_20260830_02"),
    )
    parser.add_argument(
        "--surface",
        choices=("exact", "provisional_opm_volume", "provisional_opm_completion_volume"),
        default="exact",
        help="SUMMARY output surface; completion_volume also requests COPR/COPT for mixed-PVT mass conversion",
    )
    args = parser.parse_args()
    manifest_path = prepare(args.source_root, args.output_root, surface=args.surface)
    print(manifest_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
