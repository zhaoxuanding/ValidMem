from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any


METRICS = ["accuracy", "current_accuracy", "as_of_accuracy", "stale_rate"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-results", type=Path, nargs="+", required=True)
    parser.add_argument("--structured-results", type=Path, nargs="*", default=[])
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--out-md", type=Path, required=True)
    args = parser.parse_args()

    state_reports = [_load_json(path) for path in args.state_results]
    structured_reports = [_load_json(path) for path in args.structured_results]

    payload = {
        "state_result_files": [str(path) for path in args.state_results],
        "structured_result_files": [str(path) for path in args.structured_results],
        "state_methods": _aggregate_methods(state_reports),
        "structured_methods": _aggregate_methods(structured_reports),
        "state_scenarios": _aggregate_scenarios(state_reports),
    }

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    args.out_md.parent.mkdir(parents=True, exist_ok=True)
    args.out_md.write_text(_render_markdown(payload), encoding="utf-8")


def _aggregate_methods(reports: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for report in reports:
        for method in report.get("methods", []):
            grouped[method["method"]].append(method["summary"])

    rows = []
    for method, summaries in grouped.items():
        row: dict[str, Any] = {
            "method": method,
            "runs": len(summaries),
            "queries_mean": _mean([summary.get("queries", 0) for summary in summaries]),
        }
        for metric in METRICS:
            values = [float(summary.get(metric, 0.0)) for summary in summaries]
            row[f"{metric}_mean"] = _mean(values)
            row[f"{metric}_std"] = _std(values)
        row["active_memories_mean"] = _mean([summary.get("active_memories", 0) for summary in summaries])
        row["total_memories_mean"] = _mean([summary.get("total_memories", 0) for summary in summaries])
        row["official_memories_mean"] = _mean([summary.get("official_memories", 0) for summary in summaries])
        rows.append(row)
    return sorted(rows, key=lambda item: item["method"])


def _aggregate_scenarios(reports: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for report in reports:
        for method in report.get("methods", []):
            scenarios = method.get("summary", {}).get("by_scenario", {})
            for scenario, summary in scenarios.items():
                grouped[(method["method"], scenario)].append(summary)

    rows = []
    for (method, scenario), summaries in grouped.items():
        rows.append(
            {
                "method": method,
                "scenario": scenario,
                "runs": len(summaries),
                "queries_mean": _mean([summary.get("queries", 0) for summary in summaries]),
                "accuracy_mean": _mean([summary.get("accuracy", 0.0) for summary in summaries]),
                "accuracy_std": _std([summary.get("accuracy", 0.0) for summary in summaries]),
                "stale_rate_mean": _mean([summary.get("stale_rate", 0.0) for summary in summaries]),
                "stale_rate_std": _std([summary.get("stale_rate", 0.0) for summary in summaries]),
            }
        )
    return sorted(rows, key=lambda item: (item["method"], item["scenario"]))


def _render_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# Controlled Stage 1 Sweep Summary",
        "",
        "## State Methods",
        "",
        "| Method | Runs | Queries | Accuracy | Current | As-of | Stale |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in payload["state_methods"]:
        lines.append(
            "| {method} | {runs} | {queries:.1f} | {acc} | {cur} | {aso} | {stale} |".format(
                method=row["method"],
                runs=row["runs"],
                queries=row["queries_mean"],
                acc=_fmt(row["accuracy_mean"], row["accuracy_std"]),
                cur=_fmt(row["current_accuracy_mean"], row["current_accuracy_std"]),
                aso=_fmt(row["as_of_accuracy_mean"], row["as_of_accuracy_std"]),
                stale=_fmt(row["stale_rate_mean"], row["stale_rate_std"]),
            )
        )

    if payload["structured_methods"]:
        lines.extend(
            [
                "",
                "## Structured Diagnostic Baselines",
                "",
                "| Method | Runs | Queries | Accuracy | Current | As-of | Stale |",
                "|---|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for row in payload["structured_methods"]:
            lines.append(
                "| {method} | {runs} | {queries:.1f} | {acc} | {cur} | {aso} | {stale} |".format(
                    method=row["method"],
                    runs=row["runs"],
                    queries=row["queries_mean"],
                    acc=_fmt(row["accuracy_mean"], row["accuracy_std"]),
                    cur=_fmt(row["current_accuracy_mean"], row["current_accuracy_std"]),
                    aso=_fmt(row["as_of_accuracy_mean"], row["as_of_accuracy_std"]),
                    stale=_fmt(row["stale_rate_mean"], row["stale_rate_std"]),
                )
            )

    lines.extend(
        [
            "",
            "## Scenario Means",
            "",
            "| Method | Scenario | Accuracy | Stale |",
            "|---|---|---:|---:|",
        ]
    )
    for row in payload["state_scenarios"]:
        lines.append(
            "| {method} | {scenario} | {acc} | {stale} |".format(
                method=row["method"],
                scenario=row["scenario"],
                acc=_fmt(row["accuracy_mean"], row["accuracy_std"]),
                stale=_fmt(row["stale_rate_mean"], row["stale_rate_std"]),
            )
        )

    lines.extend(
        [
            "",
            "## Files",
            "",
            "State result files:",
            "",
            *[f"- `{path}`" for path in payload["state_result_files"]],
        ]
    )
    if payload["structured_result_files"]:
        lines.extend(
            [
                "",
                "Structured baseline files:",
                "",
                *[f"- `{path}`" for path in payload["structured_result_files"]],
            ]
        )
    return "\n".join(lines) + "\n"


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _std(values: list[float]) -> float:
    if len(values) <= 1:
        return 0.0
    mean = _mean(values)
    return math.sqrt(sum((value - mean) ** 2 for value in values) / (len(values) - 1))


def _fmt(mean: float, std: float) -> str:
    return f"{mean:.4f} +/- {std:.4f}"


if __name__ == "__main__":
    main()
