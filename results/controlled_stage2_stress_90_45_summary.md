# Controlled Stage 2 Stress Summary

## Data

- Stress90: `data/controlled_stage2_stress_90.jsonl`
- Rule/gold runs: 90 cases / 180 queries
- Qwen run: first 45 cases / 95 queries, cached in
  `results/controlled_stage2_stress_45_qwen_cache.json`
- Top-k: 5

## Results

| Extractor | Method | Queries | Accuracy | Current | As-of | Stale |
|---|---|---:|---:|---:|---:|---:|
| rule | official_amem_raw_basic | 180 | 0.3556 | 0.4727 | 0.1714 | 0.0833 |
| rule | amem_vvm_scoped_noop | 180 | 0.3444 | 0.2727 | 0.4571 | 0.0000 |
| gold | official_amem_raw_basic | 180 | 0.5056 | 0.5636 | 0.4143 | 0.2167 |
| gold | amem_vvm_scoped_noop | 180 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| qwen-plus | official_amem_raw_basic | 95 | 0.5158 | 0.6667 | 0.3800 | 0.2000 |
| qwen-plus | amem_vvm_scoped_noop | 95 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

## Extraction Quality

| Extractor | Scope | Scoped Event All Fields | Scoped Query All Fields |
|---|---|---:|---:|
| rule | 90 cases | 0.77 | 0.71 |
| gold | 90 cases | 1.00 | 1.00 |
| qwen-plus | 45 cases | 1.00 | 1.00 |

## Interpretation

Rule parsing is the failure point on freer stress phrasing. With gold fields or
cached Qwen extraction, the full VVM+noop+scoped method preserves perfect
accuracy and removes stale answers.
