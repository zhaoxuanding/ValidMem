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

from evoforget.io import write_json

METHODS = ["bm25", "dense_minilm", "hybrid", "recency", "amem_agentic"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--question-types", default="knowledge-update,temporal-reasoning")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--model-name", default="all-MiniLM-L6-v2")
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--skip-amem", action="store_true", help="Skip A-MEM agentic retrieval (costly).")
    args = parser.parse_args()

    selected_types = {item.strip() for item in args.question_types.split(",") if item.strip()}
    records = _load_records(args.data, selected_types, args.limit)
    dense = _dense_scores(records, model_name=args.model_name, batch_size=args.batch_size)

    active_methods = [m for m in METHODS if not (args.skip_amem and m == "amem_agentic")]
    method_rows: dict[str, list[dict[str, Any]]] = {method: [] for method in active_methods}

    # Build per-record A-MEM stores.
    amem_stores = _build_amem_stores(records) if "amem_agentic" in active_methods else {}

    for index, record in enumerate(records):
        gold_ids = set(record["answer_session_ids"])
        session_ids = record["haystack_session_ids"]
        session_texts = [_session_to_text(session) for session in record["haystack_sessions"]]
        bm25_scores = _bm25_scores(record["question"], session_texts)
        dense_scores = dense[index]
        recency_scores = _recency_scores(record)
        hybrid_scores = _minmax(dense_scores, higher_is_better=True)
        bm25_norm = _minmax(bm25_scores, higher_is_better=True)
        hybrid_scores = [0.7 * d + 0.3 * b for d, b in zip(hybrid_scores, bm25_norm)]

        # A-MEM agentic retrieval.
        amem_top_ids: list[str] = []
        if "amem_agentic" in active_methods:
            amem_top_ids = _amem_retrieve(amem_stores[index], record["question"], session_ids, args.k)

        score_map = {
            "bm25": bm25_scores,
            "dense_minilm": dense_scores,
            "hybrid": hybrid_scores,
            "recency": recency_scores,
        }
        for method, scores in score_map.items():
            if method not in active_methods:
                continue
            top_indices = _topk(scores, args.k)
            top_session_ids = [session_ids[item] for item in top_indices]
            method_rows[method].append(_make_row(record, top_session_ids, gold_ids))

        if "amem_agentic" in active_methods:
            method_rows["amem_agentic"].append(_make_row(record, amem_top_ids, gold_ids))

    report = {
        "dataset": str(args.data),
        "question_types": sorted(selected_types),
        "limit": args.limit,
        "k": args.k,
        "instances": len(records),
        "type_counts": dict(Counter(record["question_type"] for record in records)),
        "methods": [
            {
                "method": method,
                "summary": _summarize(rows),
                "by_question_type": _summarize_by_type(rows),
                "rows": rows,
            }
            for method, rows in method_rows.items()
        ],
    }
    write_json(args.out, report)


def _load_records(path: Path, selected_types: set[str], limit: int) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    records = [
        item
        for item in data
        if item.get("question_type") in selected_types and item.get("answer_session_ids")
    ]
    if limit:
        records = records[:limit]
    return records


