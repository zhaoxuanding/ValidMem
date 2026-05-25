from __future__ import annotations

import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from evoforget.schema import Event, Query
from evoforget.stores import ValidityPropagationMemory


class ValidityPropagationMemoryTest(unittest.TestCase):
    def test_parent_update_invalidates_dependent_child_but_keeps_history(self) -> None:
        memory = ValidityPropagationMemory()
        memory.ingest(Event("e1", 1, "Alice", "city", "Paris", "upsert", "Alice lives in Paris."))
        memory.ingest(Event("e2", 2, "Alice", "nearest_airport", "CDG", "upsert", "Alice's nearest airport is CDG."))
        memory.ingest(Event("e3", 3, "Alice", "city", "Berlin", "upsert", "Alice moved to Berlin."))

        current = Query("q1", 4, "Alice", "nearest_airport", None, "What is Alice's current nearest airport?")
        historical = Query("q2", 4, "Alice", "nearest_airport", "CDG", "What was Alice's nearest airport at time 2?", "as_of", 2)

        self.assertIsNone(memory.answer(current))
        self.assertEqual(memory.answer(historical), "CDG")

    def test_base_revoke_invalidates_scoped_children(self) -> None:
        memory = ValidityPropagationMemory()
        memory.ingest(Event("e1", 1, "Alice", "phone@work", "555-0101", "upsert", "Alice's work phone is 555-0101."))
        memory.ingest(Event("e2", 2, "Alice", "phone@home", "555-0124", "upsert", "Alice's home phone is 555-0124."))
        memory.ingest(Event("e3", 3, "Alice", "phone", None, "revoke", "Forget all phone numbers for Alice."))

        work = Query("q1", 4, "Alice", "phone@work", None, "What is Alice's work phone now?")
        home = Query("q2", 4, "Alice", "phone@home", None, "What is Alice's home phone now?")
        old_work = Query("q3", 4, "Alice", "phone@work", "555-0101", "What was Alice's work phone at time 1?", "as_of", 1)

        self.assertIsNone(memory.answer(work))
        self.assertIsNone(memory.answer(home))
        self.assertEqual(memory.answer(old_work), "555-0101")

    def test_scoped_revoke_preserves_other_scopes(self) -> None:
        memory = ValidityPropagationMemory()
        memory.ingest(Event("e1", 1, "Alice", "phone@work", "555-0101", "upsert", "Alice's work phone is 555-0101."))
        memory.ingest(Event("e2", 2, "Alice", "phone@home", "555-0124", "upsert", "Alice's home phone is 555-0124."))
        memory.ingest(Event("e3", 3, "Alice", "phone@work", None, "revoke", "Forget Alice's work phone."))

        work = Query("q1", 4, "Alice", "phone@work", None, "What is Alice's work phone now?")
        home = Query("q2", 4, "Alice", "phone@home", "555-0124", "What is Alice's home phone now?")
        old_work = Query("q3", 4, "Alice", "phone@work", "555-0101", "What was Alice's work phone at time 1?", "as_of", 1)

        self.assertIsNone(memory.answer(work))
        self.assertEqual(memory.answer(home), "555-0124")
        self.assertEqual(memory.answer(old_work), "555-0101")

    def test_empty_dependency_edges_disable_derived_invalidation(self) -> None:
        memory = ValidityPropagationMemory(dependency_edges={})
        memory.ingest(Event("e1", 1, "Alice", "city", "Paris", "upsert", "Alice lives in Paris."))
        memory.ingest(Event("e2", 2, "Alice", "nearest_airport", "CDG", "upsert", "Alice's nearest airport is CDG."))
        memory.ingest(Event("e3", 3, "Alice", "city", "Berlin", "upsert", "Alice moved to Berlin."))

        current = Query("q1", 4, "Alice", "nearest_airport", "CDG", "What is Alice's current nearest airport?")

        self.assertEqual(memory.answer(current), "CDG")

    def test_disabling_base_revoke_keeps_scoped_children(self) -> None:
        memory = ValidityPropagationMemory(propagate_base_revoke=False)
        memory.ingest(Event("e1", 1, "Alice", "phone@work", "555-0101", "upsert", "Alice's work phone is 555-0101."))
        memory.ingest(Event("e2", 2, "Alice", "phone", None, "revoke", "Forget all phone numbers for Alice."))

        work = Query("q1", 3, "Alice", "phone@work", "555-0101", "What is Alice's work phone now?")

        self.assertEqual(memory.answer(work), "555-0101")


if __name__ == "__main__":
    unittest.main()
