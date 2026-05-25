# EvoForget Memory

Lightweight research scaffold for studying update and forgetting in long-term
LLM-agent memory.

The project focuses on a low-GPU, API-friendly paper direction:

> Can an agent memory system keep useful old evidence while suppressing stale,
> conflicting, or revoked memories during long-horizon conversations?

## Current Scope

- Synthetic benchmark for evolving user facts.
- Append-only memory baseline.
- Versioned memory baseline with conflict-aware supersession.
- Official A-MEM candidate-retrieval adapter.
- Extractor interface with zero-cost `rule`/`gold` paths and optional Qwen API
  parsing.
- State-adjudication modules for `noop` operations and scoped state keys.
- Validity Propagation Graph for cross-key invalidation, such as invalidating
  derived `nearest_airport` memories after `city` changes.
- Metrics for current-answer accuracy, stale evidence use, and memory size.

## Why This Is Paperable

Recent agent-memory benchmarks increasingly include evolving facts, outdated
memories, and selective forgetting, but many systems still treat memory as a
flat retrieval problem. This project targets that gap with a small, auditable
framework that can be scaled from synthetic tests to public benchmarks such as
LongMemEval, LoCoMo, MemoryAgentBench, Memora, and MEME.

## External Dependencies

Public benchmark datasets and third-party code are **not** included in this repo.
Download them separately into `external/`:

| Resource | Source | Target Path |
|---|---|---|
| LongMemEval | <https://github.com/xiaowu0162/LongMemEval> | `external/longmemeval/` |
| LoCoMo | <https://github.com/snap-research/LoCoMo> | `external/locomo/` |
| A-MEM (official) | <https://github.com/WujiangXuAgentic/A-mem> | `external/A-mem-main/` |

```powershell
# LongMemEval — clone and copy the cleaned subset
git clone https://github.com/xiaowu0162/LongMemEval.git external/longmemeval

# LoCoMo — download locomo10.json
# See https://github.com/snap-research/LoCoMo for access instructions

# A-MEM — clone the official implementation
git clone https://github.com/WujiangXuAgentic/A-mem.git external/A-mem-main
```

## Quick Start

```powershell
python scripts/make_synthetic_benchmark.py --out data/synthetic_updates.jsonl
python scripts/run_baselines.py --data data/synthetic_updates.jsonl --out results/baseline_metrics.json
```

The current scripts use only Python standard library modules.

Small-sample gate:

```powershell
python scripts/make_synthetic_benchmark.py --out data/synthetic_small.jsonl --examples-per-scenario 20 --seed 7
python scripts/run_baselines.py --data data/synthetic_small.jsonl --out results/small_sample_metrics.json
```

Official A-MEM smoke:

```powershell
python scripts/make_synthetic_benchmark.py --out data/synthetic_amem_smoke.jsonl --examples-per-scenario 3 --seed 11
python scripts/run_official_amem_vvm_small.py --data data/synthetic_amem_smoke.jsonl --out results/official_amem_vvm_smoke.json --k 5
```

Extraction-noise gate:

```powershell
python scripts/make_synthetic_benchmark.py --out data/synthetic_extraction_rule_small.jsonl --examples-per-scenario 3 --seed 29
python scripts/run_extraction_noise_validation.py --data data/synthetic_extraction_rule_small.jsonl --out results/extraction_noise_rule_small.json --extractor rule --k 5
```

State-adjudication hard-slice gate:

```powershell
python scripts/make_state_adjudication_benchmark.py --out data/state_adjudication_hard.jsonl
python scripts/run_state_adjudication_validation.py --data data/state_adjudication_hard.jsonl --out results/state_adjudication_hard_rule.json --extractor rule --k 5
```

Current validated improvements:

| Improvement | Evidence |
|---|---|
| VVM post-retrieval validity filtering | official A-MEM smoke: accuracy `0.5556 -> 1.0000`, stale rate `0.2222 -> 0.0000` |
| Operation-aware `noop` adjudication | hard-slice ablation: VVM basic `0.5556` accuracy to VVM+noop `0.7778`, stale rate `0.2222 -> 0.0000` |
| Scoped state keys | hard-slice ablation: VVM+noop `0.7778` accuracy to VVM+noop+scoped `1.0000` |

