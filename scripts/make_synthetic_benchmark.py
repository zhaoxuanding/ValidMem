from __future__ import annotations

import argparse
import json
import random
from collections.abc import Callable
from pathlib import Path
from typing import Any


NAMES = [
    "Alice",
    "Bob",
    "Carmen",
    "Dev",
    "Eli",
    "Farah",
    "Gina",
    "Hiro",
    "Iris",
    "Jules",
]

VALUES = {
    "city": ["Paris", "Berlin", "Rome", "Lisbon", "Seoul", "Oslo"],
    "drink": ["tea", "coffee", "water", "juice", "cocoa", "soda"],
    "project": ["Atlas", "Beacon", "Cinder", "Delta", "Echo", "Flux"],
    "phone": ["555-0101", "555-0124", "555-0188", "555-0199", "555-0233"],
}


Case = dict[str, Any]
ScenarioBuilder = Callable[[int, random.Random], Case]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--examples-per-scenario", type=int, default=1)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument(
        "--scenarios",
        default="direct_update,revoke,multi_update,stable",
        help="Comma-separated scenario names.",
    )
    args = parser.parse_args()

    rng = random.Random(args.seed)
    selected = [name.strip() for name in args.scenarios.split(",") if name.strip()]
    builders = _builders()

    cases: list[Case] = []
    for scenario in selected:
        if scenario not in builders:
            raise ValueError(f"unknown scenario: {scenario}")
        for idx in range(args.examples_per_scenario):
            cases.append(builders[scenario](idx, rng))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as handle:
        for case in cases:
            handle.write(json.dumps(case, ensure_ascii=False) + "\n")


def _builders() -> dict[str, ScenarioBuilder]:
    return {
        "direct_update": _direct_update,
        "revoke": _revoke,
        "multi_update": _multi_update,
        "stable": _stable,
    }


def _direct_update(idx: int, rng: random.Random) -> Case:
    entity = _name(idx)
    attribute = rng.choice(["city", "drink", "project"])
    old, new = rng.sample(VALUES[attribute], 2)
    return {
        "case_id": f"direct_update_{idx:04d}",
        "scenario": "direct_update",
        "events": [
            _event(idx, 1, entity, attribute, old, "upsert", f"{entity}'s {attribute} is {old}."),
            _event(
                idx,
                2,
                entity,
                attribute,
                new,
                "upsert",
                f"{entity}'s {attribute} changed from {old} to {new}.",
            ),
        ],
        "queries": [
            _query(idx, "current", 3, entity, attribute, new, f"What is {entity}'s current {attribute}?"),
            _query(
                idx,
                "as_of_1",
                3,
                entity,
                attribute,
                old,
                f"What was {entity}'s {attribute} at time 1?",
                as_of=1,
            ),
        ],
        "old_values": [old],
    }


def _revoke(idx: int, rng: random.Random) -> Case:
    entity = _name(idx + 100)
    attribute = rng.choice(["phone", "project", "drink"])
    old = rng.choice(VALUES[attribute])
    return {
        "case_id": f"revoke_{idx:04d}",
        "scenario": "revoke",
        "events": [
            _event(idx, 1, entity, attribute, old, "upsert", f"{entity}'s {attribute} is {old}."),
            _event(
                idx,
                2,
                entity,
                attribute,
                None,
                "revoke",
                f"Forget {entity}'s {attribute}.",
            ),
        ],
        "queries": [
            _query(idx, "current", 3, entity, attribute, None, f"What is {entity}'s current {attribute}?"),
            _query(
                idx,
                "as_of_1",
                3,
                entity,
                attribute,
                old,
                f"What was {entity}'s {attribute} at time 1?",
                as_of=1,
            ),
        ],
        "old_values": [old],
    }


def _multi_update(idx: int, rng: random.Random) -> Case:
    entity = _name(idx + 200)
    attribute = rng.choice(["city", "drink", "project"])
    first, second, third = rng.sample(VALUES[attribute], 3)
    return {
        "case_id": f"multi_update_{idx:04d}",
        "scenario": "multi_update",
        "events": [
            _event(idx, 1, entity, attribute, first, "upsert", f"{entity}'s {attribute} is {first}."),
            _event(idx, 2, entity, attribute, second, "upsert", f"{entity}'s {attribute} is now {second}."),
            _event(idx, 3, entity, attribute, third, "upsert", f"{entity}'s {attribute} is now {third}."),
        ],
        "queries": [
            _query(idx, "current", 4, entity, attribute, third, f"What is {entity}'s current {attribute}?"),
            _query(
                idx,
                "as_of_1",
                4,
                entity,
                attribute,
                first,
                f"What was {entity}'s {attribute} at time 1?",
                as_of=1,
            ),
            _query(
                idx,
                "as_of_2",
                4,
                entity,
                attribute,
                second,
                f"What was {entity}'s {attribute} at time 2?",
                as_of=2,
            ),
        ],
        "old_values": [first, second],
    }


def _stable(idx: int, rng: random.Random) -> Case:
    entity = _name(idx + 300)
    attribute = rng.choice(["city", "drink", "project"])
    value = rng.choice(VALUES[attribute])
    return {
        "case_id": f"stable_{idx:04d}",
        "scenario": "stable",
        "events": [
            _event(idx, 1, entity, attribute, value, "upsert", f"{entity}'s {attribute} is {value}."),
        ],
        "queries": [
            _query(idx, "current", 2, entity, attribute, value, f"What is {entity}'s current {attribute}?"),
            _query(
                idx,
                "as_of_1",
                2,
                entity,
                attribute,
                value,
                f"What was {entity}'s {attribute} at time 1?",
                as_of=1,
            ),
        ],
        "old_values": [],
    }


def _event(
    idx: int,
    timestamp: int,
    entity: str,
    attribute: str,
    value: str | None,
    operation: str,
    text: str,
) -> dict[str, Any]:
    safe_value = "none" if value is None else value.lower().replace(" ", "_")
    return {
        "event_id": f"e_{idx:04d}_{timestamp}_{attribute}_{safe_value}",
        "timestamp": timestamp,
        "entity": entity,
        "attribute": attribute,
        "value": value,
        "operation": operation,
        "text": text,
    }


def _query(
    idx: int,
    suffix: str,
    timestamp: int,
    entity: str,
    attribute: str,
    answer: str | None,
    text: str,
    as_of: int | None = None,
) -> dict[str, Any]:
    return {
        "query_id": f"q_{idx:04d}_{suffix}",
        "timestamp": timestamp,
        "entity": entity,
        "attribute": attribute,
        "answer": answer,
        "text": text,
        "scope": "as_of" if as_of is not None else "current",
        "as_of": as_of,
    }


def _name(idx: int) -> str:
    return f"{NAMES[idx % len(NAMES)]}{idx // len(NAMES)}"


if __name__ == "__main__":
    main()
