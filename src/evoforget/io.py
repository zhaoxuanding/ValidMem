from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .schema import Event, Query


def load_cases(path: Path) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                cases.append(json.loads(line))
    return cases


def parse_events(raw_events: list[dict[str, Any]]) -> list[Event]:
    return [Event(**event) for event in raw_events]


def parse_queries(raw_queries: list[dict[str, Any]]) -> list[Query]:
    return [Query(**query) for query in raw_queries]


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

