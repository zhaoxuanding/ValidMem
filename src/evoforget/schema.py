from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


Operation = Literal["upsert", "revoke", "noop"]
QueryScope = Literal["current", "as_of"]


@dataclass(frozen=True)
class Event:
    event_id: str
    timestamp: int
    entity: str
    attribute: str
    value: str | None
    operation: Operation
    text: str


@dataclass(frozen=True)
class Query:
    query_id: str
    timestamp: int
    entity: str
    attribute: str
    answer: str | None
    text: str
    scope: QueryScope = "current"
    as_of: int | None = None


@dataclass
class MemoryRecord:
    memory_id: str
    timestamp: int
    entity: str
    attribute: str
    value: str | None
    operation: Operation
    evidence: str
    active: bool = True
    superseded_by: str | None = None
