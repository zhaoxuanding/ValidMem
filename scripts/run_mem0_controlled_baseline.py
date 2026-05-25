from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

os.environ.setdefault("HF_HOME", r"D:\amem_official\hf-cache")
os.environ.setdefault(
    "SENTENCE_TRANSFORMERS_HOME",
    r"D:\amem_official\hf-cache\sentence-transformers",
)

from evoforget.io import load_cases, parse_events, parse_queries, write_json
from evoforget.metrics import is_stale_prediction, summarize
from evoforget.schema import Query


DASHSCOPE_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
METHODS = ["mem0_raw", "mem0_infer"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--model", default="qwen-plus")
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--limit-cases", type=int, default=0)
    parser.add_argument("--cases-per-scenario", type=int, default=0)
    parser.add_argument("--methods", default=",".join(METHODS))
    args = parser.parse_args()

    methods = [item.strip() for item in args.methods.split(",") if item.strip()]
    unknown = sorted(set(methods) - set(METHODS))
    if unknown:
        raise ValueError(f"unknown methods: {unknown}")

    cases = load_cases(args.data)
    if args.cases_per_scenario:
        cases = _select_cases_per_scenario(cases, args.cases_per_scenario)
    if args.limit_cases:
        cases = cases[: args.limit_cases]

    reader = QwenEvidenceReader(model=args.model, cache_path=args.cache)
    method_reports = []
    for method in methods:
        rows = _run_mem0_method(method, cases, reader, args.k, args.model)
        method_reports.append({"method": method, "summary": _reader_summary(rows), "queries": rows})

    report = {
        "dataset": str(args.data),
        "model": args.model,
        "k": args.k,
        "limit_cases": args.limit_cases,
        "cases_per_scenario": args.cases_per_scenario,
        "cases": len(cases),
        "methods": method_reports,
        "reader_cache": str(args.cache),
        "reader_calls": reader.calls,
        "notes": [
            "mem0_raw uses infer=False and stores event text directly.",
            "mem0_infer uses Mem0's own LLM-driven add/update/delete pipeline.",
            "Both methods use the same Qwen evidence reader for final QA.",
        ],
    }
    write_json(args.out, report)
    reader.save()


def _run_mem0_method(
    method: str,
    cases: list[dict[str, Any]],
    reader: "QwenEvidenceReader",
    k: int,
    model: str,
) -> list[dict[str, Any]]:
    from mem0 import Memory
    from qdrant_client import QdrantClient

    memory = Memory.from_config(_mem0_config(model=model, collection_name=method, client=QdrantClient(location=":memory:")))
    infer = method == "mem0_infer"
    rows: list[dict[str, Any]] = []

    try:
        for case in cases:
            user_id = f"{method}:{case['case_id']}"
            for event in parse_events(case["events"]):
                metadata = {
                    "case_id": case["case_id"],
                    "scenario": case.get("scenario", "unknown"),
                    "event_id": event.event_id,
                    "timestamp": event.timestamp,
                    "entity": event.entity,
                    "attribute": event.attribute,
                    "value": event.value,
                    "operation": event.operation,
                }
                memory.add(event.text, user_id=user_id, infer=infer, metadata=metadata)

            for query in parse_queries(case["queries"]):
                evidence = _mem0_search_evidence(memory, query.text, user_id=user_id, k=k)
                answer, raw_answer = reader.answer(query=query, evidence=evidence, method=method)
                rows.append(
                    {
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
                )
    finally:
        try:
            memory.vector_store.client.close()
        except Exception:
            pass
    return rows


def _mem0_config(model: str, collection_name: str, client: Any) -> dict[str, Any]:
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        raise RuntimeError("DASHSCOPE_API_KEY is not set")
    return {
        "llm": {
            "provider": "openai",
            "config": {
                "model": model,
                "api_key": api_key,
                "openai_base_url": DASHSCOPE_BASE_URL,
                "temperature": 0,
            },
        },
        "embedder": {
            "provider": "huggingface",
            "config": {
                "model": "all-MiniLM-L6-v2",
                "embedding_dims": 384,
                "model_kwargs": {
                    "cache_folder": r"D:\amem_official\hf-cache\sentence-transformers",
                },
            },
        },
        "vector_store": {
            "provider": "qdrant",
            "config": {
                "collection_name": collection_name,
                "client": client,
                "embedding_model_dims": 384,
            },
        },
        "history_db_path": f"results/{collection_name}_history.db",
        "version": "v1.1",
    }


def _mem0_search_evidence(memory: Any, question: str, user_id: str, k: int) -> list[dict[str, Any]]:
    result = memory.search(question, filters={"user_id": user_id}, top_k=k, threshold=0)
    evidence = []
    for rank, item in enumerate(result.get("results", []), start=1):
        metadata = item.get("metadata") or {}
        evidence.append(
            {
                "source": "mem0",
                "rank": rank,
                "text": str(item.get("memory") or ""),
                "score": item.get("score"),
                "timestamp": metadata.get("timestamp"),
                "event": {
                    "event_id": metadata.get("event_id"),
                    "timestamp": metadata.get("timestamp"),
                    "entity": metadata.get("entity"),
                    "attribute": metadata.get("attribute"),
                    "value": metadata.get("value"),
                    "operation": metadata.get("operation"),
                    "text": str(item.get("memory") or ""),
                },
            }
        )
    return evidence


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


def _reader_prompt(query: Query, evidence: list[dict[str, Any]]) -> str:
    evidence_lines = "\n".join(
        f"[{i}] t={item.get('timestamp')} attr={item.get('event', {}).get('attribute')} text={item['text']}"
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


if __name__ == "__main__":
    main()
