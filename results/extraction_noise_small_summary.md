# Extraction-Noise Small Summary

Commands:

```powershell
python scripts\make_synthetic_benchmark.py --out data\synthetic_extraction_small.jsonl --examples-per-scenario 3 --seed 29
D:\amem_official\.venv\Scripts\python.exe scripts\run_extraction_noise_validation.py --data data\synthetic_extraction_small.jsonl --out results\extraction_noise_small.json --cache results\extraction_cache_small.json --model qwen-plus --k 5
```

## Extraction

| Metric | Value |
|---|---:|
| cases | 12 |
| cached extraction calls | 51 |
| event all-field accuracy | 1.0000 |
| query all-field accuracy | 1.0000 |

## Retrieval + Validity

| Method | Queries | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|---:|
| official_amem_raw_extracted | 27 | 0.5185 | 0.5833 | 0.4667 | 0.2593 |
| official_amem_vvm_extracted | 27 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

## Failure Pattern

Raw A-MEM often retrieves the right set of memories but uses the wrong member of
that set:

- direct update: old value appears before new value;
- revoke: the "forget" memory appears before the old value, causing historical
  queries to fail;
- multi-update: semantically similar later updates confuse as-of queries.

VVM fixes these cases by treating retrieved memories as candidates whose
validity depends on the query scope and the memory timeline.

