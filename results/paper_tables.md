# Paper Tables - EvoForget Memory

## Table 1: Controlled Benchmark - Method Comparison

900 cases (9 scenarios x 20 examples x 5 seeds), 1800 queries.
Rule extractor on mixed surface forms.

| Method | Accuracy | Current Acc | As-of Acc | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_basic | 0.6122 +/- 0.0155 | 0.7000 +/- 0.0161 | 0.4743 +/- 0.0172 | 0.1878 +/- 0.0085 |
| amem_vvm_basic | 0.7778 | 0.6364 | 1.0000 | 0.0856 +/- 0.0023 |
| amem_vvm_noop | 0.8889 +/- 0.0000 | 0.8182 +/- 0.0000 | 1.0000 | 0.0000 |
| amem_vvm_scoped | 0.8889 +/- 0.0000 | 0.8182 +/- 0.0000 | 1.0000 | 0.0856 +/- 0.0023 |
| amem_vvm_scoped_noop | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

Structured baselines (gold fields, diagnostic only):

| Method | Accuracy | Current Acc | As-of Acc | Stale Rate |
|---|---:|---:|---:|---:|
| append_only | 0.6667 | 0.5455 | 0.8571 | 0.3333 |
| latest_only | 0.6667 | 1.0000 | 0.1429 | 0.0000 |
| versioned | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

## Table 2: Per-Scenario Accuracy Breakdown

Shows which module fixes which failure family. 5-seed means.

| Scenario | Raw A-MEM | +VVM | +VVM+noop | +VVM+scoped | +VVM+noop+scoped |
|---|---:|---:|---:|---:|---:|
| stable | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| direct_update | 0.4050 +/- 0.0570 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| explicit_correction | 0.5000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| multi_update | 0.3267 +/- 0.0418 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| revoke | 0.4550 +/- 0.0274 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| noop_temporary | 0.9700 +/- 0.0274 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| noop_uncertain | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 1.0000 |
| scoped_coexist | 0.6750 +/- 0.0395 | 0.5000 | 0.5000 | 1.0000 | 1.0000 |
| scoped_revoke | 0.6667 | 0.6667 | 0.6667 | 1.0000 | 1.0000 |

**Module effects:**
- **VVM** fixes direct_update, explicit_correction, multi_update, revoke (stale retrieval)
- **noop** fixes noop_temporary and noop_uncertain (false updates from uncertain text)
- **scoped** fixes scoped_coexist and scoped_revoke (context-specific state isolation)
- **Combined** fixes all nine scenarios, achieving ceiling performance.

## Table 3: Stress Test - Extraction Bottleneck Diagnostic

Stress phrasing separates parser failures from memory-state failures.

| Extractor | Method | Queries | Accuracy | Stale Rate |
|---|---|---:|---:|---:|
| rule (90 cases, ext ev=0.77 q=0.71) | official_amem_raw_basic | 180 | 0.3556 | 0.0833 |
| rule (90 cases, ext ev=0.77 q=0.71) | amem_vvm_basic | 180 | 0.3444 | 0.0000 |
| rule (90 cases, ext ev=0.77 q=0.71) | amem_vvm_noop | 180 | 0.3444 | 0.0000 |
| rule (90 cases, ext ev=0.77 q=0.71) | amem_vvm_scoped | 180 | 0.3444 | 0.0000 |
| rule (90 cases, ext ev=0.77 q=0.71) | amem_vvm_scoped_noop | 180 | 0.3444 | 0.0000 |
| gold (90 cases, ext ev=1.00 q=1.00) | official_amem_raw_basic | 180 | 0.5056 | 0.2167 |
| gold (90 cases, ext ev=1.00 q=1.00) | amem_vvm_basic | 180 | 0.7778 | 0.1111 |
| gold (90 cases, ext ev=1.00 q=1.00) | amem_vvm_noop | 180 | 0.8889 | 0.0000 |
| gold (90 cases, ext ev=1.00 q=1.00) | amem_vvm_scoped | 180 | 0.8889 | 0.1111 |
| gold (90 cases, ext ev=1.00 q=1.00) | amem_vvm_scoped_noop | 180 | 1.0000 | 0.0000 |
| qwen-plus (45 cases, ext ev=1.00 q=1.00) | official_amem_raw_basic | 95 | 0.5158 | 0.2000 |
| qwen-plus (45 cases, ext ev=1.00 q=1.00) | amem_vvm_basic | 95 | 0.9474 | 0.0526 |
| qwen-plus (45 cases, ext ev=1.00 q=1.00) | amem_vvm_noop | 95 | 1.0000 | 0.0000 |
| qwen-plus (45 cases, ext ev=1.00 q=1.00) | amem_vvm_scoped | 95 | 0.9474 | 0.0526 |
| qwen-plus (45 cases, ext ev=1.00 q=1.00) | amem_vvm_scoped_noop | 95 | 1.0000 | 0.0000 |

