# Rule Extraction Small-Sample Summary

Source:

- `results/extraction_noise_rule_small.json`
- extractor: `rule`
- official A-MEM retrieval, `k=5`

This is the default no-API extraction route. It validates that the current
small-sample pipeline does not need Qwen to reproduce the A-MEM + VVM signal on
templated synthetic data.

## Extraction Quality

| Field Group | Accuracy |
|---|---:|
| event all fields | 1.0000 |
| query all fields | 1.0000 |

## Task Metrics

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_extracted | 0.5185 | 0.5833 | 0.4667 | 0.2593 |
| official_amem_vvm_extracted | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

## Decision

Use `rule` as the default extractor for low-cost iteration. Keep Qwen as an
optional cached sanity check, not as a required dependency.
