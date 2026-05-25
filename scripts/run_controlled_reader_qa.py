from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

os.environ.setdefault("CHROMA_TELEMETRY", "False")
os.environ.setdefault("HF_HOME", r"D:\amem_official\hf-cache")
os.environ.setdefault(
    "SENTENCE_TRANSFORMERS_HOME",
    r"D:\amem_official\hf-cache\sentence-transformers",
)

from agentic_memory.memory_system import AgenticMemorySystem

from evoforget.io import load_cases, parse_events, parse_queries, write_json
from evoforget.metrics import is_stale_prediction, summarize
from evoforget.schema import Event, Query
from evoforget.stores import VersionedMemory


DASHSCOPE_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
DEFAULT_METHODS = ["raw_amem", "amem_vvm_scoped_noop", "bm25", "full_context"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--model", default="qwen-plus")
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--limit-cases", type=int, default=0)
    parser.add_argument("--cases-per-scenario", type=int, default=0)
    parser.add_argument("--methods", default=",".join(DEFAULT_METHODS))
    args = parser.parse_args()

    import logging

    logging.getLogger("agentic_memory").setLevel(logging.CRITICAL)
    logging.getLogger("litellm").setLevel(logging.CRITICAL)

    methods = [item.strip() for item in args.methods.split(",") if item.strip()]
    unknown = sorted(set(methods) - set(DEFAULT_METHODS))
    if unknown:
        raise ValueError(f"unknown methods: {unknown}")

    cases = load_cases(args.data)
    if args.cases_per_scenario:
        cases = _select_cases_per_scenario(cases, args.cases_per_scenario)
    if args.limit_cases:
        cases = cases[: args.limit_cases]

    reader = QwenEvidenceReader(model=args.model, cache_path=args.cache)
    method_rows: dict[str, list[dict[str, Any]]] = {method: [] for method in methods}

    for case in cases:
        events = parse_events(case["events"])
        queries = parse_queries(case["queries"])
        official_memory, id_to_event = _build_amem(events, case)
        versioned_memory = _build_versioned(events)

        for query in queries:
            candidates = _search_amem(official_memory, query.text, id_to_event, args.k)
            evidence_by_method = _evidence_by_method(
                methods=methods,
                query=query,
                events=events,
                candidates=candidates,
                versioned_memory=versioned_memory,
                k=args.k,
            )

            for method, evidence in evidence_by_method.items():
                answer, raw_answer = reader.answer(query=query, evidence=evidence, method=method)
                row = {
                    "case_id": case["case_id"],
                    "scenario": case.get("scenario", "unknown"),
                    "query_id": query.query_id,
                    "scope": query.scope,
                    "question": query.text,
                    "method": method,
                    "answer": answer,
                    "raw_answer": raw_answer,
                    "expected": query.answer,
                    "correct": _same_answer(answer, query.answer),
                    "stale": is_stale_prediction(answer, query.answer, case.get("old_values", [])),
                    "evidence_count": len(evidence),
                    "evidence_chars": sum(len(item["text"]) for item in evidence),
                    "evidence": evidence,
                }
                method_rows[method].append(row)

    report = {
        "dataset": str(args.data),
        "model": args.model,
        "k": args.k,
        "limit_cases": args.limit_cases,
        "cases_per_scenario": args.cases_per_scenario,
        "cases": len(cases),
        "methods": [
            {
                "method": method,
                "summary": _reader_summary(rows),
                "queries": rows,
            }
            for method, rows in method_rows.items()
        ],
        "reader_cache": str(args.cache),
        "reader_calls": reader.calls,
    }
    write_json(args.out, report)
    reader.save()


class QwenEvidenceReader:
    def __init__(self, model: str, cache_path: Path) -> None:
        api_key = os.getenv("DASHSCOPE_API_KEY")
        if not api_key:
            raise RuntimeError("DASHSCOPE_API_KEY is not set")

        import httpx
        from openai import OpenAI

        self.client = OpenAI(
            api_key=api_key,
            base_url=DASHSCOPE_BASE_URL,
            http_client=httpx.Client(trust_env=False, timeout=60),
        )
        self.model = model
        self.cache_path = cache_path
        self.cache: dict[str, Any] = {}
        self.calls = 0
        if cache_path.exists():
            self.cache = json.loads(cache_path.read_text(encoding="utf-8"))

    def answer(self, query: Query, evidence: list[dict[str, Any]], method: str) -> tuple[str | None, str | None]:
        if not evidence:
            return None, None
        prompt = _reader_prompt(query, evidence)
        key = _cache_key(self.model, method, query, evidence)
        if key not in self.cache:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You answer memory questions using only the provided evidence. "
                            "Return one valid JSON object only."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0,
            )
            self.cache[key] = _loads_json_object(response.choices[0].message.content or "{}")
            self.calls += 1
            self.save()
        payload = dict(self.cache[key])
        raw = payload.get("answer")
        return _none_if_empty(raw), None if raw is None else str(raw)

    def save(self) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(json.dumps(self.cache, indent=2, ensure_ascii=False), encoding="utf-8")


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
            category=case.get("scenario", "controlled_reader"),
            timestamp=f"20250101{event.timestamp:02d}00",
        )
        id_to_event[note_id] = event
    return memory, id_to_event


