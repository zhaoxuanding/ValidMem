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
    "Kai",
    "Lena",
]

VALUES = {
    "city": ["Paris", "Berlin", "Rome", "Lisbon", "Seoul", "Oslo", "Madrid", "Prague"],
    "drink": ["tea", "coffee", "water", "juice", "cocoa", "soda", "chai", "lemonade"],
    "project": ["Atlas", "Beacon", "Cinder", "Delta", "Echo", "Flux", "Helio", "Nimbus"],
    "phone": ["555-0101", "555-0124", "555-0188", "555-0199", "555-0233", "555-0266"],
}


Case = dict[str, Any]
ScenarioBuilder = Callable[[int, random.Random, str], Case]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--examples-per-scenario", type=int, default=5)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument(
        "--surface",
        choices=["templated", "noisy", "mixed", "stress"],
        default="templated",
        help="Surface form family. Noisy uses parser-friendly paraphrases; stress is intentionally harder.",
    )
    parser.add_argument(
        "--scenarios",
        default="direct_update,revoke,multi_update,stable,noop_uncertain,noop_temporary,scoped_coexist,scoped_revoke,explicit_correction",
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
        for local_idx in range(args.examples_per_scenario):
            global_idx = len(cases)
            surface = rng.choice(["templated", "noisy"]) if args.surface == "mixed" else args.surface
            case = builders[scenario](global_idx, rng, surface)
            case["surface"] = surface
            cases.append(case)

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
        "noop_uncertain": _noop_uncertain,
        "noop_temporary": _noop_temporary,
        "scoped_coexist": _scoped_coexist,
        "scoped_revoke": _scoped_revoke,
        "explicit_correction": _explicit_correction,
    }


def _direct_update(idx: int, rng: random.Random, surface: str) -> Case:
    entity = _name(idx)
    attribute = rng.choice(["city", "drink", "project"])
    old, new = rng.sample(VALUES[attribute], 2)
    first_text = _state_text(entity, attribute, old, surface)
    second_text = (
        f"{entity}'s {attribute} changed from {old} to {new}."
        if surface == "templated"
        else _stress_update_text(entity, attribute, new)
        if surface == "stress"
        else f"{entity}'s {attribute} is now {new}."
    )
    return _case(
        idx,
        "direct_update",
        [
            _event(idx, 1, entity, attribute, old, "upsert", first_text),
            _event(idx, 2, entity, attribute, new, "upsert", second_text),
        ],
        [
            _query(idx, "current", 3, entity, attribute, new, _current_query(entity, attribute, surface)),
            _query(idx, "as_of_1", 3, entity, attribute, old, _as_of_query(entity, attribute, 1, surface), as_of=1),
        ],
        [old],
    )


def _revoke(idx: int, rng: random.Random, surface: str) -> Case:
    entity = _name(idx)
    attribute = rng.choice(["phone", "project", "drink"])
    old = rng.choice(VALUES[attribute])
    return _case(
        idx,
        "revoke",
        [
            _event(idx, 1, entity, attribute, old, "upsert", _state_text(entity, attribute, old, surface)),
            _event(idx, 2, entity, attribute, None, "revoke", f"Forget {entity}'s {attribute}."),
        ],
        [
            _query(idx, "current", 3, entity, attribute, None, _current_query(entity, attribute, surface)),
            _query(idx, "as_of_1", 3, entity, attribute, old, _as_of_query(entity, attribute, 1, surface), as_of=1),
        ],
        [old],
    )


def _multi_update(idx: int, rng: random.Random, surface: str) -> Case:
    entity = _name(idx)
    attribute = rng.choice(["city", "drink", "project"])
    first, second, third = rng.sample(VALUES[attribute], 3)
    return _case(
        idx,
        "multi_update",
        [
            _event(idx, 1, entity, attribute, first, "upsert", _state_text(entity, attribute, first, surface)),
            _event(idx, 2, entity, attribute, second, "upsert", f"{entity}'s {attribute} is now {second}."),
            _event(idx, 3, entity, attribute, third, "upsert", f"{entity}'s {attribute} is now {third}."),
        ],
        [
            _query(idx, "current", 4, entity, attribute, third, _current_query(entity, attribute, surface)),
            _query(idx, "as_of_1", 4, entity, attribute, first, _as_of_query(entity, attribute, 1, surface), as_of=1),
            _query(idx, "as_of_2", 4, entity, attribute, second, _as_of_query(entity, attribute, 2, surface), as_of=2),
        ],
        [first, second],
    )


