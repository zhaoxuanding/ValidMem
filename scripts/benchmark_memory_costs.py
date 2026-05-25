from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from statistics import mean, pstdev
from typing import Any, Callable

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from evoforget.io import load_cases, parse_events, parse_queries
from evoforget.schema import Event, Query
from evoforget.stores import (
    BroadInvalidationMemory,
    LatestOnlyMemory,
    ValidityPropagationMemory,
    VersionedMemory,
)


MemoryFactory = Callable[[], Any]


METHODS: dict[str, MemoryFactory] = {
    "latest_only": LatestOnlyMemory,
    "versioned_vvm": VersionedMemory,
    "vpg_no_derived_edges": lambda: ValidityPropagationMemory(dependency_edges={}),
    "vpg_no_base_revoke": lambda: ValidityPropagationMemory(propagate_base_revoke=False),
    "validity_propagation_graph": ValidityPropagationMemory,
    "broad_invalidation": BroadInvalidationMemory,
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, nargs="+", required=True)
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--out-md", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=20)
    parser.add_argument("--methods", default=",".join(METHODS))
    args = parser.parse_args()

    methods = [item.strip() for item in args.methods.split(",") if item.strip()]
    unknown = sorted(set(methods) - set(METHODS))
    if unknown:
        raise ValueError(f"unknown methods: {unknown}")

    cases = []
    for path in args.data:
        cases.extend(load_cases(path))
    events_by_case = [parse_events(case["events"]) for case in cases]
    queries_by_case = [parse_queries(case["queries"]) for case in cases]

    report = {
        "inputs": [str(path) for path in args.data],
        "cases": len(cases),
        "events": sum(len(events) for events in events_by_case),
        "queries": sum(len(queries) for queries in queries_by_case),
        "repeats": args.repeats,
        "notes": [
            "Measures deterministic adapter state logic only; no A-MEM retrieval, reader, or LLM calls are included.",
            "All listed adapter methods add zero write-time LLM calls.",
            "Use these numbers as algorithmic overhead evidence, not as full pipeline latency.",
        ],
        "methods": [
            _benchmark_method(method, METHODS[method], events_by_case, queries_by_case, args.repeats)
            for method in methods
        ],
    }

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    args.out_md.write_text(_to_markdown(report), encoding="utf-8")
    print(_to_markdown(report))


def _benchmark_method(
    method: str,
    factory: MemoryFactory,
    events_by_case: list[list[Event]],
    queries_by_case: list[list[Query]],
    repeats: int,
) -> dict[str, Any]:
    ingest_ms: list[float] = []
    query_ms: list[float] = []
    active_counts: list[int] = []
    total_counts: list[int] = []
    answered_counts: list[int] = []

    for _ in range(repeats):
        memories = []
        start = time.perf_counter_ns()
        for events in events_by_case:
            memory = factory()
            for event in events:
                memory.ingest(event)
            memories.append(memory)
        ingest_ms.append((time.perf_counter_ns() - start) / 1_000_000)

        start = time.perf_counter_ns()
        answered = 0
        for memory, queries in zip(memories, queries_by_case):
            for query in queries:
                if memory.answer(query) is not None:
                    answered += 1
        query_ms.append((time.perf_counter_ns() - start) / 1_000_000)
        answered_counts.append(answered)

        stats = [memory.stats() for memory in memories]
        active_counts.append(sum(item.get("active_memories", 0) for item in stats))
        total_counts.append(sum(item.get("total_memories", 0) for item in stats))

    event_count = sum(len(events) for events in events_by_case)
    query_count = sum(len(queries) for queries in queries_by_case)
    return {
        "method": method,
        "ingest_ms_mean": mean(ingest_ms),
        "ingest_ms_std": pstdev(ingest_ms) if len(ingest_ms) > 1 else 0.0,
        "query_ms_mean": mean(query_ms),
        "query_ms_std": pstdev(query_ms) if len(query_ms) > 1 else 0.0,
        "ingest_us_per_event": mean(ingest_ms) * 1000 / event_count if event_count else 0.0,
        "query_us_per_query": mean(query_ms) * 1000 / query_count if query_count else 0.0,
        "active_memories_mean": mean(active_counts),
        "total_memories_mean": mean(total_counts),
        "answered_queries_mean": mean(answered_counts),
        "write_time_llm_calls": 0,
    }


def _to_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Memory Adapter Cost Benchmark",
        "",
        (
            f"{report['cases']} cases, {report['events']} events, {report['queries']} queries, "
            f"{report['repeats']} repeats."
        ),
        "",
        "Scope: deterministic adapter state logic only; no retriever, reader, or LLM calls.",
        "",
        "| Method | Ingest ms | Query ms | Ingest us/event | Query us/query | Active | Total | Write LLM calls |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in report["methods"]:
        lines.append(
            f"| {row['method']} | "
            f"{_fmt(row['ingest_ms_mean'], row['ingest_ms_std'])} | "
            f"{_fmt(row['query_ms_mean'], row['query_ms_std'])} | "
            f"{row['ingest_us_per_event']:.3f} | "
            f"{row['query_us_per_query']:.3f} | "
            f"{row['active_memories_mean']:.1f} | "
            f"{row['total_memories_mean']:.1f} | "
            f"{row['write_time_llm_calls']} |"
        )

    lines.extend([
        "",
        "Interpretation:",
        "",
        "- VVM/VPG add deterministic bookkeeping around version state and validity edges.",
        "- The adapter methods make zero write-time LLM calls; systems such as Mem0 infer or default A-MEM evolution need separate cost accounting because they call an LLM during writes.",
        "- These numbers should be reported as adapter overhead, not end-to-end memory-system latency.",
    ])
    return "\n".join(lines) + "\n"


def _fmt(avg: float, std: float) -> str:
    if std == 0:
        return f"{avg:.3f}"
    return f"{avg:.3f} +/- {std:.3f}"


if __name__ == "__main__":
    main()
