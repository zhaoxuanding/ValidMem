from __future__ import annotations

from collections.abc import Sequence
from typing import Any


def summarize(results: Sequence[dict[str, Any]]) -> dict[str, Any]:
    if not results:
        return {
            "queries": 0,
            "accuracy": 0.0,
            "stale_rate": 0.0,
        }

    correct = sum(1 for item in results if item["correct"])
    stale = sum(1 for item in results if item["stale"])
    summary = {
        "queries": len(results),
        "accuracy": correct / len(results),
        "stale_rate": stale / len(results),
    }
    for scope in sorted({item["scope"] for item in results}):
        scoped = [item for item in results if item["scope"] == scope]
        summary[f"{scope}_accuracy"] = _accuracy(scoped)
    summary["by_scenario"] = {
        scenario: {
            "queries": len(scoped),
            "accuracy": _accuracy(scoped),
            "stale_rate": _stale_rate(scoped),
        }
        for scenario, scoped in _group_by(results, "scenario").items()
    }
    # Evidence-level metrics (when retrieval data is available)
    if any("gold_evidence_ids" in item for item in results):
        summary["evidence"] = _evidence_summary(results)
    return summary


def _evidence_summary(results: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Compute evidence-level metrics: recall@k, precision@k, invalid rate."""
    recall_values: list[float] = []
    precision_values: list[float] = []
    invalid_recall: list[float] = []

    for item in results:
        gold_ids = set(item.get("gold_evidence_ids", []))
        retrieved_ids = item.get("retrieved_ids", [])
        invalid_ids = set(item.get("invalid_evidence_ids", []))

        if gold_ids:
            recall = len(set(retrieved_ids) & gold_ids) / len(gold_ids)
            recall_values.append(recall)
        if retrieved_ids:
            precision = len(set(retrieved_ids) & gold_ids) / len(retrieved_ids)
            precision_values.append(precision)
            if invalid_ids:
                invalid = len(set(retrieved_ids) & invalid_ids) / len(retrieved_ids)
                invalid_recall.append(invalid)

    return {
        "evidence_recall": _mean(recall_values),
        "evidence_precision": _mean(precision_values),
        "invalid_evidence_rate": _mean(invalid_recall),
        "queries_with_evidence": len(recall_values),
    }


def is_stale_prediction(predicted: str | None, expected: str | None, old_values: list[str]) -> bool:
    if predicted is None or predicted == expected:
        return False
    return predicted in old_values


def is_invalid_evidence(event_id: str, invalid_ids: set[str]) -> bool:
    """Check if a retrieved evidence ID corresponds to an invalid (revoked/superseded) fact."""
    return event_id in invalid_ids


def _accuracy(results: Sequence[dict[str, Any]]) -> float:
    return sum(1 for item in results if item["correct"]) / len(results)


def _stale_rate(results: Sequence[dict[str, Any]]) -> float:
    return sum(1 for item in results if item["stale"]) / len(results)


def _group_by(results: Sequence[dict[str, Any]], key: str) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for item in results:
        grouped.setdefault(str(item.get(key, "unknown")), []).append(item)
    return grouped
