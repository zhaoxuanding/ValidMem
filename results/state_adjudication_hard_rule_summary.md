# Rule State-Adjudication Hard-Slice Summary

Source:

- `results/state_adjudication_hard_rule.json`
- extractor: `rule`
- official A-MEM retrieval, `k=5`

This run replaces the earlier offline gold adapter with a deterministic text
parser. It is still a templated-data result, but it no longer requires paid API
calls or direct use of gold fields at extraction time.

## Main Metrics

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_basic | 0.6667 | 0.7143 | 0.5000 | 0.1111 |
| amem_vvm_basic | 0.5556 | 0.4286 | 1.0000 | 0.2222 |
| amem_vvm_noop | 0.7778 | 0.7143 | 1.0000 | 0.0000 |
| amem_vvm_scoped | 0.7778 | 0.7143 | 1.0000 | 0.2222 |
| amem_vvm_scoped_noop | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

## Interpretation

- `noop` fixes false updates from uncertain or temporary mentions.
- scoped state keys fix false conflicts between context-limited facts.
- scoped state keys alone do not fix false updates from uncertain or temporary
  mentions.
- The three effective modules remain reproducible without Qwen API calls.

## Claim Boundary

Allowed claim:

- On a templated hard slice with deterministic text parsing and identical
  official A-MEM retrieval candidates, the state-adjudication modules improve
  update/forgetting behavior.

Not allowed yet:

- The result transfers to noisy natural language.
- The result transfers to public benchmark distributions.
