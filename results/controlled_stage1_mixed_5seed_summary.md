# Controlled Stage 1 Sweep Summary

## State Methods

| Method | Runs | Queries | Accuracy | Current | As-of | Stale |
|---|---:|---:|---:|---:|---:|---:|
| amem_vvm_basic | 5 | 180.0 | 0.7778 +/- 0.0000 | 0.6364 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0811 +/- 0.0084 |
| amem_vvm_noop | 5 | 180.0 | 0.8889 +/- 0.0000 | 0.8182 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped | 5 | 180.0 | 0.8889 +/- 0.0000 | 0.8182 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0811 +/- 0.0084 |
| amem_vvm_scoped_noop | 5 | 180.0 | 1.0000 +/- 0.0000 | 1.0000 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| official_amem_raw_basic | 5 | 180.0 | 0.6111 +/- 0.0152 | 0.7073 +/- 0.0207 | 0.4600 +/- 0.0396 | 0.1778 +/- 0.0162 |

## Structured Diagnostic Baselines

| Method | Runs | Queries | Accuracy | Current | As-of | Stale |
|---|---:|---:|---:|---:|---:|---:|
| append_only | 5 | 180.0 | 0.6667 +/- 0.0000 | 0.5455 +/- 0.0000 | 0.8571 +/- 0.0000 | 0.3333 +/- 0.0000 |
| latest_only | 5 | 180.0 | 0.6667 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.1429 +/- 0.0000 | 0.0000 +/- 0.0000 |
| versioned | 5 | 180.0 | 1.0000 +/- 0.0000 | 1.0000 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |

## Scenario Means

| Method | Scenario | Accuracy | Stale |
|---|---|---:|---:|
| amem_vvm_basic | direct_update | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_basic | explicit_correction | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_basic | multi_update | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_basic | noop_temporary | 0.0000 +/- 0.0000 | 0.4600 +/- 0.1517 |
| amem_vvm_basic | noop_uncertain | 0.0000 +/- 0.0000 | 1.0000 +/- 0.0000 |
| amem_vvm_basic | revoke | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_basic | scoped_coexist | 0.5000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_basic | scoped_revoke | 0.6667 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_basic | stable | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_noop | direct_update | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_noop | explicit_correction | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_noop | multi_update | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_noop | noop_temporary | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_noop | noop_uncertain | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_noop | revoke | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_noop | scoped_coexist | 0.5000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_noop | scoped_revoke | 0.6667 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_noop | stable | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped | direct_update | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped | explicit_correction | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped | multi_update | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped | noop_temporary | 0.0000 +/- 0.0000 | 0.4600 +/- 0.1517 |
| amem_vvm_scoped | noop_uncertain | 0.0000 +/- 0.0000 | 1.0000 +/- 0.0000 |
| amem_vvm_scoped | revoke | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped | scoped_coexist | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped | scoped_revoke | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped | stable | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped_noop | direct_update | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped_noop | explicit_correction | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped_noop | multi_update | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped_noop | noop_temporary | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped_noop | noop_uncertain | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped_noop | revoke | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped_noop | scoped_coexist | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped_noop | scoped_revoke | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped_noop | stable | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| official_amem_raw_basic | direct_update | 0.4200 +/- 0.0908 | 0.3900 +/- 0.0418 |
| official_amem_raw_basic | explicit_correction | 0.5000 +/- 0.0000 | 0.5000 +/- 0.0000 |
| official_amem_raw_basic | multi_update | 0.3067 +/- 0.0365 | 0.4200 +/- 0.0837 |
| official_amem_raw_basic | noop_temporary | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| official_amem_raw_basic | noop_uncertain | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| official_amem_raw_basic | revoke | 0.4200 +/- 0.0274 | 0.0800 +/- 0.0274 |
| official_amem_raw_basic | scoped_coexist | 0.7300 +/- 0.0908 | 0.0000 +/- 0.0000 |
| official_amem_raw_basic | scoped_revoke | 0.6467 +/- 0.0183 | 0.0000 +/- 0.0000 |
| official_amem_raw_basic | stable | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |

## Files

State result files:

- `results\controlled_stage1_mixed_seed31_n90_rule.json`
- `results\controlled_stage1_mixed_seed37_n90_rule.json`
- `results\controlled_stage1_mixed_seed43_n90_rule.json`
- `results\controlled_stage1_mixed_seed47_n90_rule.json`
- `results\controlled_stage1_mixed_seed53_n90_rule.json`

Structured baseline files:

- `results\controlled_stage1_mixed_seed31_n90_structured_baselines.json`
- `results\controlled_stage1_mixed_seed37_n90_structured_baselines.json`
- `results\controlled_stage1_mixed_seed43_n90_structured_baselines.json`
- `results\controlled_stage1_mixed_seed47_n90_structured_baselines.json`
- `results\controlled_stage1_mixed_seed53_n90_structured_baselines.json`
