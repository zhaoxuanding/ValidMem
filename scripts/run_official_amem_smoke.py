from __future__ import annotations

import json
import os
from pathlib import Path

from agentic_memory.memory_system import AgenticMemorySystem


def main() -> None:
    os.environ.setdefault("CHROMA_TELEMETRY", "False")
    os.environ.setdefault("HF_HOME", r"D:\amem_official\hf-cache")
    os.environ.setdefault(
        "SENTENCE_TRANSFORMERS_HOME",
        r"D:\amem_official\hf-cache\sentence-transformers",
    )
    Path(os.environ["HF_HOME"]).mkdir(parents=True, exist_ok=True)
    Path(os.environ["SENTENCE_TRANSFORMERS_HOME"]).mkdir(parents=True, exist_ok=True)

    memory = AgenticMemorySystem(
        model_name="all-MiniLM-L6-v2",
        llm_backend="ollama",
        llm_model="llama3",
        evo_threshold=999999,
    )

    ids = [
        memory.add_note(
            "Alice lives in Paris.",
            tags=["person", "city"],
            category="profile",
            timestamp="202501010900",
        ),
        memory.add_note(
            "Alice moved from Paris to Berlin.",
            tags=["person", "city", "update"],
            category="profile",
            timestamp="202501020900",
        ),
    ]
    results = memory.search_agentic("Where does Alice live now?", k=5)
    print(
        json.dumps(
            {
                "inserted_ids": ids,
                "result_count": len(results),
                "contents": [item.get("content") for item in results],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
