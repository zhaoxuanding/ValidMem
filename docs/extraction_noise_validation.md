# Extraction-Noise Validation

## Purpose

This gate tests whether the A-MEM + VVM combination remains useful after
structured memory fields are extracted from natural-language text rather than
provided as oracle fields.

## Default No-API Route

The default extractor is now the zero-cost rule parser:

```text
--extractor rule
```

This keeps the main research loop independent from paid APIs. The rule parser is
only a controlled templated-data extractor; it is not evidence of robustness to
open-ended natural language.

## Optional API Route

Qwen extraction uses the official DashScope OpenAI-compatible route:

- `base_url=https://dashscope.aliyuncs.com/compatible-mode/v1`
- model: `qwen-plus`
- API key: `DASHSCOPE_API_KEY`

The OpenAI-compatible client must use `trust_env=False` on this machine because
the inherited proxy path produced TLS EOF failures.

## Pipeline

```text
natural-language event/query
  -> extractor-structured fields
  -> official A-MEM add_note/search_agentic
  -> raw candidate answer or VVM-filtered answer
```

The two evaluated methods share the same extracted event/query fields and the
same official A-MEM candidate set.

## Fairness Boundary

Allowed claim:

- VVM filtering improves official A-MEM candidate use when extraction is
  performed by the same extractor on this synthetic small sample.

Not allowed yet:

- Benchmark-level improvement on LongMemEval, MemoryAgentBench, or STALE.
- Robustness under difficult entity aliasing, implicit updates, multi-user
  conflicts, or noisy free-form conversations.

## Small Validation Command

```powershell
python scripts\make_synthetic_benchmark.py --out data\synthetic_extraction_rule_small.jsonl --examples-per-scenario 3 --seed 29
D:\amem_official\.venv\Scripts\python.exe scripts\run_extraction_noise_validation.py --data data\synthetic_extraction_rule_small.jsonl --out results\extraction_noise_rule_small.json --extractor rule --k 5
```

## Result

Dataset:

- 12 cases
- 27 queries
- 24 official A-MEM memories
- 0 API calls

Extraction quality:

| Field Group | Accuracy |
|---|---:|
| event all fields | 1.0000 |
| query all fields | 1.0000 |

Task metrics:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_extracted | 0.5185 | 0.5833 | 0.4667 | 0.2593 |
| official_amem_vvm_extracted | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

## Interpretation

This gate passes. The candidate module is not just exploiting oracle fields:
with rule-extracted fields, raw A-MEM still retrieves stale or revoked evidence,
while VVM filtering resolves current and historical queries correctly in this
controlled setting. The earlier cached Qwen run reached the same task metrics,
so Qwen is useful only as optional corroboration, not a required path.

## Next Deepening Target

Do not scale to full benchmarks yet. The next useful module is a harder
`State Adjudicator` test set:

- implicit conflict: "Actually, that address was temporary"
- coexistence: "Alice likes tea at work but coffee at home"
- entity aliasing: "Alice" vs "A."
- multi-user conflict: one user's preference should not overwrite another's
- uncertainty: "I might move to Berlin next month" should not update current
  city
