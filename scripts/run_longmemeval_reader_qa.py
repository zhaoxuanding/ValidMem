from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from evoforget.io import write_json


DASHSCOPE_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--retrieval", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--model", default="qwen-plus")
    parser.add_argument("--methods", default="bm25,dense_minilm,hybrid,recency")
    parser.add_argument("--question-types", default="")
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--max-session-chars", type=int, default=1200)
    args = parser.parse_args()

    methods = [item.strip() for item in args.methods.split(",") if item.strip()]
    selected_types = {item.strip() for item in args.question_types.split(",") if item.strip()}
    records = _load_records(args.data)
    retrieval = json.loads(args.retrieval.read_text(encoding="utf-8"))
    base_rows = [
        row for row in retrieval["methods"][0]["rows"]
        if not selected_types or row.get("question_type") in selected_types
    ]
    selected_ids = [row["question_id"] for row in base_rows[: args.limit]]
    selected = [records[qid] for qid in selected_ids if qid in records]
    reader = QwenReader(args.model, args.cache)

    method_reports = []
    for method in methods:
        rows_by_id = _retrieval_rows(retrieval, method)
        rows = []
        for record in selected:
            retrieval_row = rows_by_id[record["question_id"]]
            evidence = _session_evidence(record, retrieval_row["top_session_ids"], args.max_session_chars)
            answer, raw_answer = reader.answer(record["question"], evidence, method)
            rows.append(
                {
                    "question_id": record["question_id"],
                    "question_type": record["question_type"],
                    "question": record["question"],
                    "gold_answer": record["answer"],
                    "answer": answer,
                    "raw_answer": raw_answer,
                    "exact_match": _norm_answer(answer) == _norm_answer(record["answer"]),
                    "token_f1": _token_f1(answer or "", record["answer"]),
                    "contains_gold": _norm_answer(record["answer"]) in _norm_answer(answer or ""),
                    "retrieval_recall_any": retrieval_row["recall_any"],
                    "retrieval_recall_fraction": retrieval_row["recall_fraction"],
                    "retrieval_mrr": retrieval_row["mrr"],
                    "evidence_session_ids": retrieval_row["top_session_ids"],
                    "evidence_chars": sum(len(item["text"]) for item in evidence),
                }
            )
        method_reports.append({"method": method, "summary": _summary(rows), "queries": rows})

    report = {
        "dataset": str(args.data),
        "retrieval": str(args.retrieval),
        "model": args.model,
        "limit": args.limit,
        "question_types": sorted(selected_types),
        "instances": len(selected),
        "max_session_chars": args.max_session_chars,
        "methods": method_reports,
        "reader_cache": str(args.cache),
        "reader_calls": reader.calls,
    }
    write_json(args.out, report)
    reader.save()


class QwenReader:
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

    def answer(self, question: str, evidence: list[dict[str, Any]], method: str) -> tuple[str | None, str | None]:
        prompt = _prompt(question, evidence)
        key = _cache_key(self.model, method, question, evidence)
        if key not in self.cache:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "Answer questions using only the supplied conversation evidence. Return JSON only.",
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0,
            )
            self.cache[key] = _loads_json_object(response.choices[0].message.content or "{}")
            self.calls += 1
            self.save()
        raw = self.cache[key].get("answer")
        answer = None if raw is None else str(raw).strip()
        if answer and answer.lower() in {"unknown", "insufficient evidence", "null", "none"}:
            answer = None
        return answer, None if raw is None else str(raw)

    def save(self) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(json.dumps(self.cache, indent=2, ensure_ascii=False), encoding="utf-8")


def _load_records(path: Path) -> dict[str, dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {item["question_id"]: item for item in data}


def _retrieval_rows(report: dict[str, Any], method: str) -> dict[str, dict[str, Any]]:
    for entry in report.get("methods", []):
        if entry.get("method") == method:
            return {row["question_id"]: row for row in entry.get("rows", [])}
    raise ValueError(f"method not found in retrieval report: {method}")


def _session_evidence(
    record: dict[str, Any],
    session_ids: list[str],
    max_session_chars: int,
) -> list[dict[str, Any]]:
    id_to_session = {
        session_id: (session, date)
        for session_id, session, date in zip(
            record["haystack_session_ids"],
            record["haystack_sessions"],
            record.get("haystack_dates", [""] * len(record["haystack_sessions"])),
        )
    }
    evidence = []
    for rank, session_id in enumerate(session_ids, start=1):
        if session_id not in id_to_session:
            continue
        session, date = id_to_session[session_id]
        text = _session_to_text(session)
        if len(text) > max_session_chars:
            text = text[:max_session_chars] + "\n[truncated]"
        evidence.append({"rank": rank, "session_id": session_id, "date": date, "text": text})
    return evidence


def _session_to_text(session: list[dict[str, Any]]) -> str:
    return "\n".join(f"{turn.get('role', '')}: {turn.get('content', '')}" for turn in session)


def _prompt(question: str, evidence: list[dict[str, Any]]) -> str:
    evidence_text = "\n\n".join(
        f"[{item['rank']}] session_id={item['session_id']} date={item['date']}\n{item['text']}"
        for item in evidence
    )
    return f"""
Use only the evidence sessions below to answer the question.

Return JSON with exactly one key:
- answer: a concise answer string, or "unknown" if the evidence is insufficient.

Question: {question}

Evidence:
{evidence_text}
"""


def _summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "queries": len(rows),
        "exact_match": _mean([float(row["exact_match"]) for row in rows]),
        "token_f1": _mean([float(row["token_f1"]) for row in rows]),
        "contains_gold": _mean([float(row["contains_gold"]) for row in rows]),
        "retrieval_recall_any": _mean([float(row["retrieval_recall_any"]) for row in rows]),
        "retrieval_recall_fraction": _mean([float(row["retrieval_recall_fraction"]) for row in rows]),
        "retrieval_mrr": _mean([float(row["retrieval_mrr"]) for row in rows]),
        "avg_evidence_chars": _mean([float(row["evidence_chars"]) for row in rows]),
        "by_question_type": {
            question_type: {
                "queries": len(items),
                "exact_match": _mean([float(row["exact_match"]) for row in items]),
                "token_f1": _mean([float(row["token_f1"]) for row in items]),
                "contains_gold": _mean([float(row["contains_gold"]) for row in items]),
            }
            for question_type, items in _group_by(rows, "question_type").items()
        },
    }


def _token_f1(prediction: str, gold: str) -> float:
    pred_tokens = _answer_tokens(prediction)
    gold_tokens = _answer_tokens(gold)
    if not pred_tokens and not gold_tokens:
        return 1.0
    if not pred_tokens or not gold_tokens:
        return 0.0
    common = Counter(pred_tokens) & Counter(gold_tokens)
    overlap = sum(common.values())
    if overlap == 0:
        return 0.0
    precision = overlap / len(pred_tokens)
    recall = overlap / len(gold_tokens)
    return 2 * precision * recall / (precision + recall)


def _answer_tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", _norm_answer(text))


def _norm_answer(text: str | None) -> str:
    if text is None:
        return ""
    text = str(text).lower()
    text = re.sub(r"\b(a|an|the)\b", " ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def _loads_json_object(content: str) -> dict[str, Any]:
    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?", "", cleaned).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()
    return json.loads(cleaned)


def _cache_key(model: str, method: str, question: str, evidence: list[dict[str, Any]]) -> str:
    payload = {"model": model, "method": method, "question": question, "evidence": evidence}
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _group_by(rows: list[dict[str, Any]], key: str) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[str(row.get(key, "unknown"))].append(row)
    return grouped


if __name__ == "__main__":
    main()