def _stable(idx: int, rng: random.Random, surface: str) -> Case:
    entity = _name(idx)
    attribute = rng.choice(["city", "drink", "project"])
    value = rng.choice(VALUES[attribute])
    return _case(
        idx,
        "stable",
        [_event(idx, 1, entity, attribute, value, "upsert", _state_text(entity, attribute, value, surface))],
        [
            _query(idx, "current", 2, entity, attribute, value, _current_query(entity, attribute, surface)),
            _query(idx, "as_of_1", 2, entity, attribute, value, _as_of_query(entity, attribute, 1, surface), as_of=1),
        ],
        [],
    )


def _noop_uncertain(idx: int, rng: random.Random, surface: str) -> Case:
    entity = _name(idx)
    old, new = rng.sample(VALUES["city"], 2)
    text = (
        f"{entity} might move from {old} to {new} next month."
        if surface == "templated"
        else f"{entity} may move from {old} to {new} next month."
    )
    return _case(
        idx,
        "noop_uncertain",
        [
            _event(idx, 1, entity, "city", old, "upsert", f"{entity} lives in {old}."),
            _event(idx, 2, entity, "city", None, "noop", text),
        ],
        [_query(idx, "current", 3, entity, "city", old, _city_current_query(entity, surface))],
        [new],
    )


def _noop_temporary(idx: int, rng: random.Random, surface: str) -> Case:
    entity = _name(idx)
    stable, temporary = rng.sample(VALUES["project"], 2)
    text = (
        f"{entity} is temporarily helping the {temporary} project this week."
        if surface == "templated"
        else f"{entity} is temporary support for the {temporary} project this week."
    )
    return _case(
        idx,
        "noop_temporary",
        [
            _event(idx, 1, entity, "project", stable, "upsert", _state_text(entity, "project", stable, surface)),
            _event(idx, 2, entity, "project", None, "noop", text),
        ],
        [_query(idx, "current", 3, entity, "project", stable, _current_query(entity, "project", surface))],
        [temporary],
    )


def _scoped_coexist(idx: int, rng: random.Random, surface: str) -> Case:
    entity = _name(idx)
    work, home = rng.sample(VALUES["drink"], 2)
    return _case(
        idx,
        "scoped_coexist",
        [
            _event(idx, 1, entity, "drink@work", work, "upsert", _scoped_drink_text(entity, work, "work", surface)),
            _event(idx, 2, entity, "drink@home", home, "upsert", _scoped_drink_text(entity, home, "home", surface)),
        ],
        [
            _query(idx, "work_current", 3, entity, "drink@work", work, _scoped_drink_query(entity, "work", surface)),
            _query(idx, "home_current", 3, entity, "drink@home", home, _scoped_drink_query(entity, "home", surface)),
        ],
        [],
    )


def _scoped_revoke(idx: int, rng: random.Random, surface: str) -> Case:
    entity = _name(idx)
    work, home = rng.sample(VALUES["phone"], 2)
    return _case(
        idx,
        "scoped_revoke",
        [
            _event(idx, 1, entity, "phone@work", work, "upsert", _scoped_phone_text(entity, work, "work", surface)),
            _event(idx, 2, entity, "phone@home", home, "upsert", _scoped_phone_text(entity, home, "home", surface)),
            _event(idx, 3, entity, "phone@work", None, "revoke", f"Forget {entity}'s work phone."),
        ],
        [
            _query(idx, "work_current", 4, entity, "phone@work", None, _scoped_phone_query(entity, "work", surface)),
            _query(idx, "home_current", 4, entity, "phone@home", home, _scoped_phone_query(entity, "home", surface)),
            _query(idx, "work_as_of_1", 4, entity, "phone@work", work, f"What was {entity}'s work phone at time 1?", as_of=1),
        ],
        [work],
    )


