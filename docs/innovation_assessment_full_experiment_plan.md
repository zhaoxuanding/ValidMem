# Innovation Assessment and Full Experiment Plan

## One-Sentence Task

Build an extractor-agnostic update/forgetting layer for long-term agent memory
that can sit on top of official A-MEM retrieval and suppress stale, revoked, or
scope-conflicting memories without discarding valid historical evidence.

## Current Method

The current method combines three separable modules:

1. **VVM: Versioned Validity Memory**
   - stores every memory version;
   - marks records as active, superseded, or revoked;
   - filters official A-MEM candidates by current or historical query scope.

2. **Operation-aware `noop` adjudication**
   - prevents uncertain, hypothetical, future-only, or temporary mentions from
     overwriting stable memory;
   - examples: "might move next month", "temporarily helping this week".

3. **Scoped state keys**
   - separates context-limited memories such as `drink@work`, `drink@home`,
     `phone@work`, and `phone@home`;
   - allows scoped facts to coexist and be revoked independently.

## Innovation Assessment

### Strengths

The idea is publishable only if framed as **state validity management**, not as
generic timestamped retrieval.

Current high-quality memory papers show a clear gap:

- A-MEM improves dynamic memory organization with Zettelkasten-style indexing,
  linking, and memory evolution, but it does not explicitly solve stale-state
  validity as a separate module.
- LongMemEval evaluates knowledge updates and temporal reasoning, showing that
  long-term memory is more than static recall.
- Mem0 emphasizes scalable persistent memory and reports accuracy, latency, and
  token-cost gains on LoCoMo, which sets a strong baseline style.
- Memora introduces FAMA to penalize obsolete or invalidated memory use.
- STALE directly identifies implicit conflict and state validity as an
  underexplored failure mode, with state resolution, premise resistance, and
  policy adaptation as targeted probes.

Our work aligns most strongly with Memora and STALE, but differs by proposing a
small **adapter layer** that can plug into an existing memory retriever such as
A-MEM rather than replacing the memory framework.

### What Is Actually Novel

| Component | Novelty level | Assessment |
|---|---:|---|
| VVM alone | medium-low | Versioning and active-state filtering are intuitive; not enough alone. |
| A-MEM + VVM adapter | medium | Useful because it improves an official memory framework without modifying its source. |
| `noop` adjudication | medium | Stronger if evaluated on uncertainty, temporary state, and implicit non-updates. |
| scoped state keys | medium | Strong if tested on coexistence and scoped revocation, not only toy examples. |
| extractor-agnostic design | engineering value | Helps cost and reproducibility, but not the main paper novelty. |
| stale-rate/FAMA-style evaluation | necessary | Important for credibility, but should be treated as metric alignment, not a standalone contribution. |

### Main Risk

The current evidence is too small and templated. A reviewer could reasonably say
the method is a deterministic schema over synthetic facts. To avoid this, the
full experiment must show:

- transfer from templated synthetic data to public memory benchmarks;
- gains over at least one official memory framework and one simple strong
  retrieval baseline;
- stale-memory reduction without hiding extra oracle information;
- clear failure cases where raw retrieval finds relevant but invalid evidence.

## Current Evidence

| Experiment | Baseline | Best variant | Effect |
|---|---|---|---|
| Official A-MEM smoke | raw A-MEM accuracy `0.5556`, stale `0.2222` | A-MEM+VVM accuracy `1.0000`, stale `0.0000` | validates post-retrieval validity filtering |
| Rule extraction small sample | raw A-MEM accuracy `0.5185`, stale `0.2593` | A-MEM+VVM accuracy `1.0000`, stale `0.0000` | shows the main signal does not require Qwen |
| Hard state slice | VVM basic accuracy `0.5556`, stale `0.2222` | VVM+noop+scoped accuracy `1.0000`, stale `0.0000` | isolates two state-adjudication modules |
| Controlled mixed pilot | raw A-MEM accuracy `0.6444`, stale `0.1889` | A-MEM+VVM+noop+scoped accuracy `1.0000`, stale `0.0000` | validates independent `noop` and `scoped` ablations over 45 cases / 90 queries |

## Full Experiment Plan

### Stage 1: Scaled Controlled Benchmark

Goal:

- prove module behavior beyond tiny examples while staying zero-cost.