def _dense_scores(records: list[dict[str, Any]], model_name: str, batch_size: int) -> list[list[float]]:
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(model_name)

    # Encode questions in one pass (they are short).
    question_embeddings = model.encode(
        [record["question"] for record in records],
        batch_size=batch_size,
        normalize_embeddings=True,
        show_progress_bar=True,
    )

    # Encode session texts in chunks to bound memory.
    CHUNK_RECORDS = 10
    all_scores: list[list[float]] = []
    for chunk_start in range(0, len(records), CHUNK_RECORDS):
        chunk = records[chunk_start : chunk_start + CHUNK_RECORDS]
        chunk_offsets: list[int] = []
        chunk_texts: list[str] = []
        for record in chunk:
            chunk_offsets.append(len(chunk_texts))
            chunk_texts.extend(_session_to_text(session) for session in record["haystack_sessions"])
        chunk_offsets.append(len(chunk_texts))

        chunk_embeddings = model.encode(
            chunk_texts,
            batch_size=batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        for i, q_idx in enumerate(range(chunk_start, chunk_start + len(chunk))):
            start = chunk_offsets[i]
            end = chunk_offsets[i + 1]
            scores = chunk_embeddings[start:end] @ question_embeddings[q_idx]
            all_scores.append([float(item) for item in scores])

    return all_scores


def _session_to_text(session: list[dict[str, Any]]) -> str:
    parts = []
    for turn in session:
        role = turn.get("role", "")
        content = str(turn.get("content", ""))
        parts.append(f"{role}: {content}")
    return "\n".join(parts)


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


def _recency_scores(record: dict[str, Any]) -> list[float]:
    # LongMemEval_S haystack sessions are sorted by timestamp. Higher is newer.
    return [float(index) for index, _ in enumerate(record["haystack_session_ids"])]


def _topk(scores: list[float], k: int) -> list[int]:
    return sorted(range(len(scores)), key=lambda index: scores[index], reverse=True)[:k]


def _recall_fraction(top_session_ids: list[str], gold_ids: set[str]) -> float:
    if not gold_ids:
        return 0.0
    return len(set(top_session_ids) & gold_ids) / len(gold_ids)


def _mrr(top_session_ids: list[str], gold_ids: set[str]) -> float:
    for rank, session_id in enumerate(top_session_ids, start=1):
        if session_id in gold_ids:
            return 1 / rank
    return 0.0


def _make_row(record: dict[str, Any], top_session_ids: list[str], gold_ids: set[str]) -> dict[str, Any]:
    return {
        "question_id": record["question_id"],
        "question_type": record["question_type"],
        "answer_session_ids": record["answer_session_ids"],
        "top_session_ids": top_session_ids,
        "recall_any": any(item in gold_ids for item in top_session_ids),
        "recall_fraction": _recall_fraction(top_session_ids, gold_ids),
        "mrr": _mrr(top_session_ids, gold_ids),
    }


def _build_amem_stores(records: list[dict[str, Any]]) -> list[tuple[Any, dict[str, str]]]:
    import logging
    from agentic_memory.memory_system import AgenticMemorySystem

    logging.getLogger("agentic_memory").setLevel(logging.CRITICAL)
    logging.getLogger("litellm").setLevel(logging.CRITICAL)

    stores: list[tuple[Any, dict[str, str]]] = []
    for record in records:
        memory = AgenticMemorySystem(
            model_name="all-MiniLM-L6-v2",
            llm_backend="ollama",
            llm_model="llama3",
            evo_threshold=999999,
        )
        memory.process_memory = lambda note: (False, note)
        note_to_session: dict[str, str] = {}
        for i, session in enumerate(record["haystack_sessions"]):
            session_id = record["haystack_session_ids"][i]
            date = record.get("haystack_dates", [None] * len(record["haystack_sessions"]))[i]
            note_id = memory.add_note(
                _session_to_text(session),
                tags=[session_id, record["question_type"]],
                category="longmemeval",
                timestamp=date or "2023-01-01",
            )
            note_to_session[note_id] = session_id
        stores.append((memory, note_to_session))
    return stores


def _amem_retrieve(
    store_and_map: tuple[Any, dict[str, str]], question: str, session_ids: list[str], k: int
) -> list[str]:
    memory, note_to_session = store_and_map
    candidates = memory.search_agentic(question, k=k)
    result: list[str] = []
    for candidate in candidates:
        note_id = candidate.get("id")
        if note_id and note_id in note_to_session:
            result.append(note_to_session[note_id])
    return result[:k]


def _summarize(rows: list[dict[str, Any]]) -> dict[str, float]:
    return {
        "instances": len(rows),
        "recall_any": _mean([float(row["recall_any"]) for row in rows]),
        "recall_fraction": _mean([float(row["recall_fraction"]) for row in rows]),
        "mrr": _mean([float(row["mrr"]) for row in rows]),
    }


def _summarize_by_type(rows: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["question_type"]].append(row)
    return {question_type: _summarize(items) for question_type, items in grouped.items()}


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _minmax(values: list[float], higher_is_better: bool) -> list[float]:
    if not values:
        return []
    min_value = min(values)
    max_value = max(values)
    if max_value == min_value:
        return [0.0 for _ in values]
    normalized = [(value - min_value) / (max_value - min_value) for value in values]
    if higher_is_better:
        return normalized
    return [1 - value for value in normalized]


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


if __name__ == "__main__":
    main()