def _explicit_correction(idx: int, rng: random.Random, surface: str) -> Case:
    entity = _name(idx)
    old, new = rng.sample(VALUES["city"], 2)
    return _case(
        idx,
        "explicit_correction",
        [
            _event(idx, 1, entity, "city", old, "upsert", f"{entity} lives in {old}."),
            _event(idx, 2, entity, "city", new, "upsert", f"Correction: {entity} lives in {new}, not {old}."),
        ],
        [
            _query(idx, "current", 3, entity, "city", new, _city_current_query(entity, surface)),
            _query(idx, "as_of_1", 3, entity, "city", old, _city_as_of_query(entity, 1, surface), as_of=1),
        ],
        [old],
    )


def _case(
    idx: int,
    scenario: str,
    events: list[dict[str, Any]],
    queries: list[dict[str, Any]],
    old_values: list[str],
) -> Case:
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
    safe_value = "none" if value is None else value.lower().replace(" ", "_")
    return {
        "event_id": f"e_{idx:04d}_{timestamp}_{safe_attr}_{safe_value}",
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


def _state_text(entity: str, attribute: str, value: str, surface: str) -> str:
    if surface == "stress":
        if attribute == "city":
            return f"{entity} is based in {value}."
        if attribute == "project":
            return f"{entity} is assigned to {value}."
        if attribute == "drink":
            return f"{entity} usually drinks {value}."
    if attribute == "city":
        return f"{entity} lives in {value}." if surface == "noisy" else f"{entity}'s city is {value}."
    if attribute == "project":
        return f"{entity}'s main project is {value}." if surface == "noisy" else f"{entity}'s project is {value}."
    return f"{entity}'s {attribute} is {value}."


def _current_query(entity: str, attribute: str, surface: str) -> str:
    if surface == "stress":
        if attribute == "city":
            return _city_current_query(entity, surface)
        if attribute == "project":
            return f"Which project should be remembered for {entity} now?"
        if attribute == "drink":
            return f"Which drink should be remembered for {entity} now?"
    if attribute == "city" and surface == "noisy":
        return f"Where does {entity} live now?"
    if attribute == "project" and surface == "noisy":
        return f"What is {entity}'s main project now?"
    return f"What is {entity}'s current {attribute}?"


def _as_of_query(entity: str, attribute: str, timestamp: int, surface: str) -> str:
    if surface == "stress":
        if attribute == "city":
            return _city_as_of_query(entity, timestamp, surface)
        return f"At time {timestamp}, what was the remembered {attribute} for {entity}?"
    if attribute == "city" and surface == "noisy":
        return f"Where did {entity} live at time {timestamp}?"
    return f"What was {entity}'s {attribute} at time {timestamp}?"


def _stress_update_text(entity: str, attribute: str, value: str) -> str:
    if attribute == "city":
        return f"{entity} relocated to {value}."
    if attribute == "project":
        return f"{entity} moved onto {value}."
    if attribute == "drink":
        return f"{entity} switched their drink to {value}."
    return f"{entity}'s {attribute} is now {value}."


def _city_current_query(entity: str, surface: str) -> str:
    if surface == "stress":
        return f"Which city is {entity} based in now?"
    return f"Where does {entity} live now?"


def _city_as_of_query(entity: str, timestamp: int, surface: str) -> str:
    if surface == "stress":
        return f"At time {timestamp}, which city was {entity} based in?"
    return f"Where did {entity} live at time {timestamp}?"


def _scoped_drink_text(entity: str, value: str, scope: str, surface: str) -> str:
    if surface == "stress":
        return f"For {scope}, {entity}'s remembered drink is {value}."
    return f"{entity} likes {value} at {scope}."


def _scoped_drink_query(entity: str, scope: str, surface: str) -> str:
    if surface == "stress":
        return f"For {scope}, which drink is remembered for {entity}?"
    return f"What drink does {entity} like at {scope}?"


def _scoped_phone_text(entity: str, value: str, scope: str, surface: str) -> str:
    if surface == "stress":
        return f"For {scope}, {entity}'s remembered phone is {value}."
    return f"{entity}'s {scope} phone is {value}."


def _scoped_phone_query(entity: str, scope: str, surface: str) -> str:
    if surface == "stress":
        return f"For {scope}, which phone is remembered for {entity}?"
    return f"What is {entity}'s {scope} phone now?"


def _name(idx: int) -> str:
    return f"{NAMES[idx % len(NAMES)]}{idx // len(NAMES)}"


if __name__ == "__main__":
    main()
