# Small-Sample Protocol

Run this before any full benchmark experiment.

## Default Command

```powershell
python scripts\make_synthetic_benchmark.py --out data\synthetic_small.jsonl --examples-per-scenario 20 --seed 7
python scripts\run_baselines.py --data data\synthetic_small.jsonl --out results\small_sample_metrics.json
```

## Pass Criteria

The versioned method should:

- reach `current_accuracy >= 0.95`;
- reach `as_of_accuracy >= 0.95`;
- keep `stale_rate <= 0.05`;
- beat append-only on stale rate;
- beat latest-only on historical `as_of` accuracy.

If it passes only because fields are oracle-provided, mark the result as Stage 1
only and proceed to extraction-noise validation.

## Manual Inspection

Inspect at least:

- 5 current-state failures;
- 5 historical-query failures;
- 5 stale predictions;
- 5 revoke cases.

Save notes in `results/manual_inspection.md`.

