from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev
from typing import Any


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inputs", type=Path, nargs="+", required=True)
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--out-md", type=Path, required=True)
    args = parser.parse_args()

    reports = [json.loads(path.read_text(encoding="utf-8")) for path in args.inputs]
    summary = {
        "runs": len(reports),
        "cases_total": sum(int(report.get("cases", 0)) for report in reports),
        "queries_total": sum(
            int(method["summary"].get("queries", 0))
            for report in reports
            for method in report.get("methods", [])[:1]
        ),
        "methods": _method_summary(reports),
        "scenarios": _scenario_summary(reports),
        "inputs": [str(path) for path in args.inputs],
    }

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    args.out_md.write_text(_to_markdown(summary), encoding="utf-8")


def _method_summary(reports: list[dict[str, Any]]) -> list[dict[str, Any]]:
    values: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for report in reports:
        for method in report.get("methods", []):
            name = method["method"]
            s = method["summary"]
            for metric in ["accuracy", "current_accuracy", "as_of_accuracy", "stale_rate"]:
                values[name][metric].append(float(s.get(metric, 0.0)))
            values[name]["queries"].append(float(s.get("queries", 0.0)))

    rows = []
    for method, metrics in values.items():
        row = {"method": method, "runs": len(metrics["accuracy"])}
        for metric, items in metrics.items():
            row[f"{metric}_mean"] = mean(items)
            row[f"{metric}_std"] = pstdev(items) if len(items) > 1 else 0.0
        rows.append(row)
    return rows


def _scenario_summary(reports: list[dict[str, Any]]) -> list[dict[str, Any]]:
    values: dict[tuple[str, str], dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for report in reports:
        for method in report.get("methods", []):
            for scenario, s in method["summary"].get("by_scenario", {}).items():
                key = (method["method"], scenario)
                values[key]["accuracy"].append(float(s.get("accuracy", 0.0)))
                values[key]["stale_rate"].append(float(s.get("stale_rate", 0.0)))
                values[key]["queries"].append(float(s.get("queries", 0.0)))

    rows = []
    for (method, scenario), metrics in values.items():
        row = {"method": method, "scenario": scenario, "runs": len(metrics["accuracy"])}
        for metric, items in metrics.items():
            row[f"{metric}_mean"] = mean(items)
            row[f"{metric}_std"] = pstdev(items) if len(items) > 1 else 0.0
        rows.append(row)
    return rows


def _to_markdown(summary: dict[str, Any]) -> str:
    lines = [
        "# Validity Propagation Graph Sweep",
        "",
        f"{summary['cases_total']} cases / {summary['queries_total']} queries across {summary['runs']} seeds.",
        "Gold structured events and queries; official A-MEM candidate retrieval with k=5.",
        "",
        "## Method Results",
        "",
        "| Method | Accuracy | Current Acc | As-of Acc | Stale Rate |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in summary["methods"]:
        lines.append(
            f"| {row['method']} | "
            f"{_fmt(row['accuracy_mean'], row['accuracy_std'])} | "
            f"{_fmt(row['current_accuracy_mean'], row['current_accuracy_std'])} | "
            f"{_fmt(row['as_of_accuracy_mean'], row['as_of_accuracy_std'])} | "
            f"{_fmt(row['stale_rate_mean'], row['stale_rate_std'])} |"
        )

    lines.extend([
        "",
        "## Scenario Results",
        "",
        "| Scenario | Method | Accuracy | Stale Rate |",
        "|---|---|---:|---:|",
    ])
    order = [
        "city_dependency_invalidation",
        "city_dependency_refresh",
        "project_dependency_invalidation",
        "global_revoke_scoped",
        "non_dependency_preservation",
        "scoped_revoke_preservation",
    ]
    for scenario in order:
        for row in summary["scenarios"]:
            if row["scenario"] != scenario:
                continue
            lines.append(
                f"| {scenario} | {row['method']} | "
                f"{_fmt(row['accuracy_mean'], row['accuracy_std'])} | "
                f"{_fmt(row['stale_rate_mean'], row['stale_rate_std'])} |"
            )

    lines.extend([
        "",
        "## Interpretation",
        "",
        "The original VVM/noop/scoped adapter keeps same-key version chains but cannot invalidate dependent memories when a parent state changes.",
        "The broad-invalidation diagnostic shows that simply forgetting every same-entity key is not sufficient: it fixes dependency invalidation but breaks preservation cases.",
        "The two VPG internal ablations isolate derived-key invalidation from base-revoke propagation to scoped children.",
        "Validity Propagation Graph adds typed cross-key invalidation edges and fixes the dependency and global-revoke cases without hurting historical as-of answers.",
    ])
    return "\n".join(lines) + "\n"


def _fmt(avg: float, std: float) -> str:
    if std == 0:
        return f"{avg:.4f}"
    return f"{avg:.4f} +/- {std:.4f}"


if __name__ == "__main__":
    main()
