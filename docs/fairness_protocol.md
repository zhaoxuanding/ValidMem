# Fairness Protocol

Use this checklist before reporting any result.

## Required Controls

- Same event stream and query set for every method.
- Same structured fields for deterministic store experiments.
- Same extractor configuration, model, prompt, cache, and retries for
  extraction experiments.
- Same context budget and retrieval top-k for retrieval experiments.
- Same answer generator model and judge model for end-to-end experiments.
- Same random seed for synthetic data generation.
- Same manual inspection sample across methods when possible.

## Metrics

Primary:

- `current_accuracy`
- `as_of_accuracy`
- `stale_rate`

Secondary:

- `accuracy`
- active memory count
- total memory count
- scenario-level accuracy
- scenario-level stale rate

Later end-to-end metrics:

- evidence recall
- invalid evidence rate
- token cost
- latency
- unsupported answer rate

## Baseline Requirements

Every experiment must include:

- append-only memory;
- latest-only memory;
- versioned memory candidate.

Before paper-level claims, add at least one public memory framework or public
benchmark baseline.

## Claim Boundaries

Small synthetic validation can support algorithmic feasibility claims. It cannot
support broad benchmark or product claims.

Rule extraction supports templated-data claims only. Gold extraction supports
module-isolation claims only. Neither should be reported as open-ended
natural-language robustness.

The current Qwen stress result can support cached noisy-extraction validation
only for the tested stress distribution. It should be reported with the cache
path, model name, fixed dataset, and exact 45-case subset.

Public retrieval checks are not reader-QA results. LoCoMo stale recall and
LongMemEval evidence recall can motivate the method and define baselines, but
they cannot alone prove final answer-quality gains.

Mem0 comparisons must report that `infer=True` uses additional LLM calls during
memory writes, unlike the post-retrieval VVM adapter. Treat Mem0 as a stronger
framework baseline, not a cost-matched ablation, unless call counts and costs
are explicitly normalized.

Reader QA comparisons must use the same reader model, prompt, retrieval budget,
and scorer for every evidence method. If a public benchmark uses free-form
answers, report exact match and token F1 separately and avoid overclaiming from
one metric.
