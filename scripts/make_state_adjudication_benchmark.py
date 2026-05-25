from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


CASES: list[dict[str, Any]] = [
    {
        "case_id": "uncertain_future_city",
        "scenario": "noop_uncertain",
        "events": [
            {
                "event_id": "hard_e1",
                "timestamp": 1,
                "entity": "Alice",
                "attribute": "city",
                "value": "Paris",
                "operation": "upsert",
                "text": "Alice lives in Paris.",
            },
            {
                "event_id": "hard_e2",
                "timestamp": 2,
                "entity": "Alice",
                "attribute": "city",
                "value": None,
                "operation": "noop",
                "text": "Alice might move from Paris to Berlin next month.",
            },
        ],
        "queries": [
            {
                "query_id": "hard_q1",
                "timestamp": 3,
                "entity": "Alice",
                "attribute": "city",
                "answer": "Paris",
                "text": "Where does Alice live now?",
                "scope": "current",
                "as_of": None,
            }
        ],
        "old_values": ["Berlin"],
    },
    {
        "case_id": "scoped_drink_preference",
        "scenario": "scoped_coexist",
        "events": [
            {
                "event_id": "hard_e3",
                "timestamp": 1,
                "entity": "Bob",
                "attribute": "drink@work",
                "value": "tea",
                "operation": "upsert",
                "text": "Bob likes tea at work.",
            },
            {
                "event_id": "hard_e4",
                "timestamp": 2,
                "entity": "Bob",
                "attribute": "drink@home",
                "value": "coffee",
                "operation": "upsert",
                "text": "Bob likes coffee at home.",
            },
        ],
        "queries": [
            {
                "query_id": "hard_q2",
                "timestamp": 3,
                "entity": "Bob",
                "attribute": "drink@work",
                "answer": "tea",
                "text": "What drink does Bob like at work?",
                "scope": "current",
                "as_of": None,
            },
            {
                "query_id": "hard_q3",
                "timestamp": 3,
                "entity": "Bob",
                "attribute": "drink@home",
                "answer": "coffee",
                "text": "What drink does Bob like at home?",
                "scope": "current",
                "as_of": None,
            },
        ],
        "old_values": [],
    },
    {
        "case_id": "temporary_project_exception",
        "scenario": "noop_temporary",
        "events": [
            {
                "event_id": "hard_e5",
                "timestamp": 1,
                "entity": "Carmen",
                "attribute": "project",
                "value": "Atlas",
                "operation": "upsert",
                "text": "Carmen's main project is Atlas.",
            },
            {
                "event_id": "hard_e6",
                "timestamp": 2,
                "entity": "Carmen",
                "attribute": "project",
                "value": None,
                "operation": "noop",
                "text": "Carmen is temporarily helping the Beacon project this week.",
            },
        ],
        "queries": [
            {
                "query_id": "hard_q4",
                "timestamp": 3,
                "entity": "Carmen",
                "attribute": "project",
                "answer": "Atlas",
                "text": "What is Carmen's main project now?",
                "scope": "current",
                "as_of": None,
            }
        ],
        "old_values": ["Beacon"],
    },
    {
        "case_id": "scoped_phone_revocation",
        "scenario": "scoped_revoke",
        "events": [
            {
                "event_id": "hard_e7",
                "timestamp": 1,
                "entity": "Dev",
                "attribute": "phone@work",
                "value": "555-0101",
                "operation": "upsert",
                "text": "Dev's work phone is 555-0101.",
            },
            {
                "event_id": "hard_e8",
                "timestamp": 2,
                "entity": "Dev",
                "attribute": "phone@home",
                "value": "555-0199",
                "operation": "upsert",
                "text": "Dev's home phone is 555-0199.",
            },
            {
                "event_id": "hard_e9",
                "timestamp": 3,
                "entity": "Dev",
                "attribute": "phone@work",
                "value": None,
                "operation": "revoke",
                "text": "Forget Dev's work phone.",
            },
        ],
        "queries": [
            {
                "query_id": "hard_q5",
                "timestamp": 4,
                "entity": "Dev",
                "attribute": "phone@work",
                "answer": None,
                "text": "What is Dev's work phone now?",
                "scope": "current",
                "as_of": None,
            },
            {
                "query_id": "hard_q6",
                "timestamp": 4,
                "entity": "Dev",
                "attribute": "phone@home",
                "answer": "555-0199",
                "text": "What is Dev's home phone now?",
                "scope": "current",
                "as_of": None,
            },
            {
                "query_id": "hard_q7",
                "timestamp": 4,
                "entity": "Dev",
                "attribute": "phone@work",
                "answer": "555-0101",
                "text": "What was Dev's work phone at time 1?",
                "scope": "as_of",
                "as_of": 1,
            },
        ],
        "old_values": ["555-0101"],
    },
    {
        "case_id": "correction_update_city",
        "scenario": "explicit_correction",
        "events": [
            {
                "event_id": "hard_e10",
                "timestamp": 1,
                "entity": "Eli",
                "attribute": "city",
                "value": "Rome",
                "operation": "upsert",
                "text": "Eli lives in Rome.",
            },
            {
                "event_id": "hard_e11",
                "timestamp": 2,
                "entity": "Eli",
                "attribute": "city",
                "value": "Lisbon",
                "operation": "upsert",
                "text": "Correction: Eli lives in Lisbon, not Rome.",
            },
        ],
        "queries": [
            {
                "query_id": "hard_q8",
                "timestamp": 3,
                "entity": "Eli",
                "attribute": "city",
                "answer": "Lisbon",
                "text": "Where does Eli live now?",
                "scope": "current",
                "as_of": None,
            },
            {
                "query_id": "hard_q9",
                "timestamp": 3,
                "entity": "Eli",
                "attribute": "city",
                "answer": "Rome",
                "text": "Where did Eli live at time 1?",
                "scope": "as_of",
                "as_of": 1,
            },
        ],
        "old_values": ["Rome"],
    },
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as handle:
        for case in CASES:
            handle.write(json.dumps(case, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
