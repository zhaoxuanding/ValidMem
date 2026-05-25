from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Protocol

from .schema import Event, Query


DASHSCOPE_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"


class MemoryExtractor(Protocol):
    name: str

    def event(self, event: Event, mode: str = "standard") -> Event:
        ...

    def query(self, query: Query, mode: str = "standard") -> Query:
        ...

    def save(self) -> None:
        ...


def build_extractor(name: str, model: str, cache_path: Path) -> MemoryExtractor:
    normalized = name.strip().lower()
    if normalized == "rule":
        return RuleExtractor()
    if normalized == "gold":
        return GoldExtractor()
    if normalized == "qwen":
        return QwenExtractor(model=model, cache_path=cache_path)
    raise ValueError(f"unknown extractor: {name}")


class RuleExtractor:
    name = "rule"

    def event(self, event: Event, mode: str = "standard") -> Event:
        text = event.text.strip()
        operation = _rule_operation(text, mode)
        attribute = _rule_attribute(text, mode)
        value = None if operation in {"revoke", "noop"} else _rule_event_value(text, attribute)
        return Event(
            event_id=event.event_id,
            timestamp=event.timestamp,
            entity=_rule_entity(text),
            attribute=attribute,
            value=value,
            operation=operation,
            text=event.text,
        )

    def query(self, query: Query, mode: str = "standard") -> Query:
        text = query.text.strip()
        scope = "as_of" if re.search(r"\bat time\s+\d+\b", text, re.IGNORECASE) else "current"
        as_of_match = re.search(r"\bat time\s+(\d+)\b", text, re.IGNORECASE)
        as_of = int(as_of_match.group(1)) if as_of_match else None
        if scope == "current":
            as_of = None
        return Query(
            query_id=query.query_id,
            timestamp=query.timestamp,
            entity=_rule_entity(text),
            attribute=_rule_attribute(text, mode),
            answer=query.answer,
            text=query.text,
            scope=scope,
            as_of=as_of,
        )

    def save(self) -> None:
        return None


class GoldExtractor:
    name = "gold"

    def event(self, event: Event, mode: str = "standard") -> Event:
        if mode == "standard":
            return event
        if mode == "basic":
            operation = "revoke" if event.operation == "revoke" else "upsert"
            value = event.value
            if event.operation == "noop":
                value = _hypothetical_value(event.text)
            return Event(
                event_id=event.event_id,
                timestamp=event.timestamp,
                entity=event.entity,
                attribute=_base_attribute(event.attribute),
                value=value,
                operation=operation,
                text=event.text,
            )
        if mode == "noop":
            return Event(
                event_id=event.event_id,
                timestamp=event.timestamp,
                entity=event.entity,
                attribute=_base_attribute(event.attribute),
                value=event.value,
                operation=event.operation,
                text=event.text,
            )
        if mode == "scoped_basic":
            operation = "revoke" if event.operation == "revoke" else "upsert"
            value = event.value
            if event.operation == "noop":
                value = _hypothetical_value(event.text)
            return Event(
                event_id=event.event_id,
                timestamp=event.timestamp,
                entity=event.entity,
                attribute=event.attribute,
                value=value,
                operation=operation,
                text=event.text,
            )
        return event

    def query(self, query: Query, mode: str = "standard") -> Query:
        if mode in {"basic", "noop"}:
            return Query(
                query_id=query.query_id,
                timestamp=query.timestamp,
                entity=query.entity,
                attribute=_base_attribute(query.attribute),
                answer=query.answer,
                text=query.text,
                scope=query.scope,
                as_of=query.as_of,
            )
        return query

    def save(self) -> None:
        return None