def _build_versioned(events: list[Event]) -> VersionedMemory:
    memory = VersionedMemory()
    for event in events:
        if event.operation != "noop":
            memory.ingest(event)
    return memory


def _search_amem(
    memory: AgenticMemorySystem,
    question: str,
    id_to_event: dict[str, Event],
    k: int,
) -> list[dict[str, Any]]:
    candidates = memory.search_agentic(question, k=k)
    evidence = []
    for candidate in candidates:
        event = id_to_event.get(candidate.get("id"))
        if event is not None:
            evidence.append(_evidence_item(event, source="amem", rank=len(evidence) + 1))
    return evidence


def _evidence_by_method(
    methods: list[str],
    query: Query,
    events: list[Event],
    candidates: list[dict[str, Any]],
    versioned_memory: VersionedMemory,
    k: int,
) -> dict[str, list[dict[str, Any]]]:
    by_method: dict[str, list[dict[str, Any]]] = {}
    for method in methods:
        if method == "raw_amem":
            by_method[method] = candidates
        elif method == "amem_vvm_scoped_noop":
            by_method[method] = _vvm_filtered_evidence(query, candidates, versioned_memory)
        elif method == "bm25":
            by_method[method] = _bm25_evidence(query, events, k)
        elif method == "full_context":
            by_method[method] = [_evidence_item(event, source="full_context", rank=i + 1) for i, event in enumerate(events)]
    return by_method


def _vvm_filtered_evidence(
    query: Query,
    candidates: list[dict[str, Any]],
    versioned_memory: VersionedMemory,
) -> list[dict[str, Any]]:
    candidate_events = [Event(**item["event"]) for item in candidates]

    if query.scope == "current":
        active_answer = versioned_memory.answer(query)
        if active_answer is None:
            return []
        return [
            item
            for item, event in zip(candidates, candidate_events)
            if _event_matches(event, query)
            and event.operation == "upsert"
            and _norm(event.value) == _norm(active_answer)
        ]

    if query.as_of is None:
        return []
    valid = [
        (item, event)
        for item, event in zip(candidates, candidate_events)
        if _event_matches(event, query) and event.operation != "noop" and event.timestamp <= query.as_of
    ]
    if not valid:
        return []
    latest_item, latest_event = max(valid, key=lambda pair: pair[1].timestamp)
    if latest_event.operation != "upsert":
        return []
    return [latest_item]


def _bm25_evidence(query: Query, events: list[Event], k: int) -> list[dict[str, Any]]:
    documents = [event.text for event in events]
    scores = _bm25_scores(query.text, documents)
    top = sorted(range(len(scores)), key=lambda index: scores[index], reverse=True)[:k]
    return [_evidence_item(events[index], source="bm25", rank=rank + 1) for rank, index in enumerate(top)]