**Interpretation:** Rule extraction collapses under stress phrasing, but
gold fields on 90 cases and Qwen on a 45-case cached subset both keep the
full VVM+noop+scoped method at 1.0000 accuracy and 0.0000 stale rate.
The remaining bottleneck is robust extraction, not state-validity logic.

## Table 4: Retrieval Quality on Public Benchmarks

Zero API cost retrieval-only transfer checks.

### LoCoMo (10 conversations, 1542 QA pairs, k=5)

| Method | Recall@any | Recall@frac | MRR | StaleRecall |
|---|---:|---:|---:|---:|
| raw_amem | 0.6141 | 0.5298 | 0.4718 | 0.1743 |
| amem_recency_weighted | 0.5921 | 0.5103 | 0.3844 | 0.1367 |

### LongMemEval (211 QA pairs, k=5)

| Method | Recall@any | Recall@frac | MRR |
|---|---:|---:|---:|
| bm25 | 0.9716 | 0.9142 | 0.9126 |
| dense_minilm | 0.9431 | 0.8439 | 0.8184 |
| hybrid | 0.9763 | 0.9215 | 0.8852 |
| recency | 0.2701 | 0.1428 | 0.1248 |

**Note:** LongMemEval is dominated by lexical and hybrid retrieval in this
adapter-free evidence task, so BM25/hybrid should be treated as strong
public baselines. LoCoMo's lower Recall@any reflects the challenge of
matching short QA questions against long conversational observation texts.

30-item A-MEM agentic diagnostic in the current wrapper: Recall@any=0.0333, Recall@frac=0.0222, MRR=0.0333. Treat this as an integration risk rather than a main public-benchmark claim.

## Table 5: Factorial Module Ablation

Marginal contribution of each module. 5-seed means, 1800 queries.

| Configuration | Accuracy | Delta Accuracy | Stale Rate | Delta Stale |
|---|---:|---:|---:|---:|
| Raw A-MEM | 0.6122 | +0.0000 | 0.1878 | +0.0000 |
| + VVM | 0.7778 | +0.1656 | 0.0856 | -0.1022 |
| + VVM + noop | 0.8889 | +0.2767 | 0.0000 | -0.1878 |
| + VVM + scoped | 0.8889 | +0.2767 | 0.0856 | -0.1022 |
| + VVM + noop + scoped | 1.0000 | +0.3878 | 0.0000 | -0.1878 |

## Table 6: Reader QA and Framework Comparison

All reader QA rows use `qwen-plus` as the final reader.

### Controlled Stress Reader QA (45 balanced cases)

| Evidence Method | Queries | Accuracy | Current Acc | As-of Acc | Stale Rate | Empty Evidence | Avg Evidence Chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| raw_amem | 90 | 0.9778 | 0.9636 | 1.0000 | 0.0222 | 0.0000 | 74.4 |
| amem_vvm_scoped_noop | 90 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.1111 | 28.8 |
| bm25 | 90 | 0.9778 | 0.9636 | 1.0000 | 0.0222 | 0.0000 | 74.4 |
| full_context | 90 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 74.4 |

### Same-Subset Framework Comparison (18 balanced cases)

| Method | Queries | Accuracy | Current Acc | As-of Acc | Stale Rate | Avg Evidence Chars |
|---|---:|---:|---:|---:|---:|---:|
| raw_amem | 36 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 74.1 |
| amem_vvm_scoped_noop | 36 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 28.6 |
| mem0_raw | 36 | 0.9722 | 0.9545 | 1.0000 | 0.0278 | 74.1 |
| mem0_infer | 36 | 0.9444 | 1.0000 | 0.8571 | 0.0000 | 111.9 |

Mem0 `infer=True` uses its own LLM-driven memory update pipeline, so it
is a useful framework baseline but has more hidden LLM calls than the
post-retrieval VVM adapter.

### LongMemEval Knowledge-Update Reader QA (30 questions)

| Retrieval Method | Exact | Token F1 | Contains Gold | Retrieval Recall@any | Avg Evidence Chars |
|---|---:|---:|---:|---:|---:|
| bm25 | 0.2000 | 0.2427 | 0.2333 | 1.0000 | 6023.0 |
| dense_minilm | 0.2333 | 0.2731 | 0.2333 | 0.9667 | 6034.5 |
| hybrid | 0.2000 | 0.2398 | 0.2000 | 1.0000 | 6034.5 |
| recency | 0.1000 | 0.1133 | 0.1000 | 0.3667 | 5945.7 |

