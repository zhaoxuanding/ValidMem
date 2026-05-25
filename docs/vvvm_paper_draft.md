# EvoForget: A State-Validity Graph Adapter for Long-Term Agent Memory under Evolving User Facts

**Status:** Complete paper draft for internal review
**LaTeX:** `paper/main.tex` | **BibTeX:** `paper/references.bib`

---

## Abstract

Long-term memory for LLM agents often treats memory as a flat retrieval problem, accumulating stale, contradictory, or revoked facts over extended conversations. We present EvoForget, a state-validity graph adapter that attaches to an existing memory retriever—official A-MEM—and adds four lightweight modules: Versioned Validity Memory (VVM), `noop` adjudication, scoped state keys, and a Validity Propagation Graph (VPG). VVM suppresses superseded or revoked evidence while preserving historical `as_of` answers. `noop` adjudication prevents uncertain, hypothetical, or temporary statements from overwriting stable state. Scoped state keys allow context-specific facts (e.g., `phone@work` vs. `phone@home`) to coexist and be revoked independently. VPG extends same-key version chains into typed cross-key invalidation, so parent-state changes such as `city` updates can invalidate derived memories such as `nearest_airport`. On a controlled benchmark of 900 cases (1,800 queries), VVM+`noop`+scoped improves accuracy from 0.6122 to 1.0000. On a dependency-and-preservation benchmark of 360 cases (840 queries), same-key recency/VVM reaches 0.7143 accuracy, broad invalidation reaches 0.8571 but over-forgets preservation cases, and VPG reaches 1.0000 with 0.0000 stale rate. Stress tests show that extraction quality, not state-validity logic, is the current bottleneck.

---

## 1. Introduction

LLM agents increasingly need persistent long-term memory to maintain user context across sessions. However, most current memory architectures treat memory as an append-only retrieval problem: they store observations and retrieve semantically similar items at query time, without tracking whether stored facts have been superseded, revoked, or were never meant to be treated as stable state.

This creates **state staleness**: the retriever returns a fact that was once true but is no longer valid given subsequent updates, corrections, or revocations.

We introduce **EvoForget**, a state-validity graph adapter designed to attach to an existing memory retriever without modifying it. The adapter consumes the same candidate memories returned by the upstream retriever and applies four lightweight state-validity modules:

1. **Versioned Validity Memory (VVM):** version chains with active/inactive flags and supersession links.
2. **`noop` adjudication:** classifies uncertain, hypothetical, temporary, and future-only statements as non-updates.
3. **Scoped state keys:** extends state keys to include context scope, allowing coexistence and independent revocation.
4. **Validity Propagation Graph (VPG):** adds typed dependency edges between keys, so parent-state updates can invalidate derived child memories and base revokes can propagate to scoped children.

**Contributions:**
- A lightweight, separable post-retrieval adapter improving memory-state validity on top of A-MEM
- Four independently motivated modules, including VPG for dependency-level invalidation beyond same-key versioning
- A systematic diagnostic separating extraction quality from memory-state logic
- Public benchmark retrieval baselines and a framework comparison

---

## 2. Related Work

### Agent Memory Architectures
- **MemGPT / Letta:** Virtual context management, OS-like memory paging
- **A-MEM:** Agentic memory with ChromaDB + link structures + neighbor expansion
- Limitation: these focus on retrieval quality, not on whether retrieved memories are still valid

### Memory Update and Forgetting
- **LoCoMo, LongMemEval, MemoryAgentBench:** Benchmarks testing evolving facts and forgetting
- Existing approaches: recency re-ranking (conflates temporal order with validity) or full system replacement (hard to isolate gains)
- Our approach: separable state-validity graph adapter with four independent mechanisms

### Versioned and Factual Memory
- Temporal knowledge graphs and knowledge base construction have explored versioned facts
- **Mem0:** Production memory system with LLM-driven update/deduplication. Stronger baseline but uses extra LLM calls at write time (not cost-matched)

---

## 3. Method

### Architecture

```
Query → Official A-MEM → Candidates(1..k)
     → VVM filter → active only
     → noop adjudication → stable only
     → scoped key match → context-aligned only
     → Answer
```

The upstream retriever is unmodified. Four lightweight state-validity modules filter candidates before answer generation.

