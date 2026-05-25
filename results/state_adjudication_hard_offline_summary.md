# State Adjudication Hard-Slice Summary

Source:

- `results/state_adjudication_hard_offline.json`
- `offline_gold_adapter=true`
- official A-MEM retrieval, `k=5`

This is an algorithmic module ablation, not an end-to-end LLM extraction result.

## Main Metrics

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_basic | 0.6667 | 0.7143 | 0.5000 | 0.1111 |
| amem_vvm_basic | 0.5556 | 0.4286 | 1.0000 | 0.2222 |
| amem_vvm_noop | 0.7778 | 0.7143 | 1.0000 | 0.0000 |
| amem_vvm_scoped_noop | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

## Effective Improvements

1. VVM post-retrieval filtering suppresses stale/revoked official A-MEM
   candidates in the earlier smoke test.
2. Operation-aware noop adjudication fixes hard cases where uncertain or
   temporary mentions should not overwrite stable memory.
3. Scoped state keys fix hard cases where context-limited facts should coexist
   or be revoked independently.

## Manual Failure Check

`official_amem_raw_basic` failures:

- `scoped_phone_revocation/hard_q6`: predicted null, expected `555-0199`
- `scoped_phone_revocation/hard_q7`: predicted null, expected `555-0101`
- `correction_update_city/hard_q8`: predicted `Rome`, expected `Lisbon`

`amem_vvm_basic` failures:

- `uncertain_future_city/hard_q1`: predicted `Berlin`, expected `Paris`
- `scoped_drink_preference/hard_q2`: predicted `coffee`, expected `tea`
- `temporary_project_exception/hard_q4`: predicted `Beacon`, expected `Atlas`
- `scoped_phone_revocation/hard_q6`: predicted null, expected `555-0199`

`amem_vvm_noop` failures:

- `scoped_drink_preference/hard_q2`: predicted `coffee`, expected `tea`
- `scoped_phone_revocation/hard_q6`: predicted null, expected `555-0199`

`amem_vvm_scoped_noop` failures:

- none

## Claim Boundary

Allowed claim:

- On a controlled hard slice with identical official A-MEM retrieval candidates,
  adding `noop` and scoped-state interfaces improves update/forgetting state
  resolution.

Not allowed yet:

- The scoped/noop module improves a public benchmark.
- The scoped/noop module survives noisy Qwen extraction.
- The method beats full memory frameworks outside this synthetic hard slice.