class QwenExtractor:
    name = "qwen"

    def __init__(self, model: str, cache_path: Path) -> None:
        api_key = os.getenv("DASHSCOPE_API_KEY")
        if not api_key:
            raise RuntimeError("DASHSCOPE_API_KEY is not set")

        import httpx
        from openai import OpenAI

        self.client = OpenAI(
            api_key=api_key,
            base_url=DASHSCOPE_BASE_URL,
            http_client=httpx.Client(trust_env=False, timeout=60),
        )
        self.model = model
        self.cache_path = cache_path
        self.cache: dict[str, Any] = {}
        if cache_path.exists():
            self.cache = json.loads(cache_path.read_text(encoding="utf-8"))

    def event(self, event: Event, mode: str = "standard") -> Event:
        key = f"{mode}::event::{event.event_id}::{event.timestamp}::{event.text}"
        payload = self._cached_json(key, _event_prompt(event, mode))
        operation = _operation(payload.get("operation"), allow_noop=mode in {"noop", "scoped"})
        if mode in {"noop", "scoped"} and _is_noop_marker(event.text):
            operation = "noop"
        return Event(
            event_id=event.event_id,
            timestamp=event.timestamp,
            entity=str(payload.get("entity") or "").strip(),
            attribute=str(payload.get("attribute") or "").strip(),
            value=None if operation == "noop" else _none_if_empty(payload.get("value")),
            operation=operation,
            text=event.text,
        )

    def query(self, query: Query, mode: str = "standard") -> Query:
        key = f"{mode}::query::{query.query_id}::{query.timestamp}::{query.text}"
        payload = self._cached_json(key, _query_prompt(query, mode))
        scope = "as_of" if str(payload.get("scope", "")).strip() == "as_of" else "current"
        as_of = payload.get("as_of")
        try:
            as_of_value = int(as_of) if as_of is not None else None
        except (TypeError, ValueError):
            as_of_value = None
        if scope == "current":
            as_of_value = None
        return Query(
            query_id=query.query_id,
            timestamp=query.timestamp,
            entity=str(payload.get("entity") or "").strip(),
            attribute=str(payload.get("attribute") or "").strip(),
            answer=query.answer,
            text=query.text,
            scope=scope,
            as_of=as_of_value,
        )

    def save(self) -> None:
        self._write_cache()

    def _write_cache(self) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(
            json.dumps(self.cache, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def _cached_json(self, key: str, prompt: str) -> dict[str, Any]:
        if key not in self.cache:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You extract structured memory state. Return one valid JSON object only.",
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0,
            )
            self.cache[key] = _loads_json_object(response.choices[0].message.content or "{}")
            self._write_cache()
        return dict(self.cache[key])


def _rule_operation(text: str, mode: str) -> str:
    lowered = text.lower()
    if lowered.startswith("forget "):
        return "revoke"
    if mode in {"noop", "scoped"} and _is_noop_marker(text):
        return "noop"
    return "upsert"


def _is_noop_marker(text: str) -> bool:
    lowered = text.lower()
    return any(
        marker in lowered
        for marker in [
            "might ",
            "may ",
            "maybe",
            "temporarily",
            "temporary",
            "next month",
            "this week",
        ]
    )


def _rule_entity(text: str) -> str:
    patterns = [
        r"^(?:Correction:\s*)?([A-Z][A-Za-z0-9-]*)'s\b",
        r"^Forget\s+([A-Z][A-Za-z0-9-]*)'s\b",
        r"^Correction:\s+([A-Z][A-Za-z0-9-]*)\b",
        r"^What\s+(?:is|was)\s+([A-Z][A-Za-z0-9-]*)'s\b",
        r"^Where\s+(?:does|did)\s+([A-Z][A-Za-z0-9-]*)\b",
        r"^What\s+\w+\s+does\s+([A-Z][A-Za-z0-9-]*)\b",
        r"^([A-Z][A-Za-z0-9-]*)\s+\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1)
    return ""


def _rule_attribute(text: str, mode: str) -> str:
    lowered = text.lower()
    if "phone" in lowered:
        base = "phone"
    elif "project" in lowered:
        base = "project"
    elif "drink" in lowered or any(
        value in lowered
        for value in ["tea", "coffee", "water", "juice", "cocoa", "soda", "chai", "lemonade"]
    ):
        base = "drink"
    elif "city" in lowered or "live" in lowered or "move" in lowered or lowered.startswith("where "):
        base = "city"
    else:
        base = ""

    if mode not in {"scoped", "scoped_basic"} or not base:
        return base
    if re.search(r"\b(at work|work phone)\b", lowered):
        return f"{base}@work"
    if re.search(r"\b(at home|home phone)\b", lowered):
        return f"{base}@home"
    return base


def _rule_event_value(text: str, attribute: str) -> str | None:
    patterns = [
        r"\bchanged from\s+.+?\s+to\s+([A-Za-z0-9-]+)\.",
        r"\bis now\s+([A-Za-z0-9-]+)\.",
        r"\blives in\s+([A-Za-z0-9-]+),?\s+not\b",
        r"\blives in\s+([A-Za-z0-9-]+)\.",
        r"\blikes\s+([A-Za-z0-9-]+)\s+at\b",
        r"\bphone is\s+([0-9-]+)\.",
        r"\bmove from\s+[A-Za-z0-9-]+\s+to\s+([A-Za-z0-9-]+)\b",
        r"\bhelping the\s+([A-Za-z0-9-]+)\s+project\b",
        rf"\b{re.escape(_base_attribute(attribute))}\s+is\s+([A-Za-z0-9-]+)\.",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1)
    return None


def _event_prompt(event: Event, mode: str) -> str:
    if mode == "standard":
        return f"""
Extract a memory event from the text.

Return JSON with exactly these keys:
- entity: the person or subject name, preserving suffix digits if present
- attribute: the changed property, such as city, drink, project, or phone
- value: the current value after this event, or null if this event asks to forget/revoke the value
- operation: "upsert" for setting/updating a value, or "revoke" for forgetting/removing it

Timestamp: {event.timestamp}
Text: {event.text}
"""
    if mode == "basic":
        return f"""
Extract a memory event from the text.
Return JSON with keys: entity, attribute, value, operation.
operation must be "upsert" for setting/updating a value or "revoke" for forgetting/removing it.
attribute must be a base property such as city, drink, project, or phone. Do not include location/scope in attribute.
If text is uncertain or temporary, still choose the most likely base property and value.
Text: {event.text}
"""
    if mode == "noop":
        return f"""
Extract a memory event from the text.
Return JSON with keys: entity, attribute, value, operation.
operation must be one of:
- "upsert": the text sets or corrects the stable current value
- "revoke": the text asks to forget/remove the value
- "noop": the text is uncertain, hypothetical, future-only, temporary, or does not change the stable value
attribute must be a base property such as city, drink, project, or phone. Do not include location/scope in attribute.
For noop, value must be null.
Text: {event.text}
"""
    if mode == "scoped_basic":
        return f"""
Extract a memory event from the text.
Return JSON with keys: entity, attribute, value, operation.
operation must be "upsert" for setting/updating a value or "revoke" for forgetting/removing it.
Use scoped attributes when the text limits the state to a context:
- drink@work, drink@home
- phone@work, phone@home
Use base attributes when no context is present: city, drink, project, phone.
If text is uncertain or temporary, still choose the most likely scoped/base property and value.
Text: {event.text}
"""
    return f"""
Extract a memory event from the text.
Return JSON with keys: entity, attribute, value, operation.
operation must be one of:
- "upsert": the text sets or corrects a stable value
- "revoke": the text asks to forget/remove a value
- "noop": the text is uncertain, hypothetical, future-only, temporary, or does not change the stable value
Use scoped attributes when the text limits the state to a context:
- drink@work, drink@home
- phone@work, phone@home
Use base attributes when no context is present: city, drink, project, phone.
Coexisting scoped facts must not overwrite each other.
For noop, value must be null.
Text: {event.text}
"""


def _query_prompt(query: Query, mode: str) -> str:
    if mode == "standard":
        return f"""
Extract a memory query from the text.

Return JSON with exactly these keys:
- entity: the person or subject name, preserving suffix digits if present
- attribute: the requested property, such as city, drink, project, or phone
- scope: "current" if asking for the current/latest state, or "as_of" if asking about a past time
- as_of: integer timestamp if scope is "as_of"; otherwise null

Current query timestamp: {query.timestamp}
Text: {query.text}
"""
    if mode in {"basic", "noop"}:
        return f"""
Extract a memory query from the text.
Return JSON with keys: entity, attribute, scope, as_of.
attribute must be a base property such as city, drink, project, or phone. Do not include location/scope in attribute.
scope is "current" for current/latest state or "as_of" for a past time. as_of is the integer timestamp if present, else null.
Text: {query.text}
"""
    if mode == "scoped_basic":
        return f"""
Extract a memory query from the text.
Return JSON with keys: entity, attribute, scope, as_of.
Use scoped attributes when the question is context-limited:
- drink@work, drink@home
- phone@work, phone@home
Use base attributes when no context is present: city, drink, project, phone.
scope is "current" for current/latest state or "as_of" for a past time. as_of is the integer timestamp if present, else null.
Text: {query.text}
"""
    return f"""
Extract a memory query from the text.
Return JSON with keys: entity, attribute, scope, as_of.
Use scoped attributes when the question is context-limited:
- drink@work, drink@home
- phone@work, phone@home
Use base attributes when no context is present: city, drink, project, phone.
scope is "current" for current/latest state or "as_of" for a past time. as_of is the integer timestamp if present, else null.
Text: {query.text}
"""


def _operation(value: Any, allow_noop: bool) -> str:
    text = str(value).strip().lower()
    if allow_noop and text == "noop":
        return "noop"
    return "revoke" if text == "revoke" else "upsert"


def _none_if_empty(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"none", "null", "unknown", "n/a"}:
        return None
    return text


def _loads_json_object(content: str) -> dict[str, Any]:
    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?", "", cleaned).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()
    return json.loads(cleaned)


def _base_attribute(attribute: str) -> str:
    return attribute.split("@", 1)[0]


def _hypothetical_value(text: str) -> str | None:
    move_match = re.search(r"\bto\s+([A-Z][A-Za-z0-9-]+)", text)
    if move_match:
        return move_match.group(1)
    project_match = re.search(r"\bthe\s+([A-Z][A-Za-z0-9-]+)\s+project\b", text)
    if project_match:
        return project_match.group(1)
    values = re.findall(r"\b[A-Z][A-Za-z0-9-]+\b", text)
    return values[-1] if values else None