### 3.1 Versioned Validity Memory (VVM)

Every ingested event creates a record with:
- `active` boolean flag
- `superseded_by` pointer to replacing memory ID
- Full event payload

**Current query:** returns only the most recent `upsert` with `active=True`.
**As-of query:** returns the latest `upsert` record with `timestamp ≤ τ` not followed by a `revoke` before τ.

Key properties: (a) superseded facts never returned for current queries; (b) revoked facts never returned for any query; (c) historical queries get time-accurate answers.

### 3.2 Noop Adjudication

Not every statement is a factual update:

| Utterance | Problem |
|---|---|
| "I *might* move to Chicago next month" | Uncertain |
| "I'm *temporarily* helping the Omega project" | Temporary |
| "Next month I'll switch to a new phone" | Future-only |
| "I *may* have said Boston but I meant Seattle" | Hypothetical |

`noop` adjudication adds a third operation type. `noop` events are stored in the retriever index but always marked `active=False` and never supersede any record.

Classification: rule-based hedge/temporariness/future marker detection, or LLM extraction with explicit `noop` support + deterministic post-check.

### 3.3 Scoped State Keys

Standard key: `(entity, base_attribute)` — one active value per attribute.
Scoped key: `(entity, attribute@scope)` — context-specific facts coexist independently.

| Base Key | Scoped Keys |
|---|---|
| `drink` | `drink@work = coffee`, `drink@home = tea` |
| `phone` | `phone@work = 555-1000`, `phone@home = 555-2000` |

Enables: scoped coexistence, scoped revocation (forget `phone@work` keeps `phone@home`), and per-scope historical queries.

### 3.4 Validity Propagation Graph

Same-key versioning cannot invalidate memories whose validity depends on a
different parent key. VPG adds typed dependency edges between state keys:

| Parent key | Child keys |
|---|---|
| `city` | `nearest_airport`, `timezone` |
| `project` | `project_channel`, `project_manager` |
| base revoke | scoped children with the same base attribute |

When a parent key is updated or revoked, VPG marks older active child records
inactive and links them to the parent event through `superseded_by`. Later child
updates remain valid, and historical `as_of` queries still recover old child
states.

### 3.5 Integration with A-MEM

- Official A-MEM as candidate retriever (`all-MiniLM-L6-v2`, Ollama `llama3`)
- Memory processing disabled to isolate retrieval from LLM summarization
- `k=5` for all methods
- EvoForget operates on A-MEM's retrieved candidates as a post-filter

---

## 4. Experimental Setup

### 4.1 Controlled Synthetic Benchmark

Nine scenarios, 20 examples each, 5 seeds = 900 cases, 1,800 queries:

| Scenario | What It Tests |
|---|---|
| `stable` | Facts that never change (control) |
| `direct_update` | Explicit update of a stated fact |
| `explicit_correction` | Correction of a previously stated fact |
| `multi_update` | Multiple changes across conversation |
| `revoke` | Explicit forgetting/removal |
| `noop_temporary` | Temporary exception, stable value unchanged |
| `noop_uncertain` | Uncertain/hypothetical statement |
| `scoped_coexist` | Context-specific facts that should coexist |
| `scoped_revoke` | Revoking one scoped fact, keeping another |

### 4.2 Stress Diagnostic

90 cases with freer, colloquial phrasing. Three extractors: rule (deterministic regex), gold (ground-truth fields), Qwen (`qwen-plus` with cache).

### 4.3 Dependency Propagation Benchmark

Six scenario families test cross-key invalidation and preservation:
`city_dependency_invalidation`, `city_dependency_refresh`,
`project_dependency_invalidation`, `global_revoke_scoped`,
`non_dependency_preservation`, and `scoped_revoke_preservation`. The benchmark
has 360 cases / 840 queries across 5 seeds, with gold structured events and
official A-MEM retrieval (`k=5`).

### 4.4 Public Benchmarks

- **LoCoMo:** 10 conversations, 1,542 QA pairs (A-MEM retrieval)
- **LongMemEval:** 211 QA pairs (BM25, Dense, Hybrid, Recency retrieval)

### 4.5 Metrics

**Primary:** current accuracy, as-of accuracy, stale rate
**Secondary:** accuracy, active memory count, evidence size

### 4.6 Baselines

