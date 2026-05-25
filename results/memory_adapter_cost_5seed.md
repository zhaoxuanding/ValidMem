# Memory Adapter Cost Benchmark

1260 cases, 3040 events, 2640 queries, 50 repeats.

Scope: deterministic adapter state logic only; no retriever, reader, or LLM calls.

| Method | Ingest ms | Query ms | Ingest us/event | Query us/query | Active | Total | Write LLM calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| latest_only | 1.743 +/- 0.236 | 0.462 +/- 0.115 | 0.573 | 0.175 | 1560.0 | 3040.0 | 0 |
| versioned_vvm | 2.359 +/- 0.719 | 1.426 +/- 0.247 | 0.776 | 0.540 | 1560.0 | 3040.0 | 0 |
| vpg_no_derived_edges | 3.543 +/- 0.829 | 1.426 +/- 0.161 | 1.165 | 0.540 | 1440.0 | 3040.0 | 0 |
| vpg_no_base_revoke | 4.656 +/- 1.623 | 1.700 +/- 0.389 | 1.532 | 0.644 | 1440.0 | 3040.0 | 0 |
| validity_propagation_graph | 4.047 +/- 0.955 | 1.510 +/- 0.229 | 1.331 | 0.572 | 1320.0 | 3040.0 | 0 |
| broad_invalidation | 3.127 +/- 0.960 | 1.316 +/- 0.209 | 1.029 | 0.499 | 940.0 | 3040.0 | 0 |

Interpretation:

- VVM/VPG add deterministic bookkeeping around version state and validity edges.
- The adapter methods make zero write-time LLM calls; systems such as Mem0 infer or default A-MEM evolution need separate cost accounting because they call an LLM during writes.
- These numbers should be reported as adapter overhead, not end-to-end memory-system latency.
