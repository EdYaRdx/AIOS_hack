"""Evaluate bounded multi-surrogate selection policies from frozen evidence."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
WIDE_REPORT = REPO_ROOT / "outputs" / "phase12" / "research" / "same_schedule_wide16.json"
HISTORICAL_REPORT = REPO_ROOT / "outputs" / "phase12" / "research" / "same_schedule_historical.json"
OUTPUT = REPO_ROOT / "experiments" / "phase12" / "committee_policies.json"


def _best(rows: list[dict[str, Any]]) -> str | None:
    if not rows:
        return None
    return sorted(rows, key=lambda row: (-(row.get("predicted_delta_m") or float("-inf")), row["candidate_id"]))[0]["candidate_id"]


def _frozen_policies(payload: dict[str, Any]) -> dict[str, Any]:
    ec95 = payload["ec95"]["candidates"]
    conservative = payload["6d232"]["candidates"]
    aggressive = payload["aggressive_vnext_ensemble"]["candidates"]
    conservative_by_id = {row["candidate_id"]: row for row in conservative}
    aggressive_by_id = {row["candidate_id"]: row for row in aggressive}
    common = [
        (row, conservative_by_id[row["candidate_id"]])
        for row in aggressive
        if row["candidate_id"] in conservative_by_id
    ]
    consensus = [row for row, checker in common if (row.get("predicted_delta_m") or 0.0) > 0 and (checker.get("predicted_delta_m") or 0.0) > 0]
    aggressive_only = [row for row, checker in common if (row.get("predicted_delta_m") or 0.0) > 0 and (checker.get("predicted_delta_m") or 0.0) <= 0]
    conservative_only = [checker for row, checker in common if (row.get("predicted_delta_m") or 0.0) <= 0 and (checker.get("predicted_delta_m") or 0.0) > 0]
    high_disagreement = sorted(aggressive, key=lambda row: (-(row.get("disagreement") or 0.0), row["candidate_id"]))
    policies = {
        "EC95_ONLY": [_best(ec95)],
        "CONSERVATIVE_ONLY": [_best(conservative)],
        "AGGRESSIVE_ONLY": [_best(aggressive)],
        "CONSENSUS_POLICY": [_best(consensus)],
        "DIVERSIFIED_COMMITTEE": [],
    }
    selected: list[str] = []
    for rows in (consensus, aggressive_only, high_disagreement, conservative_only):
        candidate_id = _best(rows)
        if candidate_id and candidate_id not in selected:
            selected.append(candidate_id)
    policies["DIVERSIFIED_COMMITTEE"] = selected[:5]
    return {
        "policies": policies,
        "candidate_classes": {
            "CONSENSUS_POSITIVE": [row["candidate_id"] for row in consensus],
            "AGGRESSIVE_ONLY": [row["candidate_id"] for row in aggressive_only],
            "CONSERVATIVE_ONLY": [row["candidate_id"] for row in conservative_only],
            "CONSENSUS_NEGATIVE": [
                row["candidate_id"]
                for row, checker in common
                if (row.get("predicted_delta_m") or 0.0) <= 0 and (checker.get("predicted_delta_m") or 0.0) <= 0
            ],
        },
        "interpretation": "Disagreement is a diagnostic acquisition signal, not calibrated uncertainty; policies are screening policies.",
    }


def _historical_policies(payload: dict[str, Any]) -> dict[str, Any]:
    models = payload["models"]
    rows_by_model = {model: {row["candidate_id"]: row for row in data["rows"]} for model, data in models.items()}
    ids = sorted(set.intersection(*(set(rows) for rows in rows_by_model.values())))
    truth = {
        row["candidate_id"]: row["strict_opm_delta_m"]
        for row in models["ec95"]["rows"]
    }
    conservative_positive = [
        candidate_id
        for candidate_id in ids
        if (rows_by_model["6d232"][candidate_id].get("predicted_delta_m") or 0.0) > 0
    ]
    aggressive_positive = [
        candidate_id
        for candidate_id in ids
        if (rows_by_model["aggressive_vnext_ensemble"][candidate_id].get("predicted_delta_m") or 0.0) > 0
    ]
    consensus = sorted(set(conservative_positive) & set(aggressive_positive))
    choices = {
        "EC95_ONLY": _best([rows_by_model["ec95"][candidate_id] for candidate_id in ids]),
        "CONSERVATIVE_ONLY": _best([rows_by_model["6d232"][candidate_id] for candidate_id in ids]),
        "AGGRESSIVE_ONLY": _best([rows_by_model["aggressive_vnext_ensemble"][candidate_id] for candidate_id in ids]),
        "CONSENSUS_POLICY": consensus[0] if consensus else None,
        "DIVERSIFIED_COMMITTEE": consensus[:5],
    }
    return {
        "sample_count": len(ids),
        "selected_candidate_truth": {
            policy: {"candidate_id": candidate_id, "strict_opm_delta_m": truth.get(candidate_id)}
            if candidate_id
            else {"candidate_id": None, "strict_opm_delta_m": None}
            for policy, candidate_id in choices.items()
        },
        "interpretation": "The compatible physical sample contains no positive strict-OPM delta; consensus therefore abstains rather than manufacturing a winner.",
    }


def main() -> int:
    wide = json.loads(WIDE_REPORT.read_text(encoding="utf-8"))
    historical = json.loads(HISTORICAL_REPORT.read_text(encoding="utf-8"))
    payload = {
        "schema_version": "aios.track2.phase12.committee-policy.v1",
        "candidate_set_id": wide["candidate_set_id"],
        "frozen_wide16": _frozen_policies(wide),
        "historical_strict_opm": _historical_policies(historical),
        "recommended_policy": "CONSENSUS_POLICY/HOLD",
        "explorer_policy": "AGGRESSIVE_ONLY/HOLD",
        "rollback_policy": "EC95_ONLY",
        "physical_schedule_incumbent": "baseline; no positive strict-OPM uplift confirmed",
        "economic_authority": "OfficialChddAdapter/Official CHDD",
    }
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(OUTPUT), "recommended_policy": payload["recommended_policy"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
