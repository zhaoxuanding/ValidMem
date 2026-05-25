# Validity Propagation Graph

## Motivation

The original VVM/noop/scoped adapter keeps independent version chains for each
state key. This is enough for direct updates, revokes, uncertain non-updates,
and scoped coexistence, but it cannot invalidate memories whose validity depends
on another key.

Examples:

- `city` changes, so a previously stored `nearest_airport` may become stale.
- `project` changes, so an old `project_channel` may no longer be valid.
- a base `phone` revoke should invalidate scoped children such as `phone@work`
  and `phone@home`.
- unrelated keys such as `favorite_drink` should survive a city update.
- revoking one scoped key such as `phone@work` should not erase `phone@home`.

## Method

Validity Propagation Graph (VPG) extends VVM with typed dependency edges between
state keys. When a parent key is updated or revoked, VPG marks older active
child records inactive and links them to the parent event through
`superseded_by`. The evidence is not deleted, so historical `as_of` queries can
still recover the old child state.

Current dependency registry:

| Parent key | Child keys |
|---|---|
| `city` | `nearest_airport`, `timezone` |
| `project` | `project_channel`, `project_manager` |
| base revoke | scoped children with the same base attribute |

## Validation

Benchmark: `data/validity_graph_dependency_seed*.jsonl`

Summary: `results/validity_graph_dependency_5seed_summary.md`

Scale: 360 cases / 840 queries across 5 seeds.

All runs use gold structured events and queries to isolate cross-key state
validity from extraction quality. Candidate retrieval is official A-MEM with
`k=5`. The benchmark includes preservation cases to verify that a method cannot
win by indiscriminately forgetting every same-entity fact.

| Method | Accuracy | Current Acc | As-of Acc | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw | 0.5952 +/- 0.0100 | 0.4562 +/- 0.0138 | 0.7806 +/- 0.0162 | 0.3083 +/- 0.0069 |
| amem_key_recency | 0.7143 | 0.5000 | 1.0000 | 0.2857 |
| amem_vvm_scoped_noop | 0.7143 | 0.5000 | 1.0000 | 0.2857 |
| amem_vvm_broad_invalidation | 0.8571 | 0.7500 | 1.0000 | 0.0000 |
| amem_vvm_validity_graph | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

## Paper Framing

VPG is the architecture-level novelty that turns EvoForget from a same-key
versioned adapter into a state-validity graph adapter. It should be presented as
a conservative, auditable propagation layer rather than learned commonsense:
edges are explicit, propagation is deterministic, and historical evidence is
preserved. The broad-invalidation baseline is important for the discussion:
it shows that simply forgetting more aggressively is not enough, because it
breaks non-dependency and scoped-preservation cases.
