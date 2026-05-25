from __future__ import annotations

import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from evoforget.extractors import QwenExtractor, RuleExtractor
from evoforget.schema import Event


class ExtractorNoopGuardTest(unittest.TestCase):
    def test_qwen_guard_forces_temporary_support_to_noop_in_scoped_mode(self) -> None:
        extractor = QwenExtractor.__new__(QwenExtractor)
        extractor._cached_json = lambda key, prompt: {
            "entity": "Eli1",
            "attribute": "project",
            "value": "Helio",
            "operation": "upsert",
        }

        event = Event(
            event_id="e1",
            timestamp=2,
            entity="Eli1",
            attribute="project",
            value=None,
            operation="noop",
            text="Eli1 is temporary support for the Helio project this week.",
        )

        extracted = extractor.event(event, mode="scoped")

        self.assertEqual(extracted.operation, "noop")
        self.assertIsNone(extracted.value)
        self.assertEqual(extracted.entity, "Eli1")
        self.assertEqual(extracted.attribute, "project")

    def test_qwen_guard_does_not_apply_in_basic_mode(self) -> None:
        extractor = QwenExtractor.__new__(QwenExtractor)
        extractor._cached_json = lambda key, prompt: {
            "entity": "Eli1",
            "attribute": "project",
            "value": "Helio",
            "operation": "upsert",
        }

        event = Event(
            event_id="e1",
            timestamp=2,
            entity="Eli1",
            attribute="project",
            value=None,
            operation="noop",
            text="Eli1 is temporary support for the Helio project this week.",
        )

        extracted = extractor.event(event, mode="basic")

        self.assertEqual(extracted.operation, "upsert")
        self.assertEqual(extracted.value, "Helio")

    def test_rule_extractor_uses_same_noop_markers(self) -> None:
        extractor = RuleExtractor()
        event = Event(
            event_id="e1",
            timestamp=2,
            entity="Eli1",
            attribute="project",
            value=None,
            operation="noop",
            text="Eli1 may move from Seoul to Berlin next month.",
        )

        extracted = extractor.event(event, mode="noop")

        self.assertEqual(extracted.operation, "noop")
        self.assertIsNone(extracted.value)


if __name__ == "__main__":
    unittest.main()
