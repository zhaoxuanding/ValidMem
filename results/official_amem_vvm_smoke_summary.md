# Official A-MEM + VVM Smoke Summary

Official code:

- `D:\amem_official\A-mem-main`
- installed package: `agentic-memory==0.0.1`

Commands:

```powershell
python scripts\make_synthetic_benchmark.py --out data\synthetic_amem_smoke.jsonl --examples-per-scenario 3 --seed 11
D:\amem_official\.venv\Scripts\python.exe scripts\run_official_amem_vvm_small.py --data data\synthetic_amem_smoke.jsonl --out results\official_amem_vvm_smoke.json --k 5
```

## Results

| Method | Queries | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate | Official Memories | Active Memories |
|---|---:|---:|---:|---:|---:|---:|---:|
| official_amem_raw | 27 | 0.5556 | 0.6667 | 0.4667 | 0.2222 | 24 | 9 |
| official_amem_vvm_filter | 27 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 24 | 9 |

## Observed Failure Mode

Raw A-MEM can retrieve older or revoked memories first when the query concerns
the current state. Example pattern:

```text
old memory: Alice's drink is cocoa.
new memory: Alice's drink changed from cocoa to juice.
query: What is Alice's current drink?
```

The raw method may answer from the old memory. VVM filtering suppresses the
superseded candidate and uses the valid current state.

## Boundary

This is a smoke test over synthetic structured data. It validates the
combination point but does not yet establish benchmark-level performance.

