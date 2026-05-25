# Validity Propagation Graph Sweep

360 cases / 840 queries across 5 seeds.
Gold structured events and queries; official A-MEM candidate retrieval with k=5.

## Method Results

| Method | Accuracy | Current Acc | As-of Acc | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw | 0.5952 +/- 0.0100 | 0.4562 +/- 0.0138 | 0.7806 +/- 0.0162 | 0.3083 +/- 0.0069 |
| amem_key_recency | 0.7143 | 0.5000 | 1.0000 | 0.2857 |
| amem_vvm_scoped_noop | 0.7143 | 0.5000 | 1.0000 | 0.2857 |
| amem_vvm_broad_invalidation | 0.8571 | 0.7500 | 1.0000 | 0.0000 |
| amem_vvm_vpg_no_derived_edges | 0.8571 | 0.7500 | 1.0000 | 0.1429 |
| amem_vvm_vpg_no_base_revoke | 0.8571 | 0.7500 | 1.0000 | 0.1429 |
| amem_vvm_validity_graph | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

## Scenario Results

| Scenario | Method | Accuracy | Stale Rate |
|---|---|---:|---:|
| city_dependency_invalidation | official_amem_raw | 0.5000 | 0.5000 |
| city_dependency_invalidation | amem_key_recency | 0.5000 | 0.5000 |
| city_dependency_invalidation | amem_vvm_scoped_noop | 0.5000 | 0.5000 |
| city_dependency_invalidation | amem_vvm_broad_invalidation | 1.0000 | 0.0000 |
| city_dependency_invalidation | amem_vvm_vpg_no_derived_edges | 0.5000 | 0.5000 |
| city_dependency_invalidation | amem_vvm_vpg_no_base_revoke | 1.0000 | 0.0000 |
| city_dependency_invalidation | amem_vvm_validity_graph | 1.0000 | 0.0000 |
| city_dependency_refresh | official_amem_raw | 0.7000 +/- 0.0553 | 0.1583 +/- 0.0486 |
| city_dependency_refresh | amem_key_recency | 1.0000 | 0.0000 |
| city_dependency_refresh | amem_vvm_scoped_noop | 1.0000 | 0.0000 |
| city_dependency_refresh | amem_vvm_broad_invalidation | 1.0000 | 0.0000 |
| city_dependency_refresh | amem_vvm_vpg_no_derived_edges | 1.0000 | 0.0000 |
| city_dependency_refresh | amem_vvm_vpg_no_base_revoke | 1.0000 | 0.0000 |
| city_dependency_refresh | amem_vvm_validity_graph | 1.0000 | 0.0000 |
| project_dependency_invalidation | official_amem_raw | 0.4833 +/- 0.0204 | 0.5000 |
| project_dependency_invalidation | amem_key_recency | 0.5000 | 0.5000 |
| project_dependency_invalidation | amem_vvm_scoped_noop | 0.5000 | 0.5000 |
| project_dependency_invalidation | amem_vvm_broad_invalidation | 1.0000 | 0.0000 |
| project_dependency_invalidation | amem_vvm_vpg_no_derived_edges | 0.5000 | 0.5000 |
| project_dependency_invalidation | amem_vvm_vpg_no_base_revoke | 1.0000 | 0.0000 |
| project_dependency_invalidation | amem_vvm_validity_graph | 1.0000 | 0.0000 |
| global_revoke_scoped | official_amem_raw | 0.3333 | 0.6667 |
| global_revoke_scoped | amem_key_recency | 0.3333 | 0.6667 |
| global_revoke_scoped | amem_vvm_scoped_noop | 0.3333 | 0.6667 |
| global_revoke_scoped | amem_vvm_broad_invalidation | 1.0000 | 0.0000 |
| global_revoke_scoped | amem_vvm_vpg_no_derived_edges | 1.0000 | 0.0000 |
| global_revoke_scoped | amem_vvm_vpg_no_base_revoke | 0.3333 | 0.6667 |
| global_revoke_scoped | amem_vvm_validity_graph | 1.0000 | 0.0000 |
| non_dependency_preservation | official_amem_raw | 1.0000 | 0.0000 |
| non_dependency_preservation | amem_key_recency | 1.0000 | 0.0000 |
| non_dependency_preservation | amem_vvm_scoped_noop | 1.0000 | 0.0000 |
| non_dependency_preservation | amem_vvm_broad_invalidation | 0.5000 | 0.0000 |
| non_dependency_preservation | amem_vvm_vpg_no_derived_edges | 1.0000 | 0.0000 |
| non_dependency_preservation | amem_vvm_vpg_no_base_revoke | 1.0000 | 0.0000 |
| non_dependency_preservation | amem_vvm_validity_graph | 1.0000 | 0.0000 |
| scoped_revoke_preservation | official_amem_raw | 0.6556 +/- 0.0136 | 0.0000 |
| scoped_revoke_preservation | amem_key_recency | 1.0000 | 0.0000 |
| scoped_revoke_preservation | amem_vvm_scoped_noop | 1.0000 | 0.0000 |
| scoped_revoke_preservation | amem_vvm_broad_invalidation | 0.6667 | 0.0000 |
| scoped_revoke_preservation | amem_vvm_vpg_no_derived_edges | 1.0000 | 0.0000 |
| scoped_revoke_preservation | amem_vvm_vpg_no_base_revoke | 1.0000 | 0.0000 |
| scoped_revoke_preservation | amem_vvm_validity_graph | 1.0000 | 0.0000 |

## Interpretation

The original VVM/noop/scoped adapter keeps same-key version chains but cannot invalidate dependent memories when a parent state changes.
The broad-invalidation diagnostic shows that simply forgetting every same-entity key is not sufficient: it fixes dependency invalidation but breaks preservation cases.
The two VPG internal ablations isolate derived-key invalidation from base-revoke propagation to scoped children.
Validity Propagation Graph adds typed cross-key invalidation edges and fixes the dependency and global-revoke cases without hurting historical as-of answers.