The default commands do not call paid APIs. Qwen remains available through
`--extractor qwen` for a small cached sanity check, but it is no longer required
for the main research loop.

Controlled Stage 1 pilot:

```powershell
python scripts/make_controlled_benchmark.py --out data/controlled_stage1_mixed_45.jsonl --examples-per-scenario 5 --seed 31 --surface mixed
python scripts/run_state_adjudication_validation.py --data data/controlled_stage1_mixed_45.jsonl --out results/controlled_stage1_mixed_45_rule.json --extractor rule --k 5
```

The combined method reached `1.0000` accuracy and `0.0000` stale rate over 45
cases / 90 queries, while raw A-MEM had `0.6444` accuracy and `0.1889` stale
rate.

Controlled multi-seed sweep:

- 5 seeds
- 900 cases / 1800 queries total
- raw A-MEM: `0.6122 +/- 0.0155` accuracy, `0.1878 +/- 0.0085` stale rate
- A-MEM+VVM+noop+scoped: `1.0000 +/- 0.0000` accuracy, `0.0000 +/- 0.0000`
  stale rate

Stress-surface diagnostic:

- rule extractor full method on 90 cases / 180 queries: `0.3444` accuracy
- gold extractor full method on 90 cases / 180 queries: `1.0000` accuracy
- conclusion: the next bottleneck is robust extraction, not the memory-state
  modules.

Qwen stress validation:

- dataset: `data/controlled_stage2_stress_90.jsonl`
- 45-case cached Qwen subset / 95 queries across the first stress scenarios
- Qwen scoped extraction quality: event all-fields `1.0000`, query all-fields
  `1.0000`
- raw A-MEM: `0.5158` accuracy, `0.2000` stale rate
- A-MEM+VVM+noop+scoped: `1.0000` accuracy, `0.0000` stale rate
- decision: Qwen plus the noop-marker guard is now a useful cached extractor for
  the next noisy-language validation step.

Public transfer checks:

- LoCoMo retrieval: raw A-MEM `0.6141` Recall@any with `0.1743` stale recall;
  recency re-ranking lowers stale recall to `0.1367` with some recall loss.
- LongMemEval full retrieval subset: hybrid `0.9763` Recall@any and BM25
  `0.9716` Recall@any, making lexical/hybrid retrieval the strong public
  baseline for future reader QA experiments.

Reader QA and framework checks:

- Controlled stress reader QA: with the same `qwen-plus` reader, raw A-MEM and
  BM25 evidence reach `0.9778` accuracy, while VVM+noop+scoped evidence reaches
  `1.0000` and cuts average evidence size from `74.4` to `28.8` characters.
- Mem0 framework comparison on an 18-case balanced subset: `mem0_infer` reaches
  `0.9444` accuracy, with current accuracy `1.0000` but historical `as_of`
  accuracy `0.8571`; A-MEM+VVM+noop+scoped remains `1.0000`.
- LongMemEval knowledge-update reader QA is still diagnostic: high evidence
  recall does not yet translate to strong exact/F1 with the simple reader prompt.

Validity Propagation Graph:

- Dependency-and-preservation sweep: 360 cases / 840 queries across 5 seeds,
  official A-MEM retrieval with `k=5`, gold structured events and queries.
- Same-key recency and `A-MEM+VVM+noop+scoped`: `0.7143` accuracy and
  `0.2857` stale rate.
- Broad invalidation reaches `0.8571` accuracy but over-forgets preservation
  cases, so the benchmark is not solved by simply deleting more state.
- `A-MEM+VVM+VPG`: `1.0000` accuracy and `0.0000` stale rate.
- VPG handles parent-state invalidation (`city -> nearest_airport/timezone`,
  `project -> project_channel`) and base revoke propagation (`phone` ->
  `phone@work`, `phone@home`) while preserving historical `as_of` answers.
