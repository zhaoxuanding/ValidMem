from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from agentic_memory.memory_system import AgenticMemorySystem

from evoforget.io import load_cases, parse_events, parse_queries, write_json
from evoforget.metrics import is_stale_prediction, summarize
from evoforget.schema import Event, Query
from evoforget.stores import VersionedMemory


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()

    os.environ.setdefault("CHROMA_TELEMETRY", "False")
    os.environ.setdefault("HF_HOME", r"D:\amem_official\hf-cache")
    os.environ.setdefault(
        "SENTENCE_TRANSFORMERS_HOME",
        r"D:\amem_official\hf-cache\sentence-transformers",
    )
    logging.getLogger("agentic_memory").setLevel(logging.CRITICAL)
    logging.getLogger("litellm").setLevel(logging.CRITICAL)

    cases = load_cases(args.data)
    report = {
        "dataset": str(args.data),
        "k": args.k,
        "methods": [
            _run_method("official_amem_raw", cases, args.k),
            _run_method("official_amem_vvm_filter", cases, args.k),
        ],
    }
    write_json(args.out, report)


def _run_method(method: str, cases: list[dict[str, Any]], k: int) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    final_stats: list[dict[str, int]] = []

    for case in cases:
        official_memory = _new_official_memory()
        versioned_memory = VersionedMemory()
        id_to_event: dict[str, Event] = {}

        events = parse_events(case["events"])
        for event in events:
            versioned_memory.ingest(event)
            memory_id = official_memory.add_note(
                event.text,
                tags=[event.entity, event.attribute, event.operation],
                category=case.get("scenario", "synthetic"),
                timestamp=_timestamp(event.timestamp),
            )
            id_to_event[memory_id] = event

        for query in parse_queries(case["queries"]):
            candidates = official_memory.search_agentic(query.text, k=k)
            predicted = _predict(method, query, candidates, id_to_event, versioned_memory)
            rows.append(
                {
                    "case_id": case["case_id"],
                    "scenario": case.get("scenario", "unknown"),
                    "query_id": query.query_id,
                    "scope": query.scope,
                    "predicted": predicted,
                    "expected": query.answer,
                    "correct": predicted == query.answer,
                    "stale": is_stale_prediction(
                        predicted,
                        query.answer,
                        case.get("old_values", []),
                    ),
                    "retrieved": [item.get("content") for item in candidates],
                }
            )

        official_count = len(id_to_event)
        versioned_stats = versioned_memory.stats()
        final_stats.append(
            {
                "official_memories": official_count,
                "active_memories": versioned_stats["active_memories"],
                "total_memories": versioned_stats["total_memories"],
            }
        )

    summary = summarize(rows)
    summary.update(
        {
            "official_memories": sum(item["official_memories"] for item in final_stats),
            "active_memories": sum(item["active_memories"] for item in final_stats),
            "total_memories": sum(item["total_memories"] for item in final_stats),
        }
    )
    return {
        "method": method,
        "summary": summary,
        "queries": rows,
    }


def _new_official_memory() -> AgenticMemorySystem:
    return AgenticMemorySystem(
        model_name="all-MiniLM-L6-v2",
        llm_backend="ollama",
        llm_model="llama3",
        evo_threshold=999999,
    )


def _predict(
    method: str,
    query: Query,
    candidates: list[dict[str, Any]],
    id_to_event: dict[str, Event],
    versioned_memory: VersionedMemory,
) -> str | None:
    if method == "official_amem_raw":
        for candidate in candidates:
            event = id_to_event.get(candidate.get("id"))
            if event is not None:
                return event.value if event.operation == "upsert" else None
        return None

    if method == "official_amem_vvm_filter":
        if query.scope == "current":
            active_answer = versioned_memory.answer(query)
            if active_answer is None:
                return None
            for candidate in candidates:
                event = id_to_event.get(candidate.get("id"))
                if event and event.operation == "upsert" and event.value == active_answer:
                    return event.value
            return None

        valid_events = [
            event
            for candidate in candidates
            if (event := id_to_event.get(candidate.get("id"))) is not None
            and event.timestamp <= (query.as_of or -1)
        ]
        if not valid_events:
            return None
        latest = max(valid_events, key=lambda event: event.timestamp)
        return latest.value if latest.operation == "upsert" else None

    raise ValueError(f"unknown method: {method}")


def _timestamp(value: int) -> str:
    return f"20250101{value:02d}00"


if __name__ == "__main__":
    main()
