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

from evoforget.io import load_cases, parse_events, parse_queries, write_json
from evoforget.metrics import is_stale_prediction, summarize
from evoforget.schema import Event, Query
from evoforget.stores import BroadInvalidationMemory, ValidityPropagationMemory, VersionedMemory


METHODS = [
    "official_amem_raw",
    "amem_key_recency",
    "amem_vvm_scoped_noop",
    "amem_vvm_broad_invalidation",
    "amem_vvm_vpg_no_derived_edges",
    "amem_vvm_vpg_no_base_revoke",
    "amem_vvm_validity_graph",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--limit-cases", type=int, default=0)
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

    report = {
        "dataset": str(args.data),
        "k": args.k,
        "cases": len(cases),
        "notes": [
            "Gold structured events and queries are used to isolate cross-key validity propagation.",
            "ValidityPropagationMemory adds typed dependency invalidation on top of VVM/noop/scoped state.",
            "amem_key_recency is a strong same-key recency baseline over the same A-MEM top-k candidates.",
            "amem_vvm_broad_invalidation is an over-forgetting diagnostic baseline that invalidates all same-entity keys on any update/revoke.",
            "amem_vvm_vpg_no_derived_edges disables typed parent->child dependency edges but keeps base revoke propagation.",
            "amem_vvm_vpg_no_base_revoke keeps typed dependency edges but disables base revoke propagation to scoped children.",
            "Dependency edges: city -> nearest_airport/timezone; project -> project_channel/project_manager; base revoke -> scoped children with the same base attribute.",
        ],
        "methods": _run_methods(cases, args.k),
    }
    write_json(args.out, report)


def _run_methods(cases: list[dict[str, Any]], k: int) -> list[dict[str, Any]]:
    rows_by_method: dict[str, list[dict[str, Any]]] = {method: [] for method in METHODS}
    final_stats: list[dict[str, int]] = []

    for case in cases:
        events = parse_events(case["events"])
        queries = parse_queries(case["queries"])
        official_memory, id_to_event = _build_amem(events, case)
        vvm = VersionedMemory()
        broad = BroadInvalidationMemory()
        graph_no_derived = ValidityPropagationMemory(dependency_edges={})
        graph_no_base_revoke = ValidityPropagationMemory(propagate_base_revoke=False)
        graph = ValidityPropagationMemory()
        for event in events:
            vvm.ingest(event)
            broad.ingest(event)
            graph_no_derived.ingest(event)
            graph_no_base_revoke.ingest(event)
            graph.ingest(event)

        for query in queries:
            candidates = official_memory.search_agentic(query.text, k=k)
            retrieved = [
                {
                    "content": item.get("content"),
                    "event_id": item.get("id"),
                    "score": item.get("score"),
                }
                for item in candidates
            ]
            for method in METHODS:
                predicted = _predict(
                    method,
                    query,
                    candidates,
                    id_to_event,
                    vvm,
                    broad,
                    graph_no_derived,
                    graph_no_base_revoke,
                    graph,
                )
                rows_by_method[method].append(
                    {
                        "case_id": case["case_id"],
                        "scenario": case.get("scenario", "unknown"),
                        "query_id": query.query_id,
                        "scope": query.scope,
                        "attribute": query.attribute,
                        "predicted": predicted,
                        "expected": query.answer,
                        "correct": predicted == query.answer,
                        "stale": is_stale_prediction(predicted, query.answer, case.get("old_values", [])),
                        "retrieved": retrieved,
                    }
                )

        stats = graph.stats()
        final_stats.append(
            {
                "official_memories": len(id_to_event),
                "active_memories": stats["active_memories"],
                "total_memories": stats["total_memories"],
            }
        )

    return [_summarize_method(method, rows_by_method[method], final_stats) for method in METHODS]


def _summarize_method(
    method: str,
    rows: list[dict[str, Any]],
    final_stats: list[dict[str, int]],
) -> dict[str, Any]:
    summary = summarize(rows)
    summary.update(
        {
            "official_memories": sum(item["official_memories"] for item in final_stats),
            "active_memories": sum(item["active_memories"] for item in final_stats),
            "total_memories": sum(item["total_memories"] for item in final_stats),
            "by_scenario": {
                scenario: summarize(items)
                for scenario, items in _group_by(rows, "scenario").items()
            },
        }
    )
    return {"method": method, "summary": summary, "queries": rows}


def _predict(
    method: str,
    query: Query,
    candidates: list[dict[str, Any]],
    id_to_event: dict[str, Event],
    vvm: VersionedMemory,
    broad: BroadInvalidationMemory,
    graph_no_derived: ValidityPropagationMemory,
    graph_no_base_revoke: ValidityPropagationMemory,
    graph: ValidityPropagationMemory,
) -> str | None:
    if method == "official_amem_raw":
        for candidate in candidates:
            event = id_to_event.get(candidate.get("id"))
            if event is not None:
                return event.value if event.operation == "upsert" else None
        return None

    if method == "amem_key_recency":
        return _predict_key_recency(query, candidates, id_to_event)

    if method == "amem_vvm_validity_graph":
        memory = graph
    elif method == "amem_vvm_vpg_no_derived_edges":
        memory = graph_no_derived
    elif method == "amem_vvm_vpg_no_base_revoke":
        memory = graph_no_base_revoke
    elif method == "amem_vvm_broad_invalidation":
        memory = broad
    else:
        memory = vvm

    answer = memory.answer(query)
    if answer is None:
        return None
    return answer if _answer_in_candidates(answer, query, candidates, id_to_event) else None


def _predict_key_recency(
    query: Query,
    candidates: list[dict[str, Any]],
    id_to_event: dict[str, Event],
) -> str | None:
    cutoff = query.as_of if query.scope == "as_of" else None
    valid_events = [
        event
        for candidate in candidates
        if (event := id_to_event.get(candidate.get("id"))) is not None
        and event.operation != "noop"
        and (cutoff is None or event.timestamp <= cutoff)
        and event.entity == query.entity
        and event.attribute == query.attribute
    ]
    if not valid_events:
        return None
    latest = max(valid_events, key=lambda event: event.timestamp)
    return latest.value if latest.operation == "upsert" else None


def _answer_in_candidates(
    answer: str,
    query: Query,
    candidates: list[dict[str, Any]],
    id_to_event: dict[str, Event],
) -> bool:
    cutoff = query.as_of if query.scope == "as_of" else None
    for candidate in candidates:
        event = id_to_event.get(candidate.get("id"))
        if (
            event is not None
            and event.operation == "upsert"
            and event.value == answer
            and event.entity == query.entity
            and event.attribute == query.attribute
            and (cutoff is None or event.timestamp <= cutoff)
        ):
            return True
    return False


def _build_amem(events: list[Event], case: dict[str, Any]) -> tuple[AgenticMemorySystem, dict[str, Event]]:
    memory = AgenticMemorySystem(
        model_name="all-MiniLM-L6-v2",
        llm_backend="ollama",
        llm_model="llama3",
        evo_threshold=999999,
    )
    memory.process_memory = lambda note: (False, note)

    id_to_event: dict[str, Event] = {}
    for event in events:
        note_id = memory.add_note(
            event.text,
            tags=[event.entity, event.attribute, str(event.operation)],
            category=case.get("scenario", "validity_graph"),
            timestamp=f"20250101{event.timestamp:02d}00",
        )
        id_to_event[note_id] = event
    return memory, id_to_event


def _group_by(rows: list[dict[str, Any]], key: str) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(str(row.get(key, "unknown")), []).append(row)
    return grouped


if __name__ == "__main__":
    main()