This public reader QA remains weak despite high evidence recall, so a
submission-grade system needs better reader prompting, answer normalization,
or task-specific arithmetic handling before broad end-to-end claims.

## Table 7: Validity Propagation Graph

360 cases / 840 queries across 5 seeds. Gold structured events and queries; official A-MEM candidate retrieval with k=5.

| Method | Accuracy | Current Acc | As-of Acc | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw | 0.5952 +/- 0.0100 | 0.4562 +/- 0.0138 | 0.7806 +/- 0.0162 | 0.3083 +/- 0.0069 |
| amem_key_recency | 0.7143 | 0.5000 | 1.0000 | 0.2857 |
| amem_vvm_scoped_noop | 0.7143 | 0.5000 | 1.0000 | 0.2857 |
| amem_vvm_broad_invalidation | 0.8571 | 0.7500 | 1.0000 | 0.0000 |
| amem_vvm_vpg_no_derived_edges | 0.8571 | 0.7500 | 1.0000 | 0.1429 |
| amem_vvm_vpg_no_base_revoke | 0.8571 | 0.7500 | 1.0000 | 0.1429 |
| amem_vvm_validity_graph | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

This boundary benchmark tests cross-key invalidation cases that same-key
VVM cannot solve, plus preservation cases that a broad over-forgetting
baseline cannot solve. The validity graph fixes dependency invalidation
without erasing unrelated or separately scoped active facts.

## Table 8: Adapter Cost Benchmark

1260 cases / 3040 events / 2640 queries, 50 repeats.
Deterministic state logic only; no retriever, reader, or LLM calls.

| Method | Ingest us/event | Query us/query | Active | Total | Write LLM Calls |
|---|---:|---:|---:|---:|---:|
| latest_only | 0.573 | 0.175 | 1560.0 | 3040.0 | 0 |
| versioned_vvm | 0.776 | 0.540 | 1560.0 | 3040.0 | 0 |
| vpg_no_derived_edges | 1.165 | 0.540 | 1440.0 | 3040.0 | 0 |
| vpg_no_base_revoke | 1.532 | 0.644 | 1440.0 | 3040.0 | 0 |
| validity_propagation_graph | 1.331 | 0.572 | 1320.0 | 3040.0 | 0 |
| broad_invalidation | 1.029 | 0.499 | 940.0 | 3040.0 | 0 |

VPG adds deterministic bookkeeping but remains microsecond-scale in this
benchmark. This supports the cost claim only for the adapter layer; full
pipeline latency still depends on the upstream retriever and reader.

---

## Summary of Evidence

1. **Controlled benchmark (900 cases, 5 seeds):** Full method (VVM+noop+scoped)
   achieves 1.0000 accuracy and 0.0000 stale rate vs raw A-MEM at 0.6122/0.1878.
2. **Factorial ablation:** Each module fixes a distinct failure family.
   No overlap between what VVM, noop, and scoped each repair.
3. **Stress test (gold/Qwen extractors):** The algorithm remains perfect under
   stress phrasing when extraction is correct: gold on 90 cases and Qwen on
   a 45-case cached subset both reach 1.0000 accuracy and 0.0000 stale rate.
4. **Public benchmarks:** LoCoMo validates the need to control stale retrieval
   (raw A-MEM stale recall 0.1743). LongMemEval shows BM25/hybrid are strong
   public evidence baselines and should be included in any paper comparison.
5. **Reader QA and framework baselines:** On 45 balanced stress cases, Qwen
   reader QA improves from raw/BM25 0.9778 accuracy to 1.0000 with VVM-filtered
   evidence while cutting average evidence size from 74.4 to 28.8 characters.
   On an 18-case framework subset, Mem0 infer reaches 0.9444 accuracy versus
   A-MEM+VVM+noop+scoped at 1.0000.
6. **Architecture extension:** On a 5-seed dependency-and-preservation benchmark,
   same-key recency/VVM reaches 0.7143 accuracy, broad invalidation reaches
   0.8571 but over-forgets preservation cases, and the Validity Propagation
   Graph reaches 1.0000 and 0.0000 by propagating invalidations across typed
   state-key edges.
7. **Cost:** Deterministic VPG bookkeeping remains microsecond-scale
   (1.331 us/event ingest and 0.572 us/query on the combined benchmark) and
   adds zero write-time LLM calls.
