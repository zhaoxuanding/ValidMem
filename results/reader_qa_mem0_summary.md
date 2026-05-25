# Reader QA and Mem0 Summary

## Controlled Stress Reader QA

Dataset: `data/controlled_stage2_stress_90.jsonl`

Balanced subset: 45 cases, 5 per scenario, 90 queries.

Reader: `qwen-plus`, same prompt and scoring for all evidence methods.

| Evidence Method | Accuracy | Current Acc | As-of Acc | Stale Rate | Avg Evidence Chars |
|---|---:|---:|---:|---:|---:|
| raw_amem | 0.9778 | 0.9636 | 1.0000 | 0.0222 | 74.4 |
| amem_vvm_scoped_noop | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 28.8 |
| bm25 | 0.9778 | 0.9636 | 1.0000 | 0.0222 | 74.4 |
| full_context | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 74.4 |

Interpretation: Qwen reader can often repair raw top-k ordering mistakes, but
VVM-filtered evidence still removes stale answers and reduces evidence size by
about 61%.

## Same-Subset Framework Comparison

Balanced subset: 18 cases, 2 per scenario, 36 queries.

| Method | Accuracy | Current Acc | As-of Acc | Stale Rate | Avg Evidence Chars |
|---|---:|---:|---:|---:|---:|
| raw_amem | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 74.1 |
| amem_vvm_scoped_noop | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 28.6 |
| mem0_raw | 0.9722 | 0.9545 | 1.0000 | 0.0278 | 74.1 |
| mem0_infer | 0.9444 | 1.0000 | 0.8571 | 0.0000 | 111.9 |

Interpretation: Mem0 infer is a useful stronger framework baseline for current
memory, but it compresses/updates memory in a way that weakens historical
`as_of` answers on this state-validity task. The VVM adapter keeps explicit
history while using less evidence.

## LongMemEval Knowledge-Update Reader QA

Public subset: 30 knowledge-update questions.

| Retrieval Method | Exact | Token F1 | Contains Gold | Retrieval Recall@any |
|---|---:|---:|---:|---:|
| bm25 | 0.2000 | 0.2427 | 0.2333 | 1.0000 |
| dense_minilm | 0.2333 | 0.2731 | 0.2333 | 0.9667 |
| hybrid | 0.2000 | 0.2398 | 0.2000 | 1.0000 |
| recency | 0.1000 | 0.1133 | 0.1000 | 0.3667 |

Interpretation: Retrieval recall is high for BM25/hybrid, but the simple reader
prompt and exact/F1 scoring are not yet submission-grade. This result should be
reported as a reader-QA diagnostic, not as a final public benchmark claim.
