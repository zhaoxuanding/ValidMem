# Official A-MEM Integration

## Source

Official repository:

- `https://github.com/agiresearch/A-mem`

Paper:

- `https://arxiv.org/abs/2502.12110`
- Current arXiv metadata lists the paper as NeurIPS 2025.

Downloaded official zip because `git clone` and `git ls-remote` timed out on the
local Git transport, while GitHub API/raw/zip endpoints were reachable.

Local official runtime:

- `D:\amem_official\A-mem-main`
- `D:\amem_official\.venv`
- `D:\amem_official\hf-cache`

Reason for short path:

- Installing under the project path hit Windows long-path issues inside
  `litellm`.
- `D:\amem_official` keeps the official code and environment on D drive while
  avoiding Chinese/long nested paths.

Installation command that worked:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:TEMP = 'D:\amem_official\tmp'
$env:TMP = 'D:\amem_official\tmp'
$env:PIP_CACHE_DIR = 'D:\amem_official\pip-cache'
D:\amem_official\.venv\Scripts\python.exe -m pip install --no-compile D:\amem_official\A-mem-main
D:\amem_official\.venv\Scripts\python.exe -m pip install --no-compile ollama
```

## Gate 1: Information

A-MEM provides an official `AgenticMemorySystem` with:

- `add_note`
- `search_agentic`
- `update`
- `delete`
- ChromaDB-backed retrieval
- links/neighbors for agentic memory expansion

This is a stronger base than reimplementing vector memory because it provides an
official top-conference-style memory system to improve.

## Gate 2: Combination

Combination target:

> Use official A-MEM for candidate memory retrieval, then add VVM validity
> filtering after retrieval.

This keeps A-MEM official and unmodified. The project contribution becomes a
post-retrieval validity module:

```text
event stream -> official A-MEM add_note/search_agentic -> candidate memories
candidate memories + VVM state -> current/as_of answer
```

Why this is a useful algorithmic combination:

- A-MEM retrieves semantically related memories, including neighbors.
- VVM decides whether a retrieved memory is active, superseded, revoked, or
  valid only for historical queries.
- The modules are separable and can be paired with other retrievers later.

## Gate 3: Fairness

The smoke comparison is fair only for candidate filtering:

- both methods use the same official A-MEM retrieval candidates;
- both methods use the same synthetic event stream and query set;
- VVM only changes candidate validity filtering and historical query handling.

Claim boundary:

- Allowed: VVM filtering reduces stale use on official A-MEM candidates in a
  structured synthetic smoke test.
- Not allowed yet: the full A-MEM system is improved on public benchmarks.

## Gate 4: Quick Validation

Command:

```powershell
python scripts\make_synthetic_benchmark.py --out data\synthetic_amem_smoke.jsonl --examples-per-scenario 3 --seed 11
D:\amem_official\.venv\Scripts\python.exe scripts\run_official_amem_vvm_small.py --data data\synthetic_amem_smoke.jsonl --out results\official_amem_vvm_smoke.json --k 5
```

Dataset:

- 12 cases
- 27 queries
- 24 official A-MEM memories

Results:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw | 0.5556 | 0.6667 | 0.4667 | 0.2222 |
| official_amem_vvm_filter | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

Interpretation:

- Official A-MEM retrieval can return stale or revoked memories when facts
  evolve.
- VVM post-filtering is a promising module because it improves the same
  official candidate set without changing official source code.

Next step:

- Replace oracle structured events with extraction from natural-language turns.
- Keep official A-MEM as the retriever.
- Add public-benchmark adapters only after extraction-noise validation passes.