Append-only, latest-only, versioned (standalone), raw A-MEM, A-MEM+VVM, A-MEM+VVM+noop, A-MEM+VVM+scoped, A-MEM+VVM+noop+scoped, A-MEM+VPG

### 4.7 Framework Comparison

Mem0 `raw` (no LLM pipeline) and Mem0 `infer=True` (with LLM update pipeline). Note: Mem0 infer adds hidden LLM calls per write — not cost-matched.

---

## 5. Results

### 5.1 Controlled Benchmark (900 cases, 1,800 queries)

| Method | Accuracy | Current Acc | As-of Acc | Stale Rate |
|---|---|---|---|---|
| raw A-MEM | 0.6122 ±0.0155 | 0.7000 ±0.0161 | 0.4743 ±0.0172 | 0.1878 ±0.0085 |
| + VVM | 0.7778 | 0.6364 | 1.0000 | 0.0856 ±0.0023 |
| + VVM + noop | 0.8889 ±0.0000 | 0.8182 ±0.0000 | 1.0000 | 0.0000 |
| + VVM + scoped | 0.8889 ±0.0000 | 0.8182 ±0.0000 | 1.0000 | 0.0856 ±0.0023 |
| **+ VVM + noop + scoped** | **1.0000** | **1.0000** | **1.0000** | **0.0000** |

### 5.2 Per-Scenario Breakdown

| Scenario | Raw A-MEM | +VVM | +VVM+noop | +VVM+scoped | +V+N+S |
|---|---|---|---|---|---|
| stable | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| direct_update | 0.4050 ±0.057 | **1.0000** | 1.0000 | 1.0000 | 1.0000 |
| explicit_correction | 0.5000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 |
| multi_update | 0.3267 ±0.042 | **1.0000** | 1.0000 | 1.0000 | 1.0000 |
| revoke | 0.4550 ±0.027 | **1.0000** | 1.0000 | 1.0000 | 1.0000 |
| noop_temporary | 0.9700 ±0.027 | 0.0000 | **1.0000** | 0.0000 | 1.0000 |
| noop_uncertain | 1.0000 | 0.0000 | **1.0000** | 0.0000 | 1.0000 |
| scoped_coexist | 0.6750 ±0.040 | 0.5000 | 0.5000 | **1.0000** | 1.0000 |
| scoped_revoke | 0.6667 | 0.6667 | 0.6667 | **1.0000** | 1.0000 |

**Module effects:**
- **VVM** → fixes direct_update, explicit_correction, multi_update, revoke (stale retrieval)
- **noop** → fixes noop_temporary, noop_uncertain (false updates from uncertain text)
- **scoped** → fixes scoped_coexist, scoped_revoke (context-specific state isolation)
- **Combined** → fixes all nine scenarios

### 5.3 Factorial Ablation

| Configuration | Accuracy | Δ Accuracy | Δ Stale |
|---|---|---|---|
| Raw A-MEM | 0.6122 | — | — |
| + VVM | 0.7778 | +0.1656 | −0.1022 |
| + VVM + noop | 0.8889 | +0.2767 | −0.1878 |
| + VVM + scoped | 0.8889 | +0.2767 | −0.1022 |
| + VVM + noop + scoped | 1.0000 | +0.3878 | −0.1878 |

### 5.4 Stress Test: Extraction Bottleneck

| Extractor | Method | Queries | Accuracy | Stale Rate |
|---|---|---|---|---|
| **Rule** (ev=0.77, q=0.71) | raw A-MEM | 180 | 0.3556 | 0.0833 |
| | + VVM | 180 | 0.3444 | 0.0000 |
| | + VVM + noop | 180 | 0.3444 | 0.0000 |
| | + VVM + scoped | 180 | 0.3444 | 0.0000 |
| | full adapter | 180 | 0.3444 | 0.0000 |
| **Gold** (ev=1.00, q=1.00) | raw A-MEM | 180 | 0.5056 | 0.2167 |
| | + VVM | 180 | 0.7778 | 0.1111 |
| | + VVM + noop | 180 | 0.8889 | 0.0000 |
| | + VVM + scoped | 180 | 0.8889 | 0.1111 |
| | **full adapter** | **180** | **1.0000** | **0.0000** |
| **Qwen** (ev=1.00, q=1.00) | raw A-MEM | 95 | 0.5158 | 0.2000 |
| | + VVM | 95 | 0.9474 | 0.0526 |
| | + VVM + noop | 95 | 1.0000 | 0.0000 |
| | + VVM + scoped | 95 | 0.9474 | 0.0526 |
| | **full adapter** | **95** | **1.0000** | **0.0000** |

