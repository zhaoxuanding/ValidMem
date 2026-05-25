"""Generate paper-format tables from all experiment result files."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT_ROOT / "results"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def controlled_summary_path() -> Path:
    n180 = RESULTS / "controlled_stage1_mixed_5seed_n180_summary.json"
    if n180.exists():
        return n180
    five_seed = RESULTS / "controlled_stage1_mixed_5seed_summary.json"
    if five_seed.exists():
        return five_seed
    return RESULTS / "controlled_stage1_mixed_3seed_summary.json"


def controlled_scale_line(data: dict) -> str:
    runs = max((int(row.get("runs", 0)) for row in data["state_methods"]), default=0)
    queries_per_run = max((float(row.get("queries_mean", 0)) for row in data["state_methods"]), default=0.0)
    total_queries = int(runs * queries_per_run)
    total_cases = int(total_queries / 2)
    scenario_count = len({row["scenario"] for row in data.get("state_scenarios", [])}) or 9
    examples = int(total_cases / (scenario_count * runs)) if scenario_count and runs else 0
    return (
        f"{total_cases} cases ({scenario_count} scenarios x {examples} examples x {runs} seeds), "
        f"{total_queries} queries."
    )


def fmt_mean_std(mean: float, std: float, decimals: int = 4) -> str:
    if std == 0.0:
        return f"{mean:.{decimals}f}"
    return f"{mean:.{decimals}f} +/- {std:.{decimals}f}"


def table_1_controlled_ablation() -> str:
    """Main result: Controlled Stage 1 multi-seed sweep."""
    data = load(controlled_summary_path())

    lines = [
        "## Table 1: Controlled Benchmark - Method Comparison",
        "",
        controlled_scale_line(data),
        "Rule extractor on mixed surface forms.",
        "",
        "| Method | Accuracy | Current Acc | As-of Acc | Stale Rate |",
        "|---|---:|---:|---:|---:|",
    ]
    method_order = [
        "official_amem_raw_basic",
        "amem_vvm_basic",
        "amem_vvm_noop",
        "amem_vvm_scoped",
        "amem_vvm_scoped_noop",
    ]
    by_method = {row["method"]: row for row in data["state_methods"]}
    ordered_rows = [by_method[method] for method in method_order if method in by_method]
    ordered_rows.extend(row for row in data["state_methods"] if row["method"] not in method_order)
    for row in ordered_rows:
        lines.append(
            f"| {row['method']} | "
            f"{fmt_mean_std(row['accuracy_mean'], row['accuracy_std'])} | "
            f"{fmt_mean_std(row['current_accuracy_mean'], row['current_accuracy_std'])} | "
            f"{fmt_mean_std(row['as_of_accuracy_mean'], row['as_of_accuracy_std'])} | "
            f"{fmt_mean_std(row['stale_rate_mean'], row['stale_rate_std'])} |"
        )

    lines.extend([
        "",
        "Structured baselines (gold fields, diagnostic only):",
        "",
        "| Method | Accuracy | Current Acc | As-of Acc | Stale Rate |",
        "|---|---:|---:|---:|---:|",
    ])
    for row in data["structured_methods"]:
        lines.append(
            f"| {row['method']} | "
            f"{fmt_mean_std(row['accuracy_mean'], row['accuracy_std'])} | "
            f"{fmt_mean_std(row['current_accuracy_mean'], row['current_accuracy_std'])} | "
            f"{fmt_mean_std(row['as_of_accuracy_mean'], row['as_of_accuracy_std'])} | "
            f"{fmt_mean_std(row['stale_rate_mean'], row['stale_rate_std'])} |"
        )
    return "\n".join(lines)


def table_2_scenario_breakdown() -> str:
    """Per-scenario accuracy, showing which module fixes which failure."""
    data = load(controlled_summary_path())
    runs = max((int(row.get("runs", 0)) for row in data["state_methods"]), default=0)

    lines = [
        "## Table 2: Per-Scenario Accuracy Breakdown",
        "",
        f"Shows which module fixes which failure family. {runs}-seed means.",
        "",
        "| Scenario | Raw A-MEM | +VVM | +VVM+noop | +VVM+scoped | +VVM+noop+scoped |",
        "|---|---:|---:|---:|---:|---:|",
    ]

    methods_order = [
        "official_amem_raw_basic",
        "amem_vvm_basic",
        "amem_vvm_noop",
        "amem_vvm_scoped",
        "amem_vvm_scoped_noop",
    ]
    scenarios_order = [
        "stable", "direct_update", "explicit_correction", "multi_update",
        "revoke", "noop_temporary", "noop_uncertain",
        "scoped_coexist", "scoped_revoke",
    ]

    # Build lookup: (method, scenario) -> accuracy
    lookup: dict[tuple[str, str], str] = {}
    for row in data["state_scenarios"]:
        key = (row["method"], row["scenario"])
        lookup[key] = fmt_mean_std(row["accuracy_mean"], row["accuracy_std"])

    for scenario in scenarios_order:
        cells = [scenario]
        for method in methods_order:
            cells.append(lookup.get((method, scenario), "-"))
        lines.append("| " + " | ".join(cells) + " |")

    lines.extend([
        "",
        "**Module effects:**",
        "- **VVM** fixes direct_update, explicit_correction, multi_update, revoke (stale retrieval)",
        "- **noop** fixes noop_temporary and noop_uncertain (false updates from uncertain text)",
        "- **scoped** fixes scoped_coexist and scoped_revoke (context-specific state isolation)",
        "- **Combined** fixes all nine scenarios, achieving ceiling performance.",
    ])
    return "\n".join(lines)


def table_3_stress_extraction() -> str:
    """Stage 2 stress test: rule, gold, and Qwen extractors."""
    rule_path = RESULTS / "controlled_stage2_stress_90_rule.json"
    gold_path = RESULTS / "controlled_stage2_stress_90_gold.json"
    qwen_path = RESULTS / "controlled_stage2_stress_45_qwen.json"
    if not rule_path.exists():
        rule_path = RESULTS / "controlled_stage2_stress_27_rule.json"
    if not gold_path.exists():
        gold_path = RESULTS / "controlled_stage2_stress_27_gold.json"
    if not qwen_path.exists():
        qwen_path = RESULTS / "controlled_stage2_stress_27_qwen.json"

    lines = [
        "## Table 3: Stress Test - Extraction Bottleneck Diagnostic",
        "",
        "Stress phrasing separates parser failures from memory-state failures.",
        "",
        "| Extractor | Method | Queries | Accuracy | Stale Rate |",
        "|---|---|---:|---:|---:|",
    ]

    reports = [("rule", load(rule_path)), ("gold", load(gold_path))]
    if qwen_path.exists():
        reports.append(("qwen-plus", load(qwen_path)))

    for extractor_label, report in reports:
        extraction = report.get("extraction_quality", {})
        event_acc = extraction.get("scoped", {}).get("event_all_fields", 0)
        query_acc = extraction.get("scoped", {}).get("query_all_fields", 0)
        cases = int(report.get("cases", 0))

        for method_entry in report.get("methods", []):
            s = method_entry["summary"]
            lines.append(
                f"| {extractor_label} ({cases} cases, ext ev={event_acc:.2f} q={query_acc:.2f}) | "
                f"{method_entry['method']} | "
                f"{s.get('queries', 0)} | "
                f"{s.get('accuracy', 0):.4f} | "
                f"{s.get('stale_rate', 0):.4f} |"
            )

    lines.extend([
        "",
        "**Interpretation:** Rule extraction collapses under stress phrasing, but",
        "gold fields on 90 cases and Qwen on a 45-case cached subset both keep the",
        "full VVM+noop+scoped method at 1.0000 accuracy and 0.0000 stale rate.",
        "The remaining bottleneck is robust extraction, not state-validity logic.",
    ])
    return "\n".join(lines)


def table_4_public_benchmarks() -> str:
    """Retrieval quality on public benchmarks (LoCoMo, LongMemEval)."""
    longmem_path = RESULTS / "longmemeval_retrieval_baselines_refresh.json"
    if not longmem_path.exists():
        longmem_path = RESULTS / "longmemeval_retrieval_baselines.json"

    lines = [
        "## Table 4: Retrieval Quality on Public Benchmarks",
        "",
        "Zero API cost retrieval-only transfer checks.",
        "",
        "### LoCoMo (10 conversations, 1542 QA pairs, k=5)",
        "",
        "| Method | Recall@any | Recall@frac | MRR | StaleRecall |",
        "|---|---:|---:|---:|---:|",
    ]

    locomo = load(RESULTS / "locomo_retrieval.json")
    for method in locomo.get("methods", []):
        s = method["summary"]
        lines.append(
            f"| {method['method']} | "
            f"{s.get('recall_any', 0):.4f} | "
            f"{s.get('recall_fraction', 0):.4f} | "
            f"{s.get('mrr', 0):.4f} | "
            f"{s.get('stale_recall', 0):.4f} |"
        )

    lm = load(longmem_path)
    lines.extend([
        "",
        f"### LongMemEval ({lm.get('instances', 0)} QA pairs, k=5)",
        "",
        "| Method | Recall@any | Recall@frac | MRR |",
        "|---|---:|---:|---:|",
    ])

    for method in lm.get("methods", []):
        s = method["summary"]
        lines.append(
            f"| {method['method']} | "
            f"{s.get('recall_any', 0):.4f} | "
            f"{s.get('recall_fraction', 0):.4f} | "
            f"{s.get('mrr', 0):.4f} |"
        )

    lines.extend([
        "",
        "**Note:** LongMemEval is dominated by lexical and hybrid retrieval in this",
        "adapter-free evidence task, so BM25/hybrid should be treated as strong",
        "public baselines. LoCoMo's lower Recall@any reflects the challenge of",
        "matching short QA questions against long conversational observation texts.",
    ])
    diagnostic_path = RESULTS / "longmemeval_retrieval_baselines.json"
    if diagnostic_path.exists() and diagnostic_path != longmem_path:
        diagnostic = load(diagnostic_path)
        for method in diagnostic.get("methods", []):
            if method.get("method") == "amem_agentic":
                s = method["summary"]
                lines.extend([
                    "",
                    (
                        "30-item A-MEM agentic diagnostic in the current wrapper: "
                        f"Recall@any={s.get('recall_any', 0):.4f}, "
                        f"Recall@frac={s.get('recall_fraction', 0):.4f}, "
                        f"MRR={s.get('mrr', 0):.4f}. Treat this as an integration "
                        "risk rather than a main public-benchmark claim."
                    ),
                ])
                break
    return "\n".join(lines)


def table_5_module_effects() -> str:
    """Clean ablation showing marginal contribution of each module."""
    data = load(controlled_summary_path())
    runs = max((int(row.get("runs", 0)) for row in data["state_methods"]), default=0)
    queries_per_run = max((float(row.get("queries_mean", 0)) for row in data["state_methods"]), default=0.0)
    total_queries = int(runs * queries_per_run)

    # Extract values from state_methods
    values: dict[str, dict[str, float]] = {}
    for row in data["state_methods"]:
        values[row["method"]] = {
            "accuracy": row["accuracy_mean"],
            "stale_rate": row["stale_rate_mean"],
        }

    raw_acc = values.get("official_amem_raw_basic", {}).get("accuracy", 0)
    raw_stale = values.get("official_amem_raw_basic", {}).get("stale_rate", 0)

    lines = [
        "## Table 5: Factorial Module Ablation",
        "",
        f"Marginal contribution of each module. {runs}-seed means, {total_queries} queries.",
        "",
        "| Configuration | Accuracy | Delta Accuracy | Stale Rate | Delta Stale |",
        "|---|---:|---:|---:|---:|",
    ]

    configs = [
        ("Raw A-MEM", "official_amem_raw_basic"),
        ("+ VVM", "amem_vvm_basic"),
        ("+ VVM + noop", "amem_vvm_noop"),
        ("+ VVM + scoped", "amem_vvm_scoped"),
        ("+ VVM + noop + scoped", "amem_vvm_scoped_noop"),
    ]

    prev_acc = raw_acc
    prev_stale = raw_stale
    for label, key in configs:
        v = values.get(key, {})
        acc = v.get("accuracy", 0)
        stale = v.get("stale_rate", 0)
        lines.append(
            f"| {label} | {acc:.4f} | {acc - raw_acc:+.4f} | {stale:.4f} | {stale - raw_stale:+.4f} |"
        )
        prev_acc = acc
        prev_stale = stale

    return "\n".join(lines)


def table_6_reader_qa_and_frameworks() -> str:
    """Reader QA and Mem0/framework comparisons."""
    lines = [
        "## Table 6: Reader QA and Framework Comparison",
        "",
        "All reader QA rows use `qwen-plus` as the final reader.",
    ]

    controlled_path = RESULTS / "controlled_reader_qa_stress45_balanced_qwen.json"
    if controlled_path.exists():
        report = load(controlled_path)
        lines.extend([
            "",
            f"### Controlled Stress Reader QA ({report.get('cases', 0)} balanced cases)",
            "",
            "| Evidence Method | Queries | Accuracy | Current Acc | As-of Acc | Stale Rate | Empty Evidence | Avg Evidence Chars |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ])
        for method in report.get("methods", []):
            s = method["summary"]
            lines.append(
                f"| {method['method']} | {s.get('queries', 0)} | "
                f"{s.get('accuracy', 0):.4f} | "
                f"{s.get('current_accuracy', 0):.4f} | "
                f"{s.get('as_of_accuracy', 0):.4f} | "
                f"{s.get('stale_rate', 0):.4f} | "
                f"{s.get('empty_evidence_rate', 0):.4f} | "
                f"{s.get('avg_evidence_chars', 0):.1f} |"
            )

    framework_path = RESULTS / "mem0_controlled_stress18_balanced_qwen.json"
    amem18_path = RESULTS / "controlled_reader_qa_stress18_balanced_qwen.json"
    if framework_path.exists() and amem18_path.exists():
        mem0 = load(framework_path)
        amem = load(amem18_path)
        lines.extend([
            "",
            f"### Same-Subset Framework Comparison ({mem0.get('cases', 0)} balanced cases)",
            "",
            "| Method | Queries | Accuracy | Current Acc | As-of Acc | Stale Rate | Avg Evidence Chars |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ])
        for report in [amem, mem0]:
            for method in report.get("methods", []):
                if method["method"] not in {"amem_vvm_scoped_noop", "raw_amem", "mem0_raw", "mem0_infer"}:
                    continue
                s = method["summary"]
                lines.append(
                    f"| {method['method']} | {s.get('queries', 0)} | "
                    f"{s.get('accuracy', 0):.4f} | "
                    f"{s.get('current_accuracy', 0):.4f} | "
                    f"{s.get('as_of_accuracy', 0):.4f} | "
                    f"{s.get('stale_rate', 0):.4f} | "
                    f"{s.get('avg_evidence_chars', 0):.1f} |"
                )
        lines.extend([
            "",
            "Mem0 `infer=True` uses its own LLM-driven memory update pipeline, so it",
            "is a useful framework baseline but has more hidden LLM calls than the",
            "post-retrieval VVM adapter.",
        ])

    lm_reader_path = RESULTS / "longmemeval_reader_qa_knowledge_update_qwen30.json"
    if lm_reader_path.exists():
        report = load(lm_reader_path)
        lines.extend([
            "",
            f"### LongMemEval Knowledge-Update Reader QA ({report.get('instances', 0)} questions)",
            "",
            "| Retrieval Method | Exact | Token F1 | Contains Gold | Retrieval Recall@any | Avg Evidence Chars |",
            "|---|---:|---:|---:|---:|---:|",
        ])
        for method in report.get("methods", []):
            s = method["summary"]
            lines.append(
                f"| {method['method']} | "
                f"{s.get('exact_match', 0):.4f} | "
                f"{s.get('token_f1', 0):.4f} | "
                f"{s.get('contains_gold', 0):.4f} | "
                f"{s.get('retrieval_recall_any', 0):.4f} | "
                f"{s.get('avg_evidence_chars', 0):.1f} |"
            )
        lines.extend([
            "",
            "This public reader QA remains weak despite high evidence recall, so a",
            "submission-grade system needs better reader prompting, answer normalization,",
            "or task-specific arithmetic handling before broad end-to-end claims.",
        ])

    return "\n".join(lines)


def table_7_validity_graph() -> str:
    """Architecture extension: cross-key validity propagation graph."""
    path = RESULTS / "validity_graph_dependency_5seed_summary.json"
    if not path.exists():
        return ""
    report = load(path)
    lines = [
        "## Table 7: Validity Propagation Graph",
        "",
        (
            f"{report.get('cases_total', 0)} cases / {report.get('queries_total', 0)} queries "
            f"across {report.get('runs', 0)} seeds. Gold structured events and queries; "
            "official A-MEM candidate retrieval with k=5."
        ),
        "",
        "| Method | Accuracy | Current Acc | As-of Acc | Stale Rate |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in report.get("methods", []):
        lines.append(
            f"| {row['method']} | "
            f"{fmt_mean_std(row['accuracy_mean'], row['accuracy_std'])} | "
            f"{fmt_mean_std(row['current_accuracy_mean'], row['current_accuracy_std'])} | "
            f"{fmt_mean_std(row['as_of_accuracy_mean'], row['as_of_accuracy_std'])} | "
            f"{fmt_mean_std(row['stale_rate_mean'], row['stale_rate_std'])} |"
        )
    lines.extend([
        "",
        "This boundary benchmark tests cross-key invalidation cases that same-key",
        "VVM cannot solve, plus preservation cases that a broad over-forgetting",
        "baseline cannot solve. The validity graph fixes dependency invalidation",
        "without erasing unrelated or separately scoped active facts.",
    ])
    return "\n".join(lines)


def table_8_cost_benchmark() -> str:
    """Deterministic adapter overhead benchmark."""
    path = RESULTS / "memory_adapter_cost_5seed.json"
    if not path.exists():
        return ""
    report = load(path)
    lines = [
        "## Table 8: Adapter Cost Benchmark",
        "",
        (
            f"{report.get('cases', 0)} cases / {report.get('events', 0)} events / "
            f"{report.get('queries', 0)} queries, {report.get('repeats', 0)} repeats."
        ),
        "Deterministic state logic only; no retriever, reader, or LLM calls.",
        "",
        "| Method | Ingest us/event | Query us/query | Active | Total | Write LLM Calls |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in report.get("methods", []):
        lines.append(
            f"| {row['method']} | "
            f"{row.get('ingest_us_per_event', 0):.3f} | "
            f"{row.get('query_us_per_query', 0):.3f} | "
            f"{row.get('active_memories_mean', 0):.1f} | "
            f"{row.get('total_memories_mean', 0):.1f} | "
            f"{row.get('write_time_llm_calls', 0)} |"
        )
    lines.extend([
        "",
        "VPG adds deterministic bookkeeping but remains microsecond-scale in this",
        "benchmark. This supports the cost claim only for the adapter layer; full",
        "pipeline latency still depends on the upstream retriever and reader.",
    ])
    return "\n".join(lines)


def main() -> None:
    output_path = RESULTS / "paper_tables.md"
    sections = [
        "# Paper Tables - EvoForget Memory",
        "",
        table_1_controlled_ablation(),
        "",
        table_2_scenario_breakdown(),
        "",
        table_3_stress_extraction(),
        "",
        table_4_public_benchmarks(),
        "",
        table_5_module_effects(),
        "",
        table_6_reader_qa_and_frameworks(),
        "",
        table_7_validity_graph(),
        "",
        table_8_cost_benchmark(),
        "",
        "---",
        "",
        "## Summary of Evidence",
        "",
        "1. **Controlled benchmark (900 cases, 5 seeds):** Full method (VVM+noop+scoped)",
        "   achieves 1.0000 accuracy and 0.0000 stale rate vs raw A-MEM at 0.6122/0.1878.",
        "2. **Factorial ablation:** Each module fixes a distinct failure family.",
        "   No overlap between what VVM, noop, and scoped each repair.",
        "3. **Stress test (gold/Qwen extractors):** The algorithm remains perfect under",
        "   stress phrasing when extraction is correct: gold on 90 cases and Qwen on",
        "   a 45-case cached subset both reach 1.0000 accuracy and 0.0000 stale rate.",
        "4. **Public benchmarks:** LoCoMo validates the need to control stale retrieval",
        "   (raw A-MEM stale recall 0.1743). LongMemEval shows BM25/hybrid are strong",
        "   public evidence baselines and should be included in any paper comparison.",
        "5. **Reader QA and framework baselines:** On 45 balanced stress cases, Qwen",
        "   reader QA improves from raw/BM25 0.9778 accuracy to 1.0000 with VVM-filtered",
        "   evidence while cutting average evidence size from 74.4 to 28.8 characters.",
        "   On an 18-case framework subset, Mem0 infer reaches 0.9444 accuracy versus",
        "   A-MEM+VVM+noop+scoped at 1.0000.",
        "6. **Architecture extension:** On a 5-seed dependency-and-preservation benchmark,",
        "   same-key recency/VVM reaches 0.7143 accuracy, broad invalidation reaches",
        "   0.8571 but over-forgets preservation cases, and the Validity Propagation",
        "   Graph reaches 1.0000 and 0.0000 by propagating invalidations across typed",
        "   state-key edges.",
        "7. **Cost:** Deterministic VPG bookkeeping remains microsecond-scale",
        "   (1.331 us/event ingest and 0.572 us/query on the combined benchmark) and",
        "   adds zero write-time LLM calls.",
    ]
    output_path.write_text("\n".join(sections) + "\n", encoding="utf-8")
    print(f"Written to {output_path}")
    print("\n".join(sections))


if __name__ == "__main__":
    main()