Data:

- 1,000-5,000 synthetic cases;
- 5 random seeds;
- scenario families:
  - direct update;
  - explicit revocation;
  - multi-update;
  - stable fact;
  - uncertain future;
  - temporary exception;
  - scoped coexistence;
  - scoped revocation;
  - correction with negation;
  - cross-attribute invalidation.

Baselines:

- append-only;
- latest-only;
- vector/RAG-only with MiniLM;
- official A-MEM raw;
- A-MEM+VVM;
- A-MEM+VVM+noop;
- A-MEM+VVM+scoped;
- A-MEM+VVM+noop+scoped.

Metrics:

- accuracy;
- current accuracy;
- historical `as_of` accuracy;
- stale rate;
- invalid evidence rate;
- active memory count;
- retrieval latency;
- memory growth.

Go/no-go:

- the combined method must reduce stale rate by at least 50% over raw A-MEM;
- current accuracy must not drop versus latest-only;
- historical accuracy must outperform latest-only.

Status:

- implemented `scripts/make_controlled_benchmark.py`;
- ran 45 cases / 90 queries across 9 scenarios;
- raw A-MEM: accuracy `0.6444`, stale `0.1889`;
- A-MEM+VVM+noop+scoped: accuracy `1.0000`, stale `0.0000`;
- structured latest-only has current accuracy `1.0000` but historical accuracy
  only `0.1429`, confirming the need to preserve history.
- extended to a 5-seed sweep with 900 cases / 1800 queries total;
- raw A-MEM mean accuracy/stale: `0.6122 +/- 0.0155` / `0.1878 +/- 0.0085`;
- A-MEM+VVM+noop+scoped mean accuracy/stale: `1.0000 +/- 0.0000` /
  `0.0000 +/- 0.0000`.

### Stage 2: Noisy Natural-Language Robustness

Goal:

- separate memory-state contribution from templated rule parsing.

Data:

- paraphrased version of Stage 1 using 3-5 templates per scenario;
- add implicit updates and ambiguous wording;
- keep gold fields for evaluation but do not expose them to non-gold extractors.

Extractors:

- `rule`;
- `gold`;
- optional local small model;
- optional cached API sample only if needed.

Metrics:

- extraction field accuracy;
- downstream task accuracy;
- stale rate;
- per-scenario failure taxonomy.

Go/no-go:

- with imperfect extraction, VVM+noop+scoped should still reduce stale rate;
- if rule extraction fails too much, report rule as a smoke extractor and use
  gold/public labels for algorithmic claims.

Status:

- implemented a `stress` surface in `scripts/make_controlled_benchmark.py`;
- on the 90-case stress set, rule extraction quality drops to event `0.77` and
  query `0.71`, with the full method at only `0.3444` accuracy;
- on the same 90-case stress set, gold extraction keeps the full method at
  `1.0000` accuracy and `0.0000` stale rate;
- added a 9-scenario Qwen stress probe and a full 27-case Qwen stress run with
  `qwen-plus`;
- Qwen plus a text-level noop-marker guard reached scoped event/query extraction
  quality `1.0000` / `1.0000` on the full 27-case stress set;
- Qwen-based full method reached `1.0000` accuracy and `0.0000` stale rate on
  the full 27-case stress set;
- scaled Qwen to a cached 45-case subset of `data/controlled_stage2_stress_90.jsonl`;
- Qwen scoped event/query extraction stayed at `1.0000` / `1.0000`, and the
  full method stayed at `1.0000` accuracy and `0.0000` stale rate;
- decision: extraction robustness remains the next bottleneck, but Qwen is now
  a viable cached extractor for noisy-language validation.

### Stage 3: Public Benchmark Transfer

Primary target: **LongMemEval**

Reason:

- public code and data are available;
- it explicitly includes `knowledge-update`, temporal reasoning, and abstention;
- it provides evidence session labels for retrieval evaluation.

Plan:

- retrieval/evidence-only runs are complete for `knowledge-update` and
  `temporal-reasoning`;
- BM25 and hybrid are the strongest LongMemEval evidence baselines on the full
  211-question subset;
- add reader QA only after freezing retrieval inputs and cost accounting.

Metrics:

