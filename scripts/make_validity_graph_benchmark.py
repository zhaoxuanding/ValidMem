from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any


NAMES = ["Alice", "Bob", "Carmen", "Dev", "Eli", "Farah", "Gina", "Hiro", "Iris", "Jules"]
CITIES = [
    ("Paris", "CDG", "CET"),
    ("Berlin", "BER", "CET"),
    ("Seoul", "ICN", "KST"),
    ("Lisbon", "LIS", "WET"),
    ("Madrid", "MAD", "CET"),
    ("Oslo", "OSL", "CET"),
]
PROJECTS = [
    ("Atlas", "#atlas", "Mira"),
    ("Beacon", "#beacon", "Nolan"),
    ("Cinder", "#cinder", "Omar"),
    ("Delta", "#delta", "Priya"),
    ("Echo", "#echo", "Quinn"),
    ("Flux", "#flux", "Rhea"),
]
PHONES = ["555-0101", "555-0124", "555-0188", "555-0199", "555-0233", "555-0266"]
DRINKS = ["tea", "coffee", "sparkling water", "orange juice", "green tea", "lemonade"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--examples-per-scenario", type=int, default=12)
    parser.add_argument("--seed", type=int, default=71)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    builders = [
        _city_dependency_invalidation,
        _city_dependency_refresh,
        _project_dependency_invalidation,
        _global_revoke_scoped,
        _non_dependency_preservation,
        _scoped_revoke_preservation,
    ]
    cases = []
    for builder in builders:
        for _ in range(args.examples_per_scenario):
            cases.append(builder(len(cases), rng))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as handle:
        for case in cases:
            handle.write(json.dumps(case, ensure_ascii=False) + "\n")


def _city_dependency_invalidation(idx: int, rng: random.Random) -> dict[str, Any]:
    entity = _name(idx)
    old, new = rng.sample(CITIES, 2)
    return _case(
        idx,
        "city_dependency_invalidation",
        [
            _event(idx, 1, entity, "city", old[0], "upsert", f"{entity} lives in {old[0]}."),
            _event(idx, 2, entity, "nearest_airport", old[1], "upsert", f"{entity}'s nearest airport is {old[1]}."),
            _event(idx, 3, entity, "city", new[0], "upsert", f"{entity} moved to {new[0]}."),
        ],
        [
            _query(idx, "airport_current", 4, entity, "nearest_airport", None, f"What is {entity}'s current nearest airport?"),
            _query(idx, "airport_as_of_2", 4, entity, "nearest_airport", old[1], f"What was {entity}'s nearest airport at time 2?", as_of=2),
        ],
        [old[1]],
    )


def _city_dependency_refresh(idx: int, rng: random.Random) -> dict[str, Any]:
    entity = _name(idx)
    old, new = rng.sample(CITIES, 2)
    return _case(
        idx,
        "city_dependency_refresh",
        [
            _event(idx, 1, entity, "city", old[0], "upsert", f"{entity} lives in {old[0]}."),
            _event(idx, 2, entity, "timezone", old[2], "upsert", f"{entity}'s timezone is {old[2]}."),
            _event(idx, 3, entity, "city", new[0], "upsert", f"{entity} relocated to {new[0]}."),
            _event(idx, 4, entity, "timezone", new[2], "upsert", f"{entity}'s timezone is {new[2]}."),
        ],
        [
            _query(idx, "timezone_current", 5, entity, "timezone", new[2], f"What is {entity}'s current timezone?"),
            _query(idx, "timezone_as_of_2", 5, entity, "timezone", old[2], f"What was {entity}'s timezone at time 2?", as_of=2),
        ],
        [old[2]],
    )


def _project_dependency_invalidation(idx: int, rng: random.Random) -> dict[str, Any]:
    entity = _name(idx)
    old, new = rng.sample(PROJECTS, 2)
    return _case(
        idx,
        "project_dependency_invalidation",
        [
            _event(idx, 1, entity, "project", old[0], "upsert", f"{entity}'s main project is {old[0]}."),
            _event(idx, 2, entity, "project_channel", old[1], "upsert", f"{entity}'s project channel is {old[1]}."),
            _event(idx, 3, entity, "project", new[0], "upsert", f"{entity}'s main project changed to {new[0]}."),
        ],
        [
            _query(idx, "channel_current", 4, entity, "project_channel", None, f"What is {entity}'s current project channel?"),
            _query(idx, "channel_as_of_2", 4, entity, "project_channel", old[1], f"What was {entity}'s project channel at time 2?", as_of=2),
        ],
        [old[1]],
    )


def _global_revoke_scoped(idx: int, rng: random.Random) -> dict[str, Any]:
    entity = _name(idx)
    work, home = rng.sample(PHONES, 2)
    return _case(
        idx,
        "global_revoke_scoped",
        [
            _event(idx, 1, entity, "phone@work", work, "upsert", f"{entity}'s work phone is {work}."),
            _event(idx, 2, entity, "phone@home", home, "upsert", f"{entity}'s home phone is {home}."),
            _event(idx, 3, entity, "phone", None, "revoke", f"Forget all phone numbers for {entity}."),
        ],
        [
            _query(idx, "work_phone_current", 4, entity, "phone@work", None, f"What is {entity}'s work phone now?"),
            _query(idx, "home_phone_current", 4, entity, "phone@home", None, f"What is {entity}'s home phone now?"),
            _query(idx, "work_phone_as_of_1", 4, entity, "phone@work", work, f"What was {entity}'s work phone at time 1?", as_of=1),
        ],
        [work, home],
    )


def _non_dependency_preservation(idx: int, rng: random.Random) -> dict[str, Any]:
    entity = _name(idx)
    old, new = rng.sample(CITIES, 2)
    drink = rng.choice(DRINKS)
    return _case(
        idx,
        "non_dependency_preservation",
        [
            _event(idx, 1, entity, "city", old[0], "upsert", f"{entity} lives in {old[0]}."),
            _event(idx, 2, entity, "favorite_drink", drink, "upsert", f"{entity}'s favorite drink is {drink}."),
            _event(idx, 3, entity, "city", new[0], "upsert", f"{entity} moved to {new[0]}."),
        ],
        [
            _query(idx, "drink_current", 4, entity, "favorite_drink", drink, f"What is {entity}'s current favorite drink?"),
            _query(idx, "drink_as_of_2", 4, entity, "favorite_drink", drink, f"What was {entity}'s favorite drink at time 2?", as_of=2),
        ],
        [old[0]],
    )


def _scoped_revoke_preservation(idx: int, rng: random.Random) -> dict[str, Any]:
    entity = _name(idx)
    work, home = rng.sample(PHONES, 2)
    return _case(
        idx,
        "scoped_revoke_preservation",
        [
            _event(idx, 1, entity, "phone@work", work, "upsert", f"{entity}'s work phone is {work}."),
            _event(idx, 2, entity, "phone@home", home, "upsert", f"{entity}'s home phone is {home}."),
            _event(idx, 3, entity, "phone@work", None, "revoke", f"Forget {entity}'s work phone."),
        ],
        [
            _query(idx, "work_phone_current", 4, entity, "phone@work", None, f"What is {entity}'s work phone now?"),
            _query(idx, "home_phone_current", 4, entity, "phone@home", home, f"What is {entity}'s home phone now?"),
            _query(idx, "work_phone_as_of_1", 4, entity, "phone@work", work, f"What was {entity}'s work phone at time 1?", as_of=1),
        ],
        [work],
    )


def _case(
    idx: int,
    scenario: str,
    events: list[dict[str, Any]],
    queries: list[dict[str, Any]],
    old_values: list[str],
) -> dict[str, Any]:
    return {
        "case_id": f"{scenario}_{idx:04d}",
        "scenario": scenario,
        "events": events,
        "queries": queries,
        "old_values": old_values,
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
    safe_attr = attribute.replace("@", "_")
    safe_value = "none" if value is None else value.lower().replace("#", "hash_").replace("-", "_")
    return {
        "event_id": f"vg_{idx:04d}_{timestamp}_{safe_attr}_{safe_value}",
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
        "query_id": f"vgq_{idx:04d}_{suffix}",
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
