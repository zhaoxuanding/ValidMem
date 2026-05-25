from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from agentic_memory.memory_system import AgenticMemorySystem

from evoforget.extractors import MemoryExtractor, build_extractor
from evoforget.io import load_cases, parse_events, parse_queries, write_json
from evoforget.metrics import is_stale_prediction, summarize
from evoforget.schema import Event, Query
from evoforget.stores import VersionedMemory


MODES = ["basic", "noop", "scoped_basic", "scoped"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache", type=Path, default=Path("results/state_adjudication_cache.json"))
    parser.add_argument("--extractor", choices=["rule", "gold", "qwen"], default="rule")
    parser.add_argument("--model", default="qwen-plus")
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--limit-cases", type=int, default=0)
    parser.add_argument(
        "--offline-gold-adapter",
        action="store_true",
        help="Compatibility alias for --extractor gold.",
    )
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
    if args.limit_cases:
        cases = cases[: args.limit_cases]
    if args.offline_gold_adapter:
        args.extractor = "gold"
    extractor = build_extractor(args.extractor, model=args.model, cache_path=args.cache)
    extracted_by_mode = {
        mode: [_extract_case(case, extractor, mode) for case in cases]
        for mode in MODES
    }
    extractor.save()

    report = {
        "dataset": str(args.data),
        "extractor": args.extractor,
        "model": args.model,
        "offline_gold_adapter": args.extractor == "gold",
        "k": args.k,
        "cases": len(cases),
        "extraction_quality": {
            mode: _extraction_quality(extracted_cases)
            for mode, extracted_cases in extracted_by_mode.items()
        },
        "methods": [
            _run_method("official_amem_raw_basic", extracted_by_mode["basic"], args.k),
            _run_method("amem_vvm_basic", extracted_by_mode["basic"], args.k),
            _run_method("amem_vvm_noop", extracted_by_mode["noop"], args.k),
            _run_method("amem_vvm_scoped", extracted_by_mode["scoped_basic"], args.k),
            _run_method("amem_vvm_scoped_noop", extracted_by_mode["scoped"], args.k),
        ],
    }
    write_json(args.out, report)


def _extract_case(case: dict[str, Any], extractor: MemoryExtractor, mode: str) -> dict[str, Any]:
    gold_events = parse_events(case["events"])
    gold_queries = parse_queries(case["queries"])
    return {
        **case,
        "gold_events": [event.__dict__ for event in gold_events],
        "gold_queries": [query.__dict__ for query in gold_queries],
        "extracted_events": [extractor.event(event, mode).__dict__ for event in gold_events],
        "extracted_queries": [extractor.query(query, mode).__dict__ for query in gold_queries],
    }


def _run_method(method: str, cases: list[dict[str, Any]], k: int) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    final_stats: list[dict[str, int]] = []

    for case in cases:
        official_memory = _new_official_memory()
        versioned_memory = VersionedMemory()
        id_to_event: dict[str, Event] = {}
        extracted_events = [Event(**item) for item in case["extracted_events"]]
        extracted_queries = [Query(**item) for item in case["extracted_queries"]]

        for event in extracted_events:
            if event.operation != "noop":
                versioned_memory.ingest(event)
            memory_id = official_memory.add_note(
                event.text,
                tags=[event.entity, event.attribute, str(event.operation)],
                category=case.get("scenario", "hard_state"),
                timestamp=_timestamp(event.timestamp),
            )
            id_to_event[memory_id] = event

        for gold_query, extracted_query in zip(parse_queries(case["queries"]), extracted_queries):
            candidates = official_memory.search_agentic(gold_query.text, k=k)
            predicted = _predict(method, extracted_query, candidates, id_to_event, versioned_memory)
            rows.append(
                {
                    "case_id": case["case_id"],
                    "scenario": case.get("scenario", "unknown"),
                    "query_id": gold_query.query_id,
                    "scope": gold_query.scope,
                    "extracted_attribute": extracted_query.attribute,
                    "predicted": predicted,
                    "expected": gold_query.answer,
                    "correct": predicted == gold_query.answer,
                    "stale": is_stale_prediction(
                        predicted,
                        gold_query.answer,
                        case.get("old_values", []),
                    ),
                    "retrieved": [item.get("content") for item in candidates],
                }
            )

        stats = versioned_memory.stats()
        final_stats.append(
            {
                "official_memories": len(id_to_event),
                "active_memories": stats["active_memories"],
                "total_memories": stats["total_memories"],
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
    return {"method": method, "summary": summary, "queries": rows}


def _predict(
    method: str,
    query: Query,
    candidates: list[dict[str, Any]],
    id_to_event: dict[str, Event],
    versioned_memory: VersionedMemory,
) -> str | None:
    if method == "official_amem_raw_basic":
        for candidate in candidates:
            event = id_to_event.get(candidate.get("id"))
            if event is not None:
                return event.value if event.operation == "upsert" else None
        return None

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
        and event.operation != "noop"
        and event.timestamp <= (query.as_of or -1)
    ]
    if not valid_events:
        return None
    latest = max(valid_events, key=lambda event: event.timestamp)
    return latest.value if latest.operation == "upsert" else None


def _extraction_quality(cases: list[dict[str, Any]]) -> dict[str, float]:
    return {
        **{
            f"event_{key}": value
            for key, value in _field_scores(
                cases,
                "gold_events",
                "extracted_events",
                ["entity", "attribute", "value", "operation"],
            ).items()
        },
        **{
            f"query_{key}": value
            for key, value in _field_scores(
                cases,
                "gold_queries",
                "extracted_queries",
                ["entity", "attribute", "scope", "as_of"],
            ).items()
        },
    }


def _field_scores(
    cases: list[dict[str, Any]],
    gold_key: str,
    pred_key: str,
    fields: list[str],
) -> dict[str, float]:
    totals = {field: 0 for field in fields}
    correct = {field: 0 for field in fields}
    for case in cases:
        for gold, pred in zip(case[gold_key], case[pred_key]):
            for field in fields:
                totals[field] += 1
                if _norm(gold.get(field)) == _norm(pred.get(field)):
                    correct[field] += 1
    scores = {
        field: correct[field] / totals[field] if totals[field] else 0.0
        for field in fields
    }
    scores["all_fields"] = (
        sum(correct.values()) / sum(totals.values()) if sum(totals.values()) else 0.0
    )
    return scores


def _new_official_memory() -> AgenticMemorySystem:
    memory = AgenticMemorySystem(
        model_name="all-MiniLM-L6-v2",
        llm_backend="ollama",
        llm_model="llama3",
        evo_threshold=999999,
    )
    memory.process_memory = lambda note: (False, note)
    return memory


def _norm(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip().lower()


def _timestamp(value: int) -> str:
    return f"20250101{value:02d}00"


if __name__ == "__main__":
    main()
