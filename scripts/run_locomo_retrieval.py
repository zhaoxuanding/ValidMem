"""LoCoMo retrieval experiment: raw A-MEM vs A-MEM + temporal validity filtering.

Zero API cost. Uses only retrieval-quality metrics (Recall@k, MRR, Stale Recall).
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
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
logging.getLogger("agentic_memory").setLevel(logging.CRITICAL)
logging.getLogger("litellm").setLevel(logging.CRITICAL)

from agentic_memory.memory_system import AgenticMemorySystem
from evoforget.io import write_json

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------


def load_locomo(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


# ---------------------------------------------------------------------------
# Observation extraction
# ---------------------------------------------------------------------------

_OBS_TOPIC_RE = re.compile(
    r"\b(attended|joined|went to|applied to|passed|taking|looking into|"
    r"considering|decided|preparing|volunteer|working on|exploring|"
    r"started|beginning|continuing|finished|completed|received|got|"
    r"ran|participated|spoke|talked|shared|told|mentioned|realized|"
    r"feeling|feels|felt|believes|thinks|thought|knows|knew|"
    r"adopted|adoption|LGBTQ|transgender|career|counseling|"
    r"mental health|hiking|painting|reading|running|violin|"
    r"necklace|library|bookshelf|activist|activism|mentor|"
    r"mother|father|parent|family|kids|children|"
    r"relationship|single|married|partner|friend)\b",
    re.IGNORECASE,
)


def _topic_key(text: str) -> str:
    """Derive a coarse topic key for grouping related observations."""
    lowered = text.lower()
    if any(w in lowered for w in ("adopt", "adoption", "agency")):
        return "adoption"
    if any(w in lowered for w in ("counsel", "mental health", "career", "psycholog")):
        return "career"
    if any(w in lowered for w in ("lgbtq", "transgender", "pride", "activist", "support group", "conference")):
        return "lgbtq_activism"
    if any(w in lowered for w in ("race", "marathon", "charity", "5k", "10k")):
        return "fitness_race"
    if any(w in lowered for w in ("hiking", "hike", "biking", "bike", "camping", "outdoor")):
        return "outdoor"
    if any(w in lowered for w in ("paint", "art", "museum", "pottery", "craft")):
        return "art_craft"
    if any(w in lowered for w in ("book", "read", "library")):
        return "books"
    if any(w in lowered for w in ("necklace", "gift", "grandmother")):
        return "treasure"
    if any(w in lowered for w in ("mentor", "youth", "teen")):
        return "mentorship"
    if any(w in lowered for w in ("relationship", "single", "dating", "partner", "married")):
        return "relationship"
    if any(w in lowered for w in ("kids", "child", "daughter", "son", "family", "mother", "father")):
        return "family"
    if any(w in lowered for w in ("violin", "music", "concert")):
        return "music"
    if any(w in lowered for w in ("road trip", "travel", "trip")):
        return "travel"
    if any(w in lowered for w in ("school", "student", "education", "university")):
        return "education"
    if any(w in lowered for w in ("self-care", "self care", "me-time")):
        return "wellness"
    return "other"


@dataclass
class ObsNote:
    """A single observation turned into a memory note."""
    text: str
    speaker: str
    session_idx: int
    session_date: str
    evidence_ids: list[str]
    topic: str = ""
    note_id: str = ""  # filled after A-MEM ingestion


@dataclass
class QAItem:
    question: str
    answer: str
    evidence_ids: list[str]
    category: int
    conversation_idx: int


def extract_observations(conversation: dict[str, Any]) -> list[ObsNote]:
    """Extract all observations from a LoCoMo conversation."""
    obs_list: list[ObsNote] = []
    obs_dict = conversation.get("observation", {})
    conv = conversation.get("conversation", {})

    for obs_key, speakers_data in obs_dict.items():
        # obs_key like "session_1_observation"
        match = re.match(r"session_(\d+)_observation", obs_key)
        if not match:
            continue
        session_idx = int(match.group(1))
        date_key = f"session_{session_idx}_date_time"
        session_date = conv.get(date_key, "")

        if isinstance(speakers_data, dict):
            for speaker, facts in speakers_data.items():
                if not isinstance(facts, list):
                    continue
                for fact_entry in facts:
                    if not isinstance(fact_entry, list) or len(fact_entry) < 2:
                        continue
                    text = str(fact_entry[0]).strip()
                    evidence = fact_entry[1] if isinstance(fact_entry[1], str) else str(fact_entry[1])
                    evidence_ids = [e.strip() for e in evidence.split(",")] if "," in evidence else [evidence.strip()]
                    if not text:
                        continue
                    obs_list.append(ObsNote(
                        text=text,
                        speaker=speaker,
                        session_idx=session_idx,
                        session_date=str(session_date),
                        evidence_ids=evidence_ids,
                        topic=_topic_key(text),
                    ))
    return obs_list


def extract_qas(conversation: dict[str, Any], conv_idx: int) -> list[QAItem]:
    """Extract all QA pairs that have answers."""
    qas = []
    for qa in conversation.get("qa", []):
        if not qa.get("answer") or not qa.get("question"):
            continue
        evidence = qa.get("evidence", [])
        if isinstance(evidence, str):
            evidence = [evidence]
        qas.append(QAItem(
            question=str(qa["question"]).strip(),
            answer=str(qa["answer"]).strip(),
            evidence_ids=[str(e).strip() for e in evidence],
            category=int(qa.get("category", 0)),
            conversation_idx=conv_idx,
        ))
    return qas


# ---------------------------------------------------------------------------
# A-MEM helpers
# ---------------------------------------------------------------------------


def new_amem() -> AgenticMemorySystem:
    memory = AgenticMemorySystem(
        model_name="all-MiniLM-L6-v2",
        llm_backend="ollama",
        llm_model="llama3",
        evo_threshold=999999,
    )
    memory.process_memory = lambda note: (False, note)
    return memory


def ingest_observations(memory: AgenticMemorySystem, observations: list[ObsNote]) -> None:
    """Add all observations as A-MEM notes."""
    for obs in observations:
        note_id = memory.add_note(
            obs.text,
            tags=[obs.speaker, obs.topic, f"session_{obs.session_idx}"],
            category="locomo",
            timestamp=_format_timestamp(obs.session_date),
        )
        obs.note_id = note_id


def _format_timestamp(date_str: str) -> str:
    """Normalize a date like '8 May 2023 at 1:56 pm' into YYYYMMDDHHmm."""
    if not date_str:
        return "202301010000"
    try:
        # Parse "8 May 2023 at 1:56 pm"
        match = re.match(r"(\d{1,2})\s+(\w+)\s+(\d{4})\s+at\s+(\d{1,2}):(\d{2})\s+(am|pm)", date_str, re.IGNORECASE)
        if match:
            day, month_name, year, hour, minute, ampm = match.groups()
            month_map = {
                "january": 1, "february": 2, "march": 3, "april": 4,
                "may": 5, "june": 6, "july": 7, "august": 8,
                "september": 9, "october": 10, "november": 11, "december": 12,
            }
            month = month_map.get(month_name.lower(), 1)
            h = int(hour)
            if ampm.lower() == "pm" and h < 12:
                h += 12
            if ampm.lower() == "am" and h == 12:
                h = 0
            return f"{int(year):04d}{month:02d}{int(day):02d}{h:02d}{int(minute):02d}"
    except (ValueError, AttributeError):
        pass
    return "202301010000"


# ---------------------------------------------------------------------------
# Retrieval & VVM filtering
# ---------------------------------------------------------------------------


def retrieve_raw(memory: AgenticMemorySystem, question: str, k: int) -> list[str]:
    """Raw A-MEM retrieval: return top-k note IDs."""
    candidates = memory.search_agentic(question, k=k)
    return [c.get("id", "") for c in candidates if c.get("id")]


def retrieve_recency_weighted(
    memory: AgenticMemorySystem,
    question: str,
    k: int,
    observations: list[ObsNote],
) -> list[str]:
    """A-MEM retrieval with recency boost.

    Retrieves k*2 candidates, then re-ranks by a weighted combination of
    semantic rank and session recency. This penalizes stale observations.
    """
    raw_ids = retrieve_raw(memory, question, k=k * 2)
    id_to_obs = {obs.note_id: obs for obs in observations}

    max_session = max((obs.session_idx for obs in observations), default=1)

    # Score each candidate: raw_rank_score (higher is better) + recency bonus.
    scored: list[tuple[str, float]] = []
    for rank, nid in enumerate(raw_ids):
        rank_score = 1.0 - (rank / len(raw_ids))  # 1.0 = best rank
        obs = id_to_obs.get(nid)
        recency = obs.session_idx / max_session if obs else 0.5
        combined = 0.6 * rank_score + 0.4 * recency
        scored.append((nid, combined))

    scored.sort(key=lambda x: x[1], reverse=True)
    return [nid for nid, _ in scored[:k]]


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------


def _find_gold_note_ids(
    qa: QAItem,
    observations: list[ObsNote],
) -> set[str]:
    """Find observation note IDs whose evidence matches the QA evidence."""
    gold: set[str] = set()
    qa_evidence = set(qa.evidence_ids)
    for obs in observations:
        if qa_evidence & set(obs.evidence_ids):
            gold.add(obs.note_id)
    return gold


def _recall_any(retrieved: list[str], gold_ids: set[str]) -> bool:
    return any(nid in gold_ids for nid in retrieved)


def _recall_fraction(retrieved: list[str], gold_ids: set[str]) -> float:
    if not gold_ids:
        return 0.0
    return len(set(retrieved) & gold_ids) / len(gold_ids)


def _mrr(retrieved: list[str], gold_ids: set[str]) -> float:
    for rank, nid in enumerate(retrieved, start=1):
        if nid in gold_ids:
            return 1.0 / rank
    return 0.0


def _stale_recall(retrieved: list[str], gold_ids: set[str], observations: list[ObsNote]) -> float:
    """Fraction of retrieved notes that are about same speaker+topic as gold
    but are from an older session (stale)."""
    id_to_obs = {obs.note_id: obs for obs in observations}
    if not gold_ids:
        return 0.0

    # Build set of (speaker, topic, session) for gold observations.
    gold_keys: set[tuple[str, str, int]] = set()
    for gid in gold_ids:
        obs = id_to_obs.get(gid)
        if obs:
            gold_keys.add((obs.speaker, obs.topic, obs.session_idx))

    stale_count = 0
    for nid in retrieved:
        obs = id_to_obs.get(nid)
        if obs is None:
            continue
        # Check if this retrieved note is about a same speaker+topic as gold
        # but from an older session.
        for g_speaker, g_topic, g_session in gold_keys:
            if obs.speaker == g_speaker and obs.topic == g_topic:
                if obs.session_idx < g_session:
                    stale_count += 1
                    break
                elif obs.session_idx > g_session:
                    # Retrieved a newer fact than the gold answer expects.
                    # Not counted as stale in the traditional sense.
                    pass
    return stale_count / len(retrieved) if retrieved else 0.0


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--limit-conversations", type=int, default=0)
    parser.add_argument("--limit-qas", type=int, default=0)
    args = parser.parse_args()

    conversations = load_locomo(args.data)
    if args.limit_conversations:
        conversations = conversations[: args.limit_conversations]

    raw_rows: list[dict[str, Any]] = []
    rec_rows: list[dict[str, Any]] = []
    total_obs = 0
    total_qas = 0

    for conv_idx, conv in enumerate(conversations):
        observations = extract_observations(conv)
        qas = extract_qas(conv, conv_idx)
        total_obs += len(observations)
        total_qas += len(qas)

        if not observations or not qas:
            continue

        memory = new_amem()
        ingest_observations(memory, observations)

        if args.limit_qas and len(qas) > args.limit_qas:
            qas = qas[: args.limit_qas]

        for qa in qas:
            gold_ids = _find_gold_note_ids(qa, observations)

            raw_ids = retrieve_raw(memory, qa.question, args.k)
            rec_ids = retrieve_recency_weighted(memory, qa.question, args.k, observations)

            base = {
                "conv_idx": conv_idx,
                "question": qa.question,
                "answer": qa.answer,
                "category": qa.category,
                "gold_ids": list(gold_ids),
            }

            raw_rows.append({
                **base,
                "retrieved": raw_ids,
                "recall_any": _recall_any(raw_ids, gold_ids),
                "recall_fraction": _recall_fraction(raw_ids, gold_ids),
                "mrr": _mrr(raw_ids, gold_ids),
                "stale_recall": _stale_recall(raw_ids, gold_ids, observations),
            })

            rec_rows.append({
                **base,
                "retrieved": rec_ids,
                "recall_any": _recall_any(rec_ids, gold_ids),
                "recall_fraction": _recall_fraction(rec_ids, gold_ids),
                "mrr": _mrr(rec_ids, gold_ids),
                "stale_recall": _stale_recall(rec_ids, gold_ids, observations),
            })

    report = {
        "dataset": str(args.data),
        "k": args.k,
        "conversations": len(conversations),
        "total_observations": total_obs,
        "total_qas": total_qas,
        "evaluated_qas": len(raw_rows),
        "methods": [
            {
                "method": "raw_amem",
                "summary": _summarize_rows(raw_rows),
                "by_category": _summarize_by_category(raw_rows),
            },
            {
                "method": "amem_recency_weighted",
                "summary": _summarize_rows(rec_rows),
                "by_category": _summarize_by_category(rec_rows),
            },
        ],
    }
    write_json(args.out, report)

    # Print quick summary.
    print(f"\nConversations: {len(conversations)}")
    print(f"Observations: {total_obs}")
    print(f"QA pairs evaluated: {len(raw_rows)}")
    print()
    for method in report["methods"]:
        s = method["summary"]
        print(f"{method['method']}:")
        print(f"  Recall@any={s['recall_any']:.4f}, Recall@frac={s['recall_fraction']:.4f}, "
              f"MRR={s['mrr']:.4f}, StaleRecall={s['stale_recall']:.4f}")
        print(f"  By category:")
        for cat, stats in sorted(method.get("by_category", {}).items()):
            print(f"    Cat {cat}: Recall@any={stats['recall_any']:.4f}, MRR={stats['mrr']:.4f}, "
                  f"Stale={stats['stale_recall']:.4f}")
        print()


def _summarize_rows(rows: list[dict[str, Any]]) -> dict[str, float]:
    if not rows:
        return {}
    return {
        "instances": len(rows),
        "recall_any": _mean([float(r["recall_any"]) for r in rows]),
        "recall_fraction": _mean([float(r["recall_fraction"]) for r in rows]),
        "mrr": _mean([float(r["mrr"]) for r in rows]),
        "stale_recall": _mean([float(r["stale_recall"]) for r in rows]),
    }


def _summarize_by_category(rows: list[dict[str, Any]]) -> dict[int, dict[str, float]]:
    grouped: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["category"]].append(row)
    return {cat: _summarize_rows(items) for cat, items in sorted(grouped.items())}


if __name__ == "__main__":
    main()
