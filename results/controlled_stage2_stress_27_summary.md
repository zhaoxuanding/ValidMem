# Controlled Stage 2 Stress Summary

Source:

- dataset: `data/controlled_stage2_stress_27.jsonl`
- rule run: `results/controlled_stage2_stress_27_rule.json`
- gold run: `results/controlled_stage2_stress_27_gold.json`
- Qwen run: `results/controlled_stage2_stress_27_qwen.json`
- structured baselines: `results/controlled_stage2_stress_27_structured_baselines.json`
- cases: 27
- queries: 54
- surface: stress

## Purpose

This stress slice intentionally uses freer phrasing than the rule extractor was
designed to parse. The goal is to separate extractor robustness from the memory
state modules.

## Structured Diagnostic Baselines

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| append_only | 0.6667 | 0.5455 | 0.8571 | 0.3333 |
| latest_only | 0.6667 | 1.0000 | 0.1429 | 0.0000 |
| versioned | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

## Rule Extractor Run

Extraction quality:

| Mode | Event All Fields | Query All Fields |
|---|---:|---:|
| basic | 0.7018 | 0.6991 |
| noop | 0.7412 | 0.6991 |
| scoped_basic | 0.7149 | 0.7130 |
| scoped | 0.7544 | 0.7130 |

Task metrics:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_basic | 0.3333 | 0.4242 | 0.1905 | 0.0926 |
| amem_vvm_basic | 0.3519 | 0.2727 | 0.4762 | 0.0000 |
| amem_vvm_noop | 0.3519 | 0.2727 | 0.4762 | 0.0000 |
| amem_vvm_scoped | 0.3519 | 0.2727 | 0.4762 | 0.0000 |
| amem_vvm_scoped_noop | 0.3519 | 0.2727 | 0.4762 | 0.0000 |

Interpretation:

- The rule extractor is not robust to the stress phrasing.
- The memory modules cannot recover when entity/attribute/value fields are
  frequently wrong or missing.
- This run should be used as an extractor limitation, not as evidence against
  the memory-state modules.

## Gold Extractor Run

Extraction/interface quality:

| Mode | Event All Fields | Query All Fields |
|---|---:|---:|
| basic | 0.8816 | 0.9306 |
| noop | 0.9342 | 0.9306 |
| scoped_basic | 0.9474 | 1.0000 |
| scoped | 1.0000 | 1.0000 |

Task metrics:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_basic | 0.5185 | 0.6061 | 0.3810 | 0.2037 |
| amem_vvm_basic | 0.7778 | 0.6364 | 1.0000 | 0.1111 |
| amem_vvm_noop | 0.8889 | 0.8182 | 1.0000 | 0.0000 |
| amem_vvm_scoped | 0.8889 | 0.8182 | 1.0000 | 0.1111 |
| amem_vvm_scoped_noop | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

Interpretation:

- Under correct structured state extraction, the three memory modules remain
  effective even on stress phrasing.
- The bottleneck is extraction robustness, not the VVM/noop/scoped algorithm.
- A paper-level noisy-language experiment needs either public benchmark labels,
  a stronger local extractor, or a small cached LLM extractor.

## Qwen Extractor Run

Qwen extraction uses `qwen-plus` plus a deterministic noop-marker guard for
clearly temporary, future-only, or uncertain statements in `noop` and `scoped`
modes. The guard uses only the source text, not gold labels.

Extraction quality:

| Mode | Event All Fields | Query All Fields |
|---|---:|---:|
| basic | 0.8816 | 0.9306 |
| noop | 0.9342 | 0.9306 |
| scoped_basic | 0.9474 | 1.0000 |
| scoped | 1.0000 | 1.0000 |

Task metrics:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_basic | 0.5185 | 0.6061 | 0.3810 | 0.2037 |
| amem_vvm_basic | 0.7778 | 0.6364 | 1.0000 | 0.1111 |
| amem_vvm_noop | 0.8889 | 0.8182 | 1.0000 | 0.0000 |
| amem_vvm_scoped | 0.8889 | 0.8182 | 1.0000 | 0.1111 |
| amem_vvm_scoped_noop | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

Interpretation:

- Qwen plus the noop-marker guard matches the gold extractor on the full stress
  slice.
- The result strengthens the claim that the current bottleneck is extraction,
  while the state-validity modules remain effective once event/query structure
  is reliable.

## Decision

Continue with two parallel tracks:

1. Keep `gold` or public labels for algorithmic module claims.
2. Use cached Qwen runs for noisy-language validation when API cost is acceptable.
3. Treat `rule` as a zero-cost smoke extractor only, not as a robust
   natural-language extractor.
