# Controlled Stage 1 Sweep Summary

This sweep covers three seeds, each with 90 cases and 180 queries. The result is
stable across seeds and supports the factorial module story: VVM handles
stale/revoked retrieval, `noop` handles false updates, and scoped keys handle
context-specific coexistence/revocation.

## State Methods

| Method | Runs | Queries | Accuracy | Current | As-of | Stale |
|---|---:|---:|---:|---:|---:|---:|
| amem_vvm_basic | 3 | 180.0 | 0.7778 +/- 0.0000 | 0.6364 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0852 +/- 0.0085 |
| amem_vvm_noop | 3 | 180.0 | 0.8889 +/- 0.0000 | 0.8182 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped | 3 | 180.0 | 0.8889 +/- 0.0000 | 0.8182 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0852 +/- 0.0085 |
| amem_vvm_scoped_noop | 3 | 180.0 | 1.0000 +/- 0.0000 | 1.0000 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| official_amem_raw_basic | 3 | 180.0 | 0.6074 +/- 0.0170 | 0.7182 +/- 0.0182 | 0.4333 +/- 0.0165 | 0.1685 +/- 0.0140 |

## Structured Diagnostic Baselines

| Method | Runs | Queries | Accuracy | Current | As-of | Stale |
|---|---:|---:|---:|---:|---:|---:|
| append_only | 3 | 180.0 | 0.6667 +/- 0.0000 | 0.5455 +/- 0.0000 | 0.8571 +/- 0.0000 | 0.3333 +/- 0.0000 |
| latest_only | 3 | 180.0 | 0.6667 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.1429 +/- 0.0000 | 0.0000 +/- 0.0000 |
| versioned | 3 | 180.0 | 1.0000 +/- 0.0000 | 1.0000 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |

## Scenario Means

| Method | Scenario | Accuracy | Stale |
|---|---|---:|---:|
| amem_vvm_basic | direct_update | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_basic | explicit_correction | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_basic | multi_update | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_basic | noop_temporary | 0.0000 +/- 0.0000 | 0.5333 +/- 0.1528 |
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
| amem_vvm_scoped | noop_temporary | 0.0000 +/- 0.0000 | 0.5333 +/- 0.1528 |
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
| official_amem_raw_basic | direct_update | 0.3667 +/- 0.0764 | 0.3833 +/- 0.0289 |
| official_amem_raw_basic | explicit_correction | 0.5000 +/- 0.0000 | 0.5000 +/- 0.0000 |
| official_amem_raw_basic | multi_update | 0.3111 +/- 0.0509 | 0.3778 +/- 0.0839 |
| official_amem_raw_basic | noop_temporary | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| official_amem_raw_basic | noop_uncertain | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| official_amem_raw_basic | revoke | 0.4333 +/- 0.0289 | 0.0667 +/- 0.0289 |
| official_amem_raw_basic | scoped_coexist | 0.7333 +/- 0.0289 | 0.0000 +/- 0.0000 |
| official_amem_raw_basic | scoped_revoke | 0.6444 +/- 0.0192 | 0.0000 +/- 0.0000 |
| official_amem_raw_basic | stable | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |

## Files

State result files:

- `results\controlled_stage1_mixed_seed31_n90_rule.json`
- `results\controlled_stage1_mixed_seed37_n90_rule.json`
- `results\controlled_stage1_mixed_seed43_n90_rule.json`

Structured baseline files:

- `results\controlled_stage1_mixed_seed31_n90_structured_baselines.json`
- `results\controlled_stage1_mixed_seed37_n90_structured_baselines.json`
- `results\controlled_stage1_mixed_seed43_n90_structured_baselines.json`
