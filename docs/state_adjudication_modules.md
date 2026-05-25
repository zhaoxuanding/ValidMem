# State Adjudication Modules

This note records the third small-sample gate in the EvoForget workflow. The
goal is to test whether update/forgetting failures come from retrieval alone or
from missing state-adjudication interfaces before retrieval filtering.

## Candidate Modules

### Module A: Operation-Aware Noop Adjudication

Placement:

- memory write/update
- before VVM ingestion
- before official A-MEM retrieval filtering

Interface change:

```text
event.operation: upsert | revoke
```

becomes:

```text
event.operation: upsert | revoke | noop
```

Algorithmic role:

- classify uncertain, hypothetical, future-only, and temporary mentions as
  `noop`;
- do not overwrite or revoke stable state for `noop` events;
- still add the source note to official A-MEM so retrieval behavior is unchanged
  and the module only changes validity-state handling.

Expected benefit:

- suppress false updates such as "might move" and "temporarily helping";
- reduce stale answers caused by treating non-updates as updates.

### Module B: Scoped State Keys

Placement:

- memory write/update
- query parsing
- VVM state key construction

Interface change:

```text
state key = entity + base_attribute
```

becomes:

```text
state key = entity + scoped_attribute
```

Examples:

- `drink@work`
- `drink@home`
- `phone@work`
- `phone@home`

Algorithmic role:

- allow scoped facts to coexist instead of overwriting each other;
- allow scoped revocation, such as forgetting `phone@work` while preserving
  `phone@home`;
- preserve historical `as_of` answers for revoked scoped facts.

Expected benefit:

- reduce false conflicts caused by collapsing context-limited memories into one
  base attribute;
- improve state resolution in agent memory where user preferences often depend
  on context.

## Small-Sample Gate

Dataset:

- `data/state_adjudication_hard.jsonl`
- 5 hard cases
- 9 queries
- scenarios: uncertain future, scoped coexistence, temporary exception, scoped
  revocation, explicit correction

Execution:

```powershell
D:\amem_official\.venv\Scripts\python.exe scripts\run_state_adjudication_validation.py --data data\state_adjudication_hard.jsonl --out results\state_adjudication_hard_rule.json --extractor rule --k 5
```

Fairness boundary:

- this run uses the same official A-MEM candidate retriever for all methods;
- all methods use the same event stream, query set, and retrieval `k=5`;
- the rule extractor is deterministic and zero-cost;
- this is templated-data evidence, not noisy natural-language robustness.

## Results

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_basic | 0.6667 | 0.7143 | 0.5000 | 0.1111 |
| amem_vvm_basic | 0.5556 | 0.4286 | 1.0000 | 0.2222 |
| amem_vvm_noop | 0.7778 | 0.7143 | 1.0000 | 0.0000 |
| amem_vvm_scoped | 0.7778 | 0.7143 | 1.0000 | 0.2222 |
| amem_vvm_scoped_noop | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

Extraction/interface quality:

| Adapter | Event All Fields | Query All Fields | Event Operation | Event Attribute | Query Attribute |
|---|---:|---:|---:|---:|---:|
| basic | 0.7955 | 0.8611 | 0.8182 | 0.5455 | 0.4444 |
| noop | 0.8864 | 0.8611 | 1.0000 | 0.5455 | 0.4444 |
| scoped | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

Failure taxonomy:

- `amem_vvm_basic` fails on uncertain future and temporary exception because it
  treats non-stable mentions as updates.
- `amem_vvm_noop` fixes those stale-update failures, improving accuracy from
  `0.5556` to `0.7778` and stale rate from `0.2222` to `0.0000`.
- `amem_vvm_noop` still fails scoped coexistence and scoped revocation because
  it collapses `drink@work` and `drink@home` into one base attribute.
- `amem_vvm_scoped` fixes scoped coexistence/revocation but still fails
  uncertain and temporary non-updates.
- `amem_vvm_scoped_noop` fixes scoped coexistence/revocation, reaching `1.0000`
  accuracy and `0.0000` stale rate on this hard slice.

## Decision

Continue and deepen both modules.

Paper framing:

> Official A-MEM retrieves plausible memory candidates, while VVM handles
> validity filtering. Operation-aware noop adjudication and scoped state keys
> move part of forgetting/update reasoning to the memory-write interface,
> preventing false updates and false conflicts before retrieval.

Next validation:

- add a noisy natural-language variant of the hard cases;
- transfer the same module interfaces to a public update/forgetting benchmark.
