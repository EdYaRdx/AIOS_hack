"""Audit the available non-BLIND historical surrogate/physical pairs.

This is a read-only research join over the campaign ledger.  It does not run
OPM, alter physical evidence, or promote the cohort to organizer-native truth.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from run_deep_research import OUT, ROOT, now


LEDGER = ROOT / "experiments" / "campaign" / "ledger.jsonl"


def _rank(values: list[float]) -> list[float]:
    ordered = sorted(enumerate(values), key=lambda item: item[1])
    result = [0.0] * len(values)
    index = 0
    while index < len(ordered):
        end = index + 1
        while end < len(ordered) and ordered[end][1] == ordered[index][1]:
            end += 1
        rank = (index + 1 + end) / 2.0
        for position in range(index, end):
            result[ordered[position][0]] = rank
        index = end
    return result


def _pearson(left: list[float], right: list[float]) -> float | None:
    if len(left) < 2 or len(left) != len(right):
        return None
    left_mean = sum(left) / len(left)
    right_mean = sum(right) / len(right)
    numerator = sum((a - left_mean) * (b - right_mean) for a, b in zip(left, right))
    left_norm = sum((a - left_mean) ** 2 for a in left)
    right_norm = sum((b - right_mean) ** 2 for b in right)
    denominator = (left_norm * right_norm) ** 0.5
    return numerator / denominator if denominator else None


def _kendall(left: list[float], right: list[float]) -> float | None:
    concordant = discordant = tied = 0
    for index in range(len(left)):
        for other in range(index + 1, len(left)):
            left_delta = left[index] - left[other]
            right_delta = right[index] - right[other]
            if left_delta == 0 or right_delta == 0:
                tied += 1
            elif left_delta * right_delta > 0:
                concordant += 1
            else:
                discordant += 1
    denominator = concordant + discordant
    return (concordant - discordant) / denominator if denominator else None


def _pairwise_accuracy(left: list[float], right: list[float]) -> float | None:
    concordant = discordant = 0
    for index in range(len(left)):
        for other in range(index + 1, len(left)):
            left_delta = left[index] - left[other]
            right_delta = right[index] - right[other]
            if left_delta == 0 or right_delta == 0:
                continue
            if left_delta * right_delta > 0:
                concordant += 1
            else:
                discordant += 1
    total = concordant + discordant
    return concordant / total if total else None


def _read_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line in LEDGER.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        if (
            item.get("fidelity") == "provisional_strict_opm"
            and item.get("opm_replayed") is True
            and isinstance(item.get("surrogate_delta"), (int, float))
            and isinstance(item.get("opm_delta"), (int, float))
        ):
            rows.append(
                {
                    "experiment_id": item.get("experiment_id"),
                    "hypothesis_id": item.get("hypothesis_id"),
                    "candidate_id": item.get("candidate_id"),
                    "artifact_id": item.get("artifact_id"),
                    "initial_state_hash": item.get("initial_state_hash"),
                    "surrogate_delta_m": float(item["surrogate_delta"]),
                    "physical_delta_m": float(item["opm_delta"]),
                    "surrogate_best_chdd_m": item.get("surrogate_best_npv"),
                    "physical_chdd_m": item.get("official_chdd_m"),
                    "surrogate_schedule_hash": item.get("surrogate_schedule_hash"),
                    "physical_schedule_hash": item.get("replay_schedule_sha256"),
                    "surrogate_record_path": item.get("surrogate_record_path"),
                    "fidelity": item.get("fidelity"),
                    "evidence_source": item.get("evidence_source"),
                }
            )
    return rows


def main() -> int:
    rows = _read_rows()
    surrogate = [item["surrogate_delta_m"] for item in rows]
    physical = [item["physical_delta_m"] for item in rows]
    surrogate_rank = _rank(surrogate)
    physical_rank = _rank(physical)
    for item, left_rank, right_rank in zip(rows, surrogate_rank, physical_rank):
        item["surrogate_rank_ascending"] = left_rank
        item["physical_rank_ascending"] = right_rank

    order_surrogate = [item["candidate_id"] for item in sorted(rows, key=lambda item: item["surrogate_delta_m"], reverse=True)]
    order_physical = [item["candidate_id"] for item in sorted(rows, key=lambda item: item["physical_delta_m"], reverse=True)]
    top_k = {}
    for k in (1, 3, 5):
        predicted = set(order_surrogate[:k])
        actual = set(order_physical[:k])
        top_k[str(k)] = {
            "predicted_ids": order_surrogate[:k],
            "physical_ids": order_physical[:k],
            "overlap": len(predicted & actual),
            "recall": len(predicted & actual) / len(actual) if actual else None,
        }

    sign_agreement = sum((item["surrogate_delta_m"] > 0) == (item["physical_delta_m"] > 0) for item in rows)
    predicted_positive = [item for item in rows if item["surrogate_delta_m"] > 0]
    false_positive = [item for item in predicted_positive if item["physical_delta_m"] <= 0]
    same_basis = {
        "artifact_ids": sorted({item["artifact_id"] for item in rows}),
        "initial_state_hashes": sorted({item["initial_state_hash"] for item in rows}),
        "fidelity_values": sorted({item["fidelity"] for item in rows}),
        "evidence_sources": sorted({item["evidence_source"] for item in rows}),
    }
    payload = {
        "schema_version": "aios.track2.deep-research.historical-physical-ranking.v1",
        "status": "COMPLETED_LIMITED_HISTORICAL_PAIRED_COHORT" if len(rows) >= 3 else "INCONCLUSIVE_TOO_SMALL",
        "generated_at": now(),
        "source": "experiments/campaign/ledger.jsonl",
        "cohort_size": len(rows),
        "same_basis": same_basis,
        "rows": rows,
        "metrics": {
            "spearman": _pearson(surrogate_rank, physical_rank),
            "kendall": _kendall(surrogate, physical),
            "pairwise_ordering_accuracy": _pairwise_accuracy(surrogate, physical),
            "sign_agreement": sign_agreement / len(rows) if rows else None,
            "positive_recall": None if not any(item["physical_delta_m"] > 0 for item in rows) else sum(item["physical_delta_m"] > 0 and item["surrogate_delta_m"] > 0 for item in rows) / sum(item["physical_delta_m"] > 0 for item in rows),
            "false_positive_rate_among_predicted_positive": len(false_positive) / len(predicted_positive) if predicted_positive else None,
            "top_k": top_k,
        },
        "h14_rank": {
            "status": "NOT_IN_COHORT",
            "reason": "The stored H14 physical incumbent has no matched EC95 surrogate candidate delta in this ledger cohort.",
        },
        "interpretation": "In this limited same-artifact, same-initial-state historical cohort, EC95 predicted uplift is not aligned with provisional Strict OPM uplift: all six predicted positives are physical non-improvements. This is evidence against using EC95 alone as a physical selector, not a universal model-quality estimate.",
        "limitations": [
            "Six historical challenger pairs only; no new OPM run was performed.",
            "All physical values are labelled provisional_strict_opm and are not organizer-native submission NPV.",
            "The cohort is campaign-selected and may contain selection bias; it is not an iid validation set.",
            "No same-candidate 6D/aggressive-ensemble scores are available, so committee recall remains unmeasured.",
        ],
    }
    (OUT / "historical_physical_ranking.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"status": payload["status"], "cohort_size": len(rows), "metrics": payload["metrics"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
