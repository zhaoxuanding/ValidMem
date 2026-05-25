# Final Experiment Status

## Completion Status

The current local experiment round is complete enough to freeze as a validated
project package. It has four clearly positive modules:

1. VVM validity filtering.
2. Operation-aware noop adjudication.
3. Scoped state keys.
4. Validity Propagation Graph (VPG).

The fallback route of searching for a new algorithmic module is not triggered
yet because the enlarged controlled and stress validations show clear gains.

## Main Results

| Experiment | Scale | Best Method | Baseline | Result |
|---|---:|---|---|---|
| Controlled mixed sweep | 900 cases / 1800 queries | A-MEM+VVM+noop+scoped | raw A-MEM | `1.0000` accuracy / `0.0000` stale vs `0.6122` / `0.1878` |
| Stress with rule extraction | 90 cases / 180 queries | A-MEM+VVM+noop+scoped | raw A-MEM | rule extraction fails: `0.3444` accuracy |
| Stress with gold extraction | 90 cases / 180 queries | A-MEM+VVM+noop+scoped | raw A-MEM | `1.0000` accuracy / `0.0000` stale vs `0.5056` / `0.2167` |
| Stress with Qwen extraction | 45 cases / 95 queries | A-MEM+VVM+noop+scoped | raw A-MEM | `1.0000` accuracy / `0.0000` stale vs `0.5158` / `0.2000` |
| LoCoMo retrieval | 1542 QA pairs | raw A-MEM | recency rerank | raw recall `0.6141`, stale recall `0.1743`; recency stale recall `0.1367` |
| LongMemEval retrieval | 211 QA pairs | hybrid/BM25 | dense/recency | hybrid Recall@any `0.9763`, BM25 `0.9716` |
| Controlled reader QA | 45 balanced stress cases / 90 queries | A-MEM+VVM+noop+scoped evidence | raw A-MEM / BM25 evidence | `1.0000` accuracy vs `0.9778`; evidence chars `28.8` vs `74.4` |
| Mem0 framework comparison | 18 balanced stress cases / 36 queries | A-MEM+VVM+noop+scoped evidence | Mem0 infer | `1.0000` accuracy vs `0.9444`; Mem0 as-of accuracy `0.8571` |
| LongMemEval reader QA | 30 knowledge-update questions | dense/BM25/hybrid retrieval | recency | best exact `0.2333`, best token F1 `0.2731`; diagnostic only |
| Validity graph dependency-and-preservation sweep | 360 cases / 840 queries | A-MEM+VVM+VPG | same-key recency/VVM and broad invalidation | `1.0000` accuracy / `0.0000` stale vs `0.7143` / `0.2857` for same-key; broad invalidation `0.8571` but over-forgets |

## Paper Readiness

Current evidence is enough for:

- internal project completion;
- method and ablation write-up;
- workshop-style paper draft;
- deciding that VVM, noop, scoped keys, and VPG are useful gain modules worth
  carrying forward.
- arguing that the adapter remains useful after a reader model is added, because
  it improves controlled reader QA while reducing evidence size.
- positioning Mem0 as a meaningful but not dominating framework baseline on
  state-validity tasks with historical queries.

Current evidence is not yet enough for:

- a strong top-conference claim about end-to-end answer quality;
- claiming superiority over Mem0 or other full memory systems;
- claiming open-ended natural-language robustness independent of extractor
  quality.
- claiming strong public end-to-end QA results on LongMemEval; the current
  public reader QA is diagnostic and needs better prompting/scoring.

## Recommended Next Step

Freeze this result set for method development. If the user wants a
submission-grade experiment section, the next work should improve public reader
QA on LongMemEval and add a larger Mem0 run only after deciding how to account
for Mem0's extra LLM update calls.