**Key insight:** When extraction is correct (gold or Qwen), the method returns to perfect accuracy on the tested stress slice. The bottleneck is extraction, not state-validity logic.

### 5.5 Public Benchmark Retrieval

**LoCoMo (1,542 QA pairs, k=5):**

| Method | Recall@any | Recall@frac | MRR | StaleRecall |
|---|---|---|---|---|
| raw A-MEM | 0.6141 | 0.5298 | 0.4718 | 0.1743 |
| recency | 0.5921 | 0.5103 | 0.3844 | 0.1367 |

**LongMemEval (211 QA pairs, k=5):**

| Method | Recall@any | Recall@frac | MRR |
|---|---|---|---|
| BM25 | 0.9716 | 0.9142 | 0.9126 |
| Dense | 0.9431 | 0.8439 | 0.8184 |
| Hybrid | 0.9763 | 0.9215 | 0.8852 |
| Recency | 0.2701 | 0.1428 | 0.1248 |

### 5.6 Reader QA and Mem0 Comparison

**Controlled Stress Reader QA (45 cases, 90 queries, qwen-plus reader):**

| Evidence | Accuracy | Current | As-of | Stale | Avg Ev | Empty |
|---|---|---|---|---|---|---|---|
| raw A-MEM | 0.9778 | 0.9636 | 1.0000 | 0.0222 | 74.4 | 0.0000 |
| **VVM+noop+scoped** | **1.0000** | **1.0000** | **1.0000** | **0.0000** | **28.8** | 0.1111 |
| BM25 | 0.9778 | 0.9636 | 1.0000 | 0.0222 | 74.4 | 0.0000 |
| full context | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 74.4 | 0.0000 |

On 11.1% of VVM-filtered queries the evidence set is empty; these are cases where the adapter correctly identifies no active evidence supports a non-null answer, so evaluation records a null answer without calling the reader.

VVM-filtered evidence achieves 1.0000 accuracy while reducing evidence size by 61\%. On 11.1\% of queries, the filtered evidence set is empty because the adapter correctly identifies that no active fact matches the query.

**Framework Comparison (18 balanced cases, 36 queries):**

| Method | Accuracy | Current | As-of | Stale | Avg Evidence |
|---|---|---|---|---|---|
| raw A-MEM | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 74.1 |
| **A-MEM + adapter** | **1.0000** | **1.0000** | **1.0000** | **0.0000** | **28.6** |
| Mem0 raw | 0.9722 | 0.9545 | 1.0000 | 0.0278 | 74.1 |
| Mem0 infer | 0.9444 | 1.0000 | 0.8571 | 0.0000 | 111.9 |

Mem0 infer reaches strong current accuracy (1.0000) but loses historical as-of accuracy (0.8571). The VVM adapter keeps explicit history with less evidence. Mem0 infer uses additional LLM calls during memory writes — not cost-matched.

### 5.7 Validity Propagation Graph

Dependency-and-preservation benchmark, 360 cases / 840 queries across 5 seeds:

| Method | Accuracy | Current Acc | As-of Acc | Stale Rate |
|---|---:|---:|---:|---:|
| raw A-MEM | 0.5952 +/- 0.0100 | 0.4562 +/- 0.0138 | 0.7806 +/- 0.0162 | 0.3083 +/- 0.0069 |
| key-recency | 0.7143 | 0.5000 | 1.0000 | 0.2857 |
| VVM+noop+scoped | 0.7143 | 0.5000 | 1.0000 | 0.2857 |
| broad invalidation | 0.8571 | 0.7500 | 1.0000 | 0.0000 |
| **VPG** | **1.0000** | **1.0000** | **1.0000** | **0.0000** |

Interpretation: the original adapter preserves historical answers but cannot
invalidate derived child keys after parent-state changes. Broad invalidation
fixes stale dependency cases but erases unrelated or separately scoped active
facts. VPG fixes this architecture-level gap by propagating invalidity along
explicit typed edges.

