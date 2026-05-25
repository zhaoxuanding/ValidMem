# Related Methods and Fair Comparison Plan

Snapshot date: 2026-05-19.

This note records the same-task methods checked for the paper discussion and how
they can be compared fairly against EvoForget. The goal is not to claim SOTA; it
is to show that state-validity graph filtering solves a specific evolving-memory
failure under matched information, retrieval budget, and evaluation.

## Verified Related Work

| Work | Source | Same-task overlap | Fair comparison status |
|---|---|---|---|
| A-MEM: Agentic Memory for LLM Agents | https://arxiv.org/abs/2502.12110 and `external/A-mem-main` | Agentic memory retrieval, links, and evolution | Main upstream retriever; official candidate retrieval held fixed at `k=5` |
| LoCoMo | https://arxiv.org/abs/2402.17753 | Long conversational memory with evolving facts | Retrieval/stale diagnostic already run on 10 conversations / 1542 QA |
| LongMemEval | https://arxiv.org/abs/2410.10813 | Knowledge-update long-term assistant memory | Retrieval baselines and 30-question reader QA diagnostic already run |
| Mem0 | https://arxiv.org/abs/2504.19413 | Production long-term memory with LLM-driven update | 18-case same-stream framework comparison; `infer=True` marked non-cost-matched |
| MemoryAgentBench | https://arxiv.org/abs/2507.05257 | Incremental multi-turn memory interactions | Related benchmark; not directly run because task protocol differs |
| FAMA / Memora | https://arxiv.org/abs/2604.20006 | Recall-to-forgetting benchmark for personalized agents | Discussion baseline; useful for framing forgetting rather than direct adapter ablation |
| STALE | https://arxiv.org/abs/2605.06527 | Explicitly asks whether memories are no longer valid | Closest conceptual framing for stale validity; discussion baseline |
| MEME | https://arxiv.org/abs/2605.12477 | Multi-entity evolving memory evaluation | Discussion benchmark; supports multi-entity/evolving-memory motivation |

## Fairness Protocol

Reportable comparisons must hold the following constant where possible:

- same event stream and same query set;
- same structured extraction mode or explicitly separated extractor diagnostic;
- same A-MEM candidate retrieval budget (`k=5`);
- same reader model and prompt when reader QA is used;
- same random seeds across synthetic sweeps;
- no hidden future information or oracle dependency edges for baselines unless
  explicitly labeled as an oracle/diagnostic;
- cost caveats when a baseline performs extra LLM calls during memory writes.

## What We Ran

The strongest current fairness evidence is the 5-seed VPG benchmark:

| Method | Acc | Current | As-of | Stale |
|---|---:|---:|---:|---:|
| raw A-MEM | 0.5952 +/- 0.0100 | 0.4562 +/- 0.0138 | 0.7806 +/- 0.0162 | 0.3083 +/- 0.0069 |
| A-MEM key-recency | 0.7143 | 0.5000 | 1.0000 | 0.2857 |
| A-MEM + VVM + noop + scoped | 0.7143 | 0.5000 | 1.0000 | 0.2857 |
| broad invalidation | 0.8571 | 0.7500 | 1.0000 | 0.0000 |
| A-MEM + VPG | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

Interpretation:

- Same-key recency and same-key VVM are not enough because derived memories
  remain stale after parent-state changes.
- Broad invalidation is a strong "forget more" diagnostic. It fixes stale
  dependency cases but fails preservation cases by erasing unrelated or
  separately scoped active facts.
- VPG is the only tested method that fixes dependency invalidation and preserves
  non-dependent state under the same A-MEM retrieval budget.

## Original A-MEM Evolution Caveat

The official A-MEM implementation exposes optional LLM-driven memory evolution
during writes. That behavior is not cost-matched with EvoForget's deterministic
post-retrieval adapter. The main experiments therefore use official A-MEM
candidate retrieval with evolution disabled to isolate state-validity logic.

A small attempt to route default A-MEM evolution through the available
OpenAI-compatible Qwen endpoint failed in the current local network with an SSL
connection error before a valid run was produced. This is not used as a result.
If a submission needs a non-cost-matched A-MEM-evolution comparison, run it on a
stable network and report write-time LLM calls separately.

## Paper Claim Boundary

The defensible claim is:

> Under matched retrieval budget and structured extraction, EvoForget's typed
> state-validity graph eliminates stale dependency errors that raw A-MEM,
> same-key recency, same-key VVM, and broad over-forgetting do not jointly solve.

Do not claim:

- broad SOTA over all memory frameworks;
- public benchmark end-to-end superiority;
- robustness to arbitrary natural language beyond the tested extractor settings;
- cost-matched superiority over Mem0 `infer=True` or default A-MEM evolution.