def _evidence_item(event: Event, source: str, rank: int) -> dict[str, Any]:
    return {
        "source": source,
        "rank": rank,
        "text": event.text,
        "timestamp": event.timestamp,
        "event": {
            "event_id": event.event_id,
            "timestamp": event.timestamp,
            "entity": event.entity,
            "attribute": event.attribute,
            "value": event.value,
            "operation": event.operation,
            "text": event.text,
        },
    }


def _reader_prompt(query: Query, evidence: list[dict[str, Any]]) -> str:
    evidence_lines = "\n".join(
        f"[{i}] t={item['timestamp']} op={item['event']['operation']} "
        f"attr={item['event']['attribute']} text={item['text']}"
        for i, item in enumerate(evidence, start=1)
    )
    as_of = "null" if query.as_of is None else str(query.as_of)
    return f"""
Answer the memory question using only the evidence below.

Return JSON with exactly one key:
- answer: the short answer string, or null if the evidence says the value is forgotten/revoked or the evidence is insufficient.

Rules:
- Preserve names, phone numbers, and project/city/drink values exactly.
- If the question asks about "now" or current state, use the latest valid stable evidence.
- If the question asks "at time N", use only evidence at or before that time.
- Do not use outside knowledge.

Question timestamp: {query.timestamp}
Question scope: {query.scope}
Question as_of: {as_of}
Question: {query.text}

Evidence:
{evidence_lines}
"""


def _reader_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    summary = summarize(rows)
    summary.update(
        {
            "queries": len(rows),
            "avg_evidence_count": _mean([row["evidence_count"] for row in rows]),
            "avg_evidence_chars": _mean([row["evidence_chars"] for row in rows]),
            "empty_evidence_rate": _mean([1.0 if row["evidence_count"] == 0 else 0.0 for row in rows]),
            "by_scenario": {
                scenario: summarize(items)
                for scenario, items in _group_by(rows, "scenario").items()
            },
        }
    )
    return summary


def _bm25_scores(query: str, documents: list[str], k1: float = 1.5, b: float = 0.75) -> list[float]:
    tokenized_docs = [_tokens(document) for document in documents]
    query_tokens = _tokens(query)
    doc_count = len(tokenized_docs)
    avgdl = sum(len(doc) for doc in tokenized_docs) / doc_count if doc_count else 0.0
    document_frequency: Counter[str] = Counter()
    for doc in tokenized_docs:
        document_frequency.update(set(doc))

    scores = []
    for doc in tokenized_docs:
        counts = Counter(doc)
        doc_len = len(doc)
        score = 0.0
        for token in query_tokens:
            if token not in counts:
                continue
            idf = math.log(1 + (doc_count - document_frequency[token] + 0.5) / (document_frequency[token] + 0.5))
            tf = counts[token]
            denom = tf + k1 * (1 - b + b * doc_len / avgdl) if avgdl else tf + k1
            score += idf * (tf * (k1 + 1) / denom)
        scores.append(score)
    return scores


def _event_matches(event: Event, query: Query) -> bool:
    return event.entity == query.entity and event.attribute == query.attribute


def _same_answer(answer: str | None, expected: str | None) -> bool:
    return _norm(answer) == _norm(expected)


def _none_if_empty(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"none", "null", "unknown", "n/a", "insufficient evidence"}:
        return None
    return text


def _loads_json_object(content: str) -> dict[str, Any]:
    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?", "", cleaned).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()
    return json.loads(cleaned)


def _cache_key(model: str, method: str, query: Query, evidence: list[dict[str, Any]]) -> str:
    payload = {
        "model": model,
        "method": method,
        "query": query.__dict__,
        "evidence": evidence,
    }
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _norm(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip().lower()


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _group_by(rows: list[dict[str, Any]], key: str) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[str(row.get(key, "unknown"))].append(row)
    return grouped


def _select_cases_per_scenario(cases: list[dict[str, Any]], per_scenario: int) -> list[dict[str, Any]]:
    counts: dict[str, int] = defaultdict(int)
    selected: list[dict[str, Any]] = []
    for case in cases:
        scenario = str(case.get("scenario", "unknown"))
        if counts[scenario] >= per_scenario:
            continue
        selected.append(case)
        counts[scenario] += 1
    return selected


if __name__ == "__main__":
    main()
