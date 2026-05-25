# Extractor Strategy

The project should not depend on a paid API for its core research loop. The
memory update/forgetting modules are extractor-agnostic: they consume structured
events and queries, regardless of whether those fields come from rules, public
benchmark annotations, a local model, or a paid API.

## Current Extractors

| Extractor | Cost | Intended use | Claim boundary |
|---|---:|---|---|
| `rule` | zero | default smoke and hard-slice validation on templated data | proves the algorithmic pipeline under deterministic parsing |
| `gold` | zero | oracle/interface ablation using existing benchmark labels | isolates module behavior, not extraction robustness |
| `qwen` | paid API | cached sanity check on a small subset only | optional end-to-end extraction check |

## Interface

All extractors implement:

```text
event(text, mode) -> entity, attribute, value, operation
query(text, mode) -> entity, attribute, scope, as_of
```

Supported modes:

- `standard`: base update/forgetting extraction
- `basic`: no `noop`, no scoped attributes
- `noop`: supports `upsert | revoke | noop`
- `scoped`: supports `noop` and scoped attributes such as `drink@work`

## Default Workflow

1. Use `rule` for local small-sample validation.
2. Use `gold` only for clean module-isolation ablations.
3. Add noisy natural-language variants and test whether `rule` breaks.
4. If needed, run a small cached `qwen` sanity check after the zero-cost signal
   is stable.
5. For paper-level extraction robustness, prefer public benchmark labels or a
   local small model before spending API budget.

## Cost Policy

- Do not make API calls in default commands.
- Keep API extraction behind `--extractor qwen`.
- Cache all API calls.
- Report API results as supplementary evidence unless they are run on a frozen
  public benchmark split.
