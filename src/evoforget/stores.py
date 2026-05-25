from __future__ import annotations

from collections.abc import Iterable

from .schema import Event, MemoryRecord, Query


class AppendOnlyMemory:
    name = "append_only"

    def __init__(self) -> None:
        self.records: list[MemoryRecord] = []

    def ingest(self, event: Event) -> None:
        self.records.append(_record_from_event(event))

    def answer(self, query: Query) -> str | None:
        for record in self.records:
            if _matches(record, query) and record.operation == "upsert":
                return record.value
        return None

    def stats(self) -> dict[str, int]:
        return {
            "active_memories": len(self.records),
            "total_memories": len(self.records),
        }


class LatestOnlyMemory:
    name = "latest_only"

    def __init__(self) -> None:
        self.records: dict[tuple[str, str], MemoryRecord] = {}
        self.total = 0

    def ingest(self, event: Event) -> None:
        self.total += 1
        if event.operation == "noop":
            return
        key = (event.entity, event.attribute)
        if event.operation == "revoke":
            self.records.pop(key, None)
            return
        self.records[key] = _record_from_event(event)

    def answer(self, query: Query) -> str | None:
        record = self.records.get((query.entity, query.attribute))
        if record is None:
            return None
        return record.value

    def stats(self) -> dict[str, int]:
        return {
            "active_memories": len(self.records),
            "total_memories": self.total,
        }


class VersionedMemory:
    name = "versioned"

    def __init__(self) -> None:
        self.records: list[MemoryRecord] = []

    def ingest(self, event: Event) -> None:
        new_record = _record_from_event(event)
        if event.operation == "noop":
            new_record.active = False
            self.records.append(new_record)
            return
        for record in self._matching_records(new_record):
            if record.active:
                record.active = False
                record.superseded_by = new_record.memory_id
        if event.operation == "upsert":
            self.records.append(new_record)
        else:
            new_record.active = False
            self.records.append(new_record)

    def answer(self, query: Query) -> str | None:
        if query.scope == "as_of":
            return self._answer_as_of(query)

        candidates = [
            record
            for record in self.records
            if record.active and _matches(record, query) and record.operation == "upsert"
        ]
        if not candidates:
            return None
        return max(candidates, key=lambda record: record.timestamp).value

    def stats(self) -> dict[str, int]:
        return {
            "active_memories": sum(1 for record in self.records if record.active),
            "total_memories": len(self.records),
        }

    def _matching_records(self, new_record: MemoryRecord) -> Iterable[MemoryRecord]:
        for record in self.records:
            if (
                record.entity == new_record.entity
                and record.attribute == new_record.attribute
            ):
                yield record

    def _answer_as_of(self, query: Query) -> str | None:
        if query.as_of is None:
            return None
        candidates = [
            record
            for record in self.records
            if _matches(record, query) and record.timestamp <= query.as_of
            and record.operation != "noop"
        ]
        if not candidates:
            return None
        latest = max(candidates, key=lambda record: record.timestamp)
        if latest.operation == "revoke":
            return None
        return latest.value


class ValidityPropagationMemory(VersionedMemory):
    """Versioned memory with typed cross-key invalidation edges.

    VVM only supersedes records with the same state key. This variant adds a
    small dependency graph: when a parent state changes, active child states
    that were derived from the old parent become inactive unless they are
    re-established later.
    """

    name = "validity_propagation"

    def __init__(
        self,
        dependency_edges: dict[str, set[str]] | None = None,
        propagate_base_revoke: bool = True,
    ) -> None:
        super().__init__()
        self.dependency_edges = default_dependency_edges() if dependency_edges is None else dependency_edges
        self.propagate_base_revoke = propagate_base_revoke

    def ingest(self, event: Event) -> None:
        super().ingest(event)
        if event.operation == "noop":
            return
        for record in self.records:
            if (
                record.active
                and record.entity == event.entity
                and record.timestamp < event.timestamp
                and self._depends_on(record.attribute, event.attribute, event.operation)
            ):
                record.active = False
                record.superseded_by = event.event_id

    def _depends_on(self, child_attribute: str, parent_attribute: str, operation: str) -> bool:
        parent_base = _base_attribute(parent_attribute)
        child_base = _base_attribute(child_attribute)
        if parent_base == child_attribute:
            return False
        if child_attribute in self.dependency_edges.get(parent_base, set()):
            return True
        if (
            self.propagate_base_revoke
            and operation == "revoke"
            and parent_attribute == parent_base
            and child_attribute != parent_attribute
            and child_base == parent_base
        ):
            return True
        return False


class BroadInvalidationMemory(VersionedMemory):
    """Naive diagnostic baseline that over-forgets across all same-entity keys.

    This is intentionally stronger than plain same-key recency on dependency
    cases, but it should fail preservation cases where unrelated state must
    remain active. It is useful for checking whether typed edges are needed.
    """

    name = "broad_invalidation"

    def ingest(self, event: Event) -> None:
        super().ingest(event)
        if event.operation == "noop":
            return
        for record in self.records:
            if (
                record.active
                and record.entity == event.entity
                and record.attribute != event.attribute
                and record.timestamp < event.timestamp
            ):
                record.active = False
                record.superseded_by = event.event_id


def default_dependency_edges() -> dict[str, set[str]]:
    return {
        "city": {"nearest_airport", "timezone"},
        "project": {"project_channel", "project_manager"},
    }


def _record_from_event(event: Event) -> MemoryRecord:
    return MemoryRecord(
        memory_id=event.event_id,
        timestamp=event.timestamp,
        entity=event.entity,
        attribute=event.attribute,
        value=event.value,
        operation=event.operation,
        evidence=event.text,
    )


def _matches(record: MemoryRecord, query: Query) -> bool:
    return record.entity == query.entity and record.attribute == query.attribute


def _base_attribute(attribute: str) -> str:
    return attribute.split("@", 1)[0]
