# Gate 4 Small-Sample Summary

Command:

```powershell
python scripts\make_synthetic_benchmark.py --out data\synthetic_small.jsonl --examples-per-scenario 20 --seed 7
python scripts\run_baselines.py --data data\synthetic_small.jsonl --out results\small_sample_metrics.json
```

Dataset:

- 80 cases
- 180 queries
- scenarios: direct update, revoke, multi-update, stable facts

## Main Results

| Method | Queries | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate | Active Memories | Total Memories |
|---|---:|---:|---:|---:|---:|---:|---:|
| append_only | 180 | 0.5556 | 0.2500 | 0.8000 | 0.4444 | 160 | 160 |
| latest_only | 180 | 0.5556 | 1.0000 | 0.2000 | 0.0000 | 60 | 160 |
| versioned | 180 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 60 | 160 |

## Interpretation

- Append-only memory preserves history, but stale facts leak into current
  answers.
- Latest-only memory answers current facts well, but destroys historical
  `as_of` capability.
- Versioned memory passes the Stage 1 gate because it keeps historical records
  while filtering current retrieval through validity state.

## Claim Boundary

This result is deterministic and oracle-structured. It supports only the
algorithmic feasibility of versioned validity filtering. It does not yet prove
end-to-end gains when facts must be extracted from natural-language dialogue.

## Next Gate

Move to extraction-noise validation:

- convert natural-language event text into structured `upsert`/`revoke` events;
- use the same extractor for all memory methods;
- measure whether VVM remains useful when entity, attribute, operation, and
  scope can be misclassified.