### 5.8 LongMemEval Reader QA (Diagnostic Only)

| Retrieval | Exact | Token F1 | Contains Gold | R@any |
|---|---|---|---|---|
| BM25 | 0.2000 | 0.2427 | 0.2333 | 1.0000 |
| Dense | 0.2333 | 0.2731 | 0.2333 | 0.9667 |
| Hybrid | 0.2000 | 0.2398 | 0.2000 | 1.0000 |
| Recency | 0.1000 | 0.1133 | 0.1000 | 0.3667 |

Despite high evidence recall, exact/F1 remain low. These results are diagnostic — they reflect a simple reader prompt and scoring, not the adapter's limitation.

---

## 6. Discussion

### What the Results Show

1. **The adapter works when extraction is correct.** On 900 controlled cases and 90 gold-extracted stress cases, VVM+noop+scoped achieves 1.0000 accuracy and 0.0000 stale rate. This is not a SOTA claim — the benchmark is synthetic — but it demonstrates that the original three modules together can solve all nine tested failure categories.

2. **Each module has a distinct job.** Per-scenario breakdown and factorial ablation confirm zero overlap between VVM, noop, and scoped keys.

3. **The bottleneck is extraction, not state logic.** Rule extraction fails on stress; gold/Qwen extraction restores the full method to perfect accuracy on the tested stress slice. Any future end-to-end work must improve the extractor first.

### Limitations

- **Synthetic benchmark scope:** Covers nine designed scenarios with templated + mixed language. Not natural conversation.
- **Extraction dependence:** Adapter performance is gated by extraction quality.
- **Small framework comparison:** Mem0 comparison uses only 18 cases.
- **LongMemEval reader QA is diagnostic:** Simple reader prompt and scoring — not end-to-end claims.
- **No cost normalization:** Mem0 infer uses extra LLM calls at write time.

### Future Work

1. Improve extractor for noisy natural-language inputs (better prompting, fine-tuning, hybrid pipelines)
2. Test on larger public benchmark splits with improved reader QA
3. Scale Mem0 comparison with cost normalization
4. Test with retrievers beyond A-MEM (BM25, dense, hybrid)

---

## 7. Conclusion

EvoForget is a state-validity graph adapter for long-term agent memory that adds VVM, noop adjudication, scoped state keys, and VPG as lightweight modules. On 900 controlled cases, VVM+noop+scoped improves accuracy from 0.6122 to 1.0000 and eliminates stale evidence use. On 360 dependency-and-preservation cases, VPG improves same-key recency/VVM from 0.7143 accuracy and 0.2857 stale rate to 1.0000 and 0.0000, and improves over broad invalidation by preserving unrelated and separately scoped active facts. The adapter preserves historical as-of answers, prevents non-stable statements from corrupting memory, allows context-specific facts to coexist independently, and propagates invalidity across explicit state-key dependencies. It adds no LLM inference cost at write time, making it a practical addition to existing agent memory systems.

---

## Claim Boundaries (Do Not Exceed)

These constraints are derived from `docs/paper_assessment.md` and `docs/fairness_protocol.md`:

- ✓ Claim: The adapter improves controlled and stress memory-validity tasks on top of official A-MEM
- ✓ Claim: Each module has a distinct, non-overlapping role verified by ablation
- ✓ Claim: The bottleneck is extraction quality, not state-validity logic
- ✓ Claim: Mem0 infer is a stronger framework baseline but not cost-matched
- ✗ Do NOT claim SOTA
- ✗ Do NOT claim broad open-ended robustness
- ✗ Do NOT claim LongMemEval reader QA is strong (report as diagnostic)
- ✗ Do NOT claim superiority over Mem0 or other full memory systems

## References

See `paper/references.bib` for complete bibliography.

Key references:
- Zhang et al., "A-MEM: Agentic Memory for LLM Agents" (NeurIPS 2025)
- Park et al., "Generative Agents" (UIST 2023)
- Packer et al., "MemGPT: Towards LLMs as Operating Systems" (2024)
- Maharana et al., "LoCoMo" (2024)
- Li et al., "LongMemEval" (2024)
- Mem0 Team, "Mem0: The Memory Layer for Personalized AI" (2024)
