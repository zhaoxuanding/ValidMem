# Current Direction

## Project Scope

EvoForget Memory is a low-cost research scaffold for long-term agent memory
under evolving user facts. The core question is:

> Can an agent memory system retain useful historical evidence while suppressing
> stale, revoked, uncertain, or scope-conflicting memories?

The project should be framed as a state-validity graph adapter for existing
memory retrievers, not as a new full memory framework.

## Current Method

The working method now has four separable modules:

1. VVM: versioned validity memory that keeps history but filters current
   retrieval to active records.
2. Noop adjudication: prevents uncertain, hypothetical, future-only, or
   temporary statements from overwriting stable state.
3. Scoped state keys: separates context-limited states such as `drink@work` and
   `phone@home`.
4. Validity Propagation Graph (VPG): propagates invalidity across typed
   state-key dependencies, such as `city -> nearest_airport/timezone` and
   global `phone` revoke -> `phone@work` / `phone@home`.

Official A-MEM is used as the candidate retriever. The state-validity modules
run as an adapter around the retrieved candidates.

## Validated Evidence

- Controlled 5-seed benchmark: full method reaches `1.0000` accuracy and
  `0.0000` stale rate over 900 cases / 1800 queries, versus raw A-MEM at
  `0.6122` accuracy and `0.1878` stale rate.
- 90-case stress slice: rule extraction fails, but gold extraction returns the
  full method to `1.0000` accuracy and `0.0000` stale rate.
- 45-case cached Qwen stress subset: `qwen-plus` plus a text-level noop-marker
  guard reaches scoped event/query extraction quality `1.0000` / `1.0000`, and
  the full method reaches `1.0000` accuracy and `0.0000` stale rate.
- Public retrieval checks: LoCoMo shows stale retrieval pressure under raw
  A-MEM (`0.1743` stale recall), while LongMemEval shows BM25/hybrid are strong
  evidence-retrieval baselines (`0.9716` / `0.9763` Recall@any).
- Reader QA checks: on 45 balanced stress cases, Qwen reader QA improves from
  raw/BM25 evidence `0.9778` accuracy to VVM-filtered evidence `1.0000`, with
  average evidence size reduced from `74.4` to `28.8` characters.
- Mem0 framework check: on an 18-case balanced subset, `mem0_infer` reaches
  `0.9444` accuracy; it handles current facts well but loses historical `as_of`
  accuracy relative to VVM.
- Validity graph dependency-and-preservation check: on 360 cases / 840 queries
  across 5 seeds, same-key recency/VVM reaches `0.7143` accuracy and `0.2857`
  stale rate, broad invalidation reaches `0.8571` but over-forgets preservation
  cases, while `A-MEM+VVM+VPG` reaches `1.0000` accuracy and `0.0000` stale
  rate.

## Current Bottleneck

The state-validity algorithm is not the current bottleneck. The bottleneck is
robust extraction from freer natural-language memory updates and queries.

The rule extractor should remain a zero-cost smoke tool only. For noisy-language
claims, use gold/public labels or a cached stronger extractor such as Qwen. The
Qwen path now includes a deterministic noop-marker guard for clearly temporary,
future-only, or uncertain text in modes that allow `noop`.

## Next Execution Plan

1. Treat the core module validation as complete for the current project round:
   VVM, noop, scoped keys, and VPG each have isolated positive validation.
2. For a paper submission, add reader QA on top of the retrieval results only
   after freezing BM25/hybrid, raw A-MEM, and full-method evidence inputs. The
   controlled reader QA path is now in place; public LongMemEval reader QA still
   needs a stronger prompt/scorer.
3. Keep Qwen as a cached extractor path for noisy-language experiments; do not
   compare Qwen-extracted methods against rule-extracted baselines unless the
   extractor is the stated variable.
4. Search recent AAAI/CVPR/ACL/NeurIPS-style memory or RAG methods only if the
   next reader-QA transfer fails or if a stronger novelty module is required.

## Fairness Boundary

Report all extractor settings, cache paths, top-k values, model names, and
dataset splits. Do not compare Qwen-extracted methods against rule-extracted
baselines unless the extractor difference is the stated variable.
