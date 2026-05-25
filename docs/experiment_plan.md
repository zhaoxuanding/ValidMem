# Experiment Plan

## Stage 1: Deterministic Smoke Benchmark

Goal: verify the core update/forgetting logic without API cost.

Baselines:

- `append_only`: keeps all facts and answers from the first matching memory.
- `latest_only`: keeps only the newest fact for each entity/attribute pair.
- `versioned`: keeps history but marks superseded or revoked facts inactive.

Scenarios:

- direct update: "Alice moved from Paris to Berlin"
- preference change: "Alice no longer likes tea; she likes coffee"
- revocation: "Forget Bob's phone number"
- conflicting correction: "The previous address was wrong; the new one is ..."

Metrics:

- current accuracy
- as-of history accuracy
- stale answer rate
- active memory count
- total memory count

## Stage 2: Cost-Controlled Extraction

Replace deterministic event fields with extractor-based memory parsing while
keeping the core research loop free of paid API calls.

Default route:

- `--extractor rule` for templated synthetic and hard-slice validation.
- `--extractor gold` for oracle/interface ablations only.
- `--extractor qwen` only for small cached sanity checks.

Outputs to require from every extractor:

- entity
- attribute
- value
- operation: `upsert`, `revoke`, `noop`
- query scope and `as_of` timestamp

Optional later fields:

- confidence
- evidence span

## Stage 3: Public Benchmark Adapter

Priority order:

1. LongMemEval knowledge-update subset
2. LoCoMo temporal and update examples
3. MemoryAgentBench or Memora if public data/script access is stable
4. MEME/MEME-style evolving memory tasks for embodied-agent framing

## Stage 4: Paper Tables

Minimum result table:

| Method | Accuracy | Stale Rate | Active Memories | Total Memories |
|---|---:|---:|---:|---:|
| Append-only | | | | |
| Latest-only | | | | |
| Versioned | | | | |

Failure analysis:

- stale fact retrieved because lexical overlap is high;
- revoked fact still used;
- update correctly remembered but supporting evidence is old;
- ambiguous user correction.
