# Paper Assessment: Forgetting and Update in Agent Memory

## Verdict

This is now a solid local-validation package for a low-workload, single-person
paper if the scope is kept narrow. The promising framing is not generic
forgetting, but:

> versioned, evidence-grounded memory update for evolving and conflicting facts
> in long-term LLM agents.

## Why It Is Viable

1. **Clear recent demand**: New memory benchmarks explicitly test evolving facts,
   selective forgetting, obsolete memories, and long-horizon update behavior.
2. **Low compute**: Most experiments can be done with API models, SQLite/JSONL,
   and retrieval logic. No local GPU is required.
3. **Measurable contribution**: Accuracy alone is weak; stale-evidence rate,
   evidence support, conflict resolution, and token cost give a stronger story.
4. **Agent-friendly workflow**: Dataset generation, ablation runs, table
   creation, and failure analysis are easy to delegate to coding/research agents.

## Main Risk

The idea is too incremental if it is presented as "add timestamp and retrieve
latest". The current evidence is stronger because it isolates four modules:
VVM, noop adjudication, scoped state keys, and the Validity Propagation Graph.
For a submission-level paper, the remaining risk is public end-to-end transfer
rather than local module validity.

Before broad claims, the project still needs at least one of:

- a targeted benchmark split for evolving/conflicting/revoked memories;
- a versioned memory policy that exposes why an old memory was suppressed;
- evidence-grounded metrics that catch stale but semantically similar retrieval;
- comparison against flat vector memory, full-context, and an existing memory
  framework.

## Recommended Claim

Long-term agent memory should not be treated as append-only retrieval. A compact
state-validity graph adapter can reduce stale evidence use while preserving
historical answers. In the current validation, A-MEM+VVM+noop+scoped reaches
`1.0000` accuracy and `0.0000` stale rate on 900 controlled cases and on stress
phrasing when extraction is correct. VPG further fixes cross-key dependency
invalidation and preservation, reaching `1.0000` accuracy and `0.0000` stale
rate on 360 cases where same-key recency/VVM remains at `0.7143` / `0.2857`
and broad invalidation reaches `0.8571` but over-forgets preservation cases.

## Current Evidence Level

- Enough for internal project completion and a workshop-style method draft.
- Not yet enough for a strong main-conference claim without reader QA or a
  stronger public benchmark comparison.
- Innovation is adequate if framed as a state-validity adapter with separable
  ablations, not as a general memory framework.
- Experiment volume is now adequate for local validation: 900 controlled cases,
  90 stress gold/rule cases, 45 cached Qwen stress cases, LoCoMo retrieval, and
  LongMemEval retrieval baselines.
- Reader QA and framework baselines are now partially covered: controlled Qwen
  reader QA supports the adapter claim, and Mem0 infer gives a stronger external
  memory-system baseline. Public LongMemEval reader QA is still weak and should
  be treated as diagnostic rather than submission-ready.

## First Paper Shape

- **Problem**: Agents accumulate stale or contradictory memories over time.
- **Method**: Versioned memory records, conflict links, supersession states, and
  query-time filtering.
- **Benchmark**: Synthetic evolving-fact suite first; then public benchmark
  subsets with update/forgetting behavior.
- **Metrics**: current answer accuracy, stale support rate, unsupported answer
  rate, evidence recall, token cost, memory growth.
- **Baselines**: append-only, latest-only, vector-only, full-context, and
  versioned-forgetting.
