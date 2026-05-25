from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from evoforget.io import load_cases, parse_events, parse_queries, write_json
from evoforget.metrics import is_stale_prediction, summarize
from evoforget.stores import AppendOnlyMemory, LatestOnlyMemory, VersionedMemory


STORE_TYPES = [AppendOnlyMemory, LatestOnlyMemory, VersionedMemory]


def run_store(store_type: type, cases: list[dict]) -> dict:
    query_results = []
    final_stats = []

    for case in cases:
        store = store_type()
        for event in parse_events(case["events"]):
            store.ingest(event)
        for query in parse_queries(case["queries"]):
            predicted = store.answer(query)
            query_results.append(
                {
                    "case_id": case["case_id"],
                    "scenario": case.get("scenario", "unknown"),
                    "query_id": query.query_id,
                    "predicted": predicted,
                    "expected": query.answer,
                    "scope": query.scope,
                    "correct": predicted == query.answer,
                    "stale": is_stale_prediction(
                        predicted,
                        query.answer,
                        case.get("old_values", []),
                    ),
                }
            )
        final_stats.append(store.stats())

    summary = summarize(query_results)
    summary.update(
        {
            "active_memories": sum(item["active_memories"] for item in final_stats),
            "total_memories": sum(item["total_memories"] for item in final_stats),
        }
    )
    return {
        "method": store_type.name,
        "summary": summary,
        "queries": query_results,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    cases = load_cases(args.data)
    report = {
        "dataset": str(args.data),
        "methods": [run_store(store_type, cases) for store_type in STORE_TYPES],
    }
    write_json(args.out, report)


if __name__ == "__main__":
    main()
