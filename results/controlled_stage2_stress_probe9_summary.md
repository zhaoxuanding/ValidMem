# Controlled Stage 2 Stress Probe9 Summary

Source:

- dataset: `data/controlled_stage2_stress_qwen_probe9.jsonl`
- rule run: `results/controlled_stage2_stress_probe9_rule.json`
- gold run: `results/controlled_stage2_stress_probe9_gold.json`
- Qwen run: `results/controlled_stage2_stress_qwen_probe9.json`
- Qwen cache: `results/state_adjudication_qwen_probe9_cache.json` (ignored by Git)
- cases: 9, one case from each stress scenario
- queries: 18

## Purpose

This probe checks whether the stress-surface failure is mainly caused by the
zero-cost rule extractor. It keeps the same A-MEM candidate retrieval, same
state modules, same top-k, and same query set while changing only the extractor.

## Extractor Comparison

The table reports scoped-mode extraction quality because it is the mode used by
the full `amem_vvm_scoped_noop` method.

| Extractor | Event All Fields | Query All Fields | Raw A-MEM Acc | Raw Stale | Full Acc | Full Stale |
|---|---:|---:|---:|---:|---:|---:|
| rule | 0.7500 | 0.7083 | 0.3889 | 0.1111 | 0.3333 | 0.0000 |
| gold | 1.0000 | 1.0000 | 0.5556 | 0.2222 | 1.0000 | 0.0000 |
| qwen-plus + noop-marker guard | 1.0000 | 1.0000 | 0.5556 | 0.2222 | 1.0000 | 0.0000 |

## Qwen Module Ablation

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_basic | 0.5556 | 0.6364 | 0.4286 | 0.2222 |
| amem_vvm_basic | 0.7778 | 0.6364 | 1.0000 | 0.1111 |
| amem_vvm_noop | 0.8889 | 0.8182 | 1.0000 | 0.0000 |
| amem_vvm_scoped | 0.8889 | 0.8182 | 1.0000 | 0.1111 |
| amem_vvm_scoped_noop | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

## Decision

Pass. Qwen extraction plus a text-level noop-marker guard closes the small
stress-surface extraction gap enough for the full state-validity method to match
the gold-extractor result on this diagnostic slice. This justified scaling Qwen
to the full 27-case stress set before searching for additional algorithmic
modules.

Do not overclaim this as benchmark-level robustness. The sample is deliberately
small and synthetic; it only supports the narrower claim that the current
memory-state modules still work when stress phrasing is parsed correctly.
