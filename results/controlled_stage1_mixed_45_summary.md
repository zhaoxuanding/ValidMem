# Controlled Stage 1 Mixed Pilot Summary

Source:

- dataset: `data/controlled_stage1_mixed_45.jsonl`
- state run: `results/controlled_stage1_mixed_45_rule.json`
- structured baselines: `results/controlled_stage1_mixed_45_structured_baselines.json`
- extractor: `rule`
- cases: 45
- queries: 90
- scenarios: 9
- surface forms: 26 templated, 19 parser-friendly noisy

## Extractor Quality

| Mode | Event All Fields | Query All Fields |
|---|---:|---:|
| basic | 0.8842 | 0.9306 |
| noop | 0.9342 | 0.9306 |
| scoped_basic | 0.9500 | 1.0000 |
| scoped | 1.0000 | 1.0000 |

Interpretation:

- `basic` intentionally lacks `noop` and scoped attributes.
- `noop` intentionally lacks scoped attributes.
- `scoped_basic` intentionally lacks `noop`.
- `scoped` represents the full interface and reaches perfect extraction on this
  controlled mixed pilot.

## Structured Diagnostic Baselines

These baselines use gold structured fields, so they are diagnostic rather than a
fair end-to-end extraction comparison.

| Method | Queries | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|---:|
| append_only | 90 | 0.6667 | 0.5455 | 0.8571 | 0.3333 |
| latest_only | 90 | 0.6667 | 1.0000 | 0.1429 | 0.0000 |
| versioned | 90 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

## Official A-MEM Adapter Results

| Method | Queries | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|---:|
| official_amem_raw_basic | 90 | 0.6444 | 0.7091 | 0.5429 | 0.1889 |
| amem_vvm_basic | 90 | 0.7778 | 0.6364 | 1.0000 | 0.1000 |
| amem_vvm_noop | 90 | 0.8889 | 0.8182 | 1.0000 | 0.0000 |
| amem_vvm_scoped | 90 | 0.8889 | 0.8182 | 1.0000 | 0.1000 |
| amem_vvm_scoped_noop | 90 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

## Module Effects

- VVM improves raw A-MEM from `0.6444` to `0.7778` accuracy and reduces stale
  rate from `0.1889` to `0.1000`.
- Adding `noop` fixes false updates from uncertain and temporary statements,
  improving accuracy from `0.7778` to `0.8889` and reducing stale rate from
  `0.1000` to `0.0000`.
- Adding `scoped` fixes context-specific coexistence and revocation, improving
  accuracy from `0.7778` to `0.8889`.
- Combining `noop + scoped` fixes both failure families, reaching `1.0000`
  accuracy and `0.0000` stale rate.

## Failure Taxonomy

Raw A-MEM failures:

- stale current retrieval in direct updates and explicit corrections;
- missing historical value after revocation;
- wrong historical value in multi-update cases;
- scoped home/work collapse.

VVM basic failures:

- uncertain future claims treated as stable updates;
- temporary project mentions treated as stable updates;
- scoped work/home facts collapsed into one base attribute.

VVM + noop failures:

- scoped coexistence remains unresolved;
- scoped revocation can remove home/work facts together when they share a base
  attribute.

VVM + scoped failures:

- scoped cases are fixed;
- false updates from uncertain and temporary statements remain.

VVM + scoped + noop failures:

- none on this pilot.

## Decision

Proceed to a larger controlled run and noisy natural-language stress test. This
pilot gives a cleaner ablation than the earlier 5-case hard slice because it
separates `noop` and `scoped` into independent modules.