- evidence recall@k;
- stale evidence rate;
- QA accuracy if using a reader;
- abstention correctness;
- token cost and latency.

Secondary target: **LoCoMo**

Reason:

- widely used by Mem0 and memory-system papers;
- tests very long multi-session conversation memory.

Plan:

- retrieval/evidence-only run is complete on 10 conversations / 1542 QA pairs;
- raw A-MEM reaches `0.6141` Recall@any but has `0.1743` stale recall;
- recency re-ranking lowers stale recall to `0.1367` while reducing Recall@any
  to `0.5921`;
- report evidence hit rate and stale recall separately from final answer quality.

Tertiary target: **MemoryAgentBench / Memora / STALE**

Reason:

- MemoryAgentBench includes selective forgetting as a core competency;
- Memora/FAMA and STALE are closest to our problem framing.

Plan:

- use these if public data/code is available and stable;
- prioritize subsets about invalidated memories, implicit conflict, and
  state-aware queries.

### Stage 4: Strong Baseline Comparison

Required baselines:

- raw A-MEM official code;
- A-MEM + our modules;
- Mem0 OSS if installation is stable;
- simple vector RAG with identical embeddings and top-k;
- full-context baseline where context length allows;
- latest-only and append-only as diagnostic baselines.

Fairness controls:

- same event stream and query set;
- same top-k;
- same embedding model when comparing retrieval methods;
- same reader model and prompt for QA;
- same judge model and prompt if using LLM judging;
- no hidden gold fields except in explicitly labeled oracle ablations;
- report latency, token cost, and memory size.

### Stage 5: Paper Tables

Main table:

| Method | Accuracy | Current Acc. | Historical Acc. | Stale Rate | Invalid Evidence | Cost |
|---|---:|---:|---:|---:|---:|---:|
| A-MEM raw | | | | | | |
| A-MEM+VVM | | | | | | |
| A-MEM+VVM+noop | | | | | | |
| A-MEM+VVM+scoped | | | | | | |
| A-MEM+VVM+noop+scoped | | | | | | |
| Mem0 OSS | | | | | | |
| Vector RAG | | | | | | |
| Full context | | | | | | |

Ablation table:

| VVM | Noop | Scoped | Accuracy | Stale Rate | Main Failure Removed |
|---|---|---|---:|---:|---|
| no | no | no | | | stale retrieval |
| yes | no | no | | | revoked/superseded memories |
| yes | yes | no | | | temporary/uncertain false updates |
| yes | yes | yes | | | scoped coexistence/revocation |

Failure-analysis table:

- stale but semantically relevant retrieval;
- false update from temporary or hypothetical statement;
- scoped fact collapsed into base fact;
- premise-resistance failure;
- missing evidence;
- extractor error.

## Recommended Paper Claim

Do not claim a new general-purpose memory framework. Claim:

> Existing long-term memory systems retrieve relevant memories but often lack an
> explicit state-validity layer. A lightweight adapter combining versioned
> validity filtering, noop-aware state adjudication, and scoped state keys can
> reduce stale-memory use while preserving historical evidence, and can be
> attached to official memory frameworks such as A-MEM.

## Compute and Cost

Default:

- no local GPU needed;
- use CPU MiniLM embeddings and ChromaDB;
- use rule/gold extraction for development;
- avoid paid API calls.

Optional:

- small cached API run for sanity check;
- rented GPU only if running a local open-weight reader model through vLLM for
  full QA experiments.

## Immediate Next Tasks

1. Freeze the current result set as the completed local validation package.
2. Add reader QA only if preparing a submission-level experiment section.
3. Add Mem0 OSS or another memory-framework baseline only after the reader QA
   path is stable.
4. Use the fallback literature-search route only if reader QA fails to preserve
   the controlled/stress improvements or if stronger novelty is required.

## References Checked

- A-MEM: `https://arxiv.org/abs/2502.12110`
- LongMemEval: `https://arxiv.org/abs/2410.10813`
- LoCoMo: `https://arxiv.org/abs/2402.17753`
- Mem0: `https://arxiv.org/abs/2504.19413`
- MemoryAgentBench: `https://arxiv.org/abs/2507.05257`
- Memora/FAMA: `https://arxiv.org/abs/2604.20006`
- STALE/CUPMem: `https://arxiv.org/abs/2605.06527`
