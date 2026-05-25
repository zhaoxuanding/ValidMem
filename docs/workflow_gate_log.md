# Workflow Gate Log

This log follows the `algorithm-research-workflow` skill. The current phase is
low-cost algorithm validation, not full benchmark execution.

## Local Safety Boundary

- Work only under `D:\HuaweiMoveData\Users\dingz\Desktop\项目\RAG\evoforget-memory`.
- Do not scan personal folders, browser profiles, chat logs, or unrelated project
  directories.
- Do not read API key values. Environment checks may only confirm whether a key
  variable exists.
- Keep generated datasets, predictions, and logs in `data/` and `results/`.
- Use standard-library scripts first; add external dependencies only after the
  small-sample signal is positive.

## Gate 1: Information Collected

### Relevant Evidence

- LongMemEval releases 500 long-term memory questions covering information
  extraction, multi-session reasoning, knowledge updates, temporal reasoning, and
  abstention. Its dataset format exposes `question_type`, including
  `knowledge-update`, and evidence session identifiers.
- MemoryAgentBench frames memory agents around accurate retrieval, test-time
  learning, long-range understanding, and conflict resolution. It includes newly
  constructed EventQA and FactConsolidation datasets.
- Memora argues that many long-term memory evaluations over-reward recall and
  under-penalize obsolete memory use. It introduces FAMA, a forgetting-aware
  metric that penalizes reliance on outdated or invalidated memories.
- STALE focuses directly on whether LLM agents know when memories are no longer
  valid. It evaluates state resolution, premise resistance, and implicit policy
  adaptation across 400 conflict scenarios and 1,200 queries, making it a strong
  follow-up benchmark for this project.

### Gap

Most simple memory systems either:

- keep everything and risk stale retrieval;
- keep only the latest fact and lose valid historical evidence;
- retrieve semantically similar memories without checking temporal validity.

The project targets this gap with versioned, evidence-grounded memory update and
forgetting modules.

### Decision

Continue. The direction is current, low-compute, and naturally supports modular
algorithm experiments.

## Gate 2: Combination and Transfer

Candidate module:

> Versioned Validity Memory (VVM): store each memory as a versioned record with
> active, superseded, or revoked validity state, then filter retrieval by query
> scope.

Expected transfer:

- personalized conversational memory;
- RAG memory over evolving documents;
- agent run-history memory where old procedures are invalidated by later fixes;
- knowledge-update subsets of public benchmarks.
- state-validity and stale-memory benchmarks such as STALE.

Primary risk:

- the deterministic synthetic benchmark may overstate gains because entity and
  attribute fields are already given. The next stage must test extraction noise.

## Gate 3: Fairness Check

The current smoke experiment is fair for deterministic store logic because all
methods receive the same structured events and queries. It is not yet a fair
claim about end-to-end LLM memory because extraction is oracle-provided.

Allowed claim now:

- versioning separates current-state retrieval from historical `as_of` retrieval
  in a controlled setting.

Not allowed yet:

- VVM is better than Mem0, Letta, or any full memory framework.
- VVM improves real user-facing answer quality.

## Gate 4 Entry Condition

Proceed to small-sample validation only after:

- configurable synthetic data exists;
- metrics separate current accuracy, historical accuracy, stale rate, and
  scenario-level failures;
- raw predictions are saved for manual inspection.

## Gate 4 Result

Status: passed for deterministic structured events.

Small-sample run:

- 80 cases
- 180 queries
- scenarios: direct update, revoke, multi-update, stable facts

Results:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| append_only | 0.5556 | 0.2500 | 0.8000 | 0.4444 |
| latest_only | 0.5556 | 1.0000 | 0.2000 | 0.0000 |
| versioned | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

Decision:

- Continue to the next gate.
- Do not run full public benchmarks yet.
- Next module should test extraction noise, because the current experiment uses
  oracle entity, attribute, operation, and query scope fields.

## Official A-MEM Gate Result

Status: passed for official-code smoke integration.

Selected official codebase:

- `agiresearch/A-mem`

Reason:

- A-MEM provides official `AgenticMemorySystem` code with ChromaDB-backed
  retrieval and agentic memory organization.
- It is a stronger base than a self-written vector-memory baseline.

Smoke result:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw | 0.5556 | 0.6667 | 0.4667 | 0.2222 |
| official_amem_vvm_filter | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

Decision:

- Continue with official A-MEM as the primary retrieval codebase.
- Keep VVM as a post-retrieval validity module.
- Do not modify official A-MEM source code unless a later experiment requires a
  documented patch.

## Extraction-Noise Gate Result

Status: passed for both Qwen-extracted and rule-extracted synthetic small
samples. The default route is now rule-extracted to avoid paid API dependency.

Setup:

- official A-MEM retrieval code remains unmodified;
- extractor converts event/query text into structured fields;
- both raw A-MEM and A-MEM+VVM use the same extracted fields and candidates.

Qwen result:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_extracted | 0.5185 | 0.5833 | 0.4667 | 0.2593 |
| official_amem_vvm_extracted | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

Rule result:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_extracted | 0.5185 | 0.5833 | 0.4667 | 0.2593 |
| official_amem_vvm_extracted | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

Decision:

- Continue deepening the VVM-side state adjudication module.
- Do not scale yet; the next gate should add harder ambiguous state changes.
- Use the no-API rule extractor for default local iteration.

## State-Adjudication Hard-Slice Gate Result

Status: passed for no-API rule-extracted module ablation.

Setup:

- official A-MEM retrieval code remains unmodified;
- all methods use the same event stream, query set, and retrieval `k=5`;
- the rule extractor parses text without paid API calls;
- this is still a templated-data result and should not be overclaimed as noisy
  natural-language robustness.

Hard slice:

- 5 cases
- 9 queries
- scenarios: uncertain future, scoped coexistence, temporary exception, scoped
  revocation, explicit correction

Results:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_basic | 0.6667 | 0.7143 | 0.5000 | 0.1111 |
| amem_vvm_basic | 0.5556 | 0.4286 | 1.0000 | 0.2222 |
| amem_vvm_noop | 0.7778 | 0.7143 | 1.0000 | 0.0000 |
| amem_vvm_scoped_noop | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

Decision:

- Keep VVM post-retrieval filtering as the first effective module.
- Keep operation-aware `noop` adjudication as the second effective module.
- Keep scoped state keys as the third effective module.
- Next step is to add noisy natural-language variants and transfer the same
  interfaces to a public update/forgetting benchmark. Qwen can be used later as
  a small cached sanity check only if needed.

## Controlled Stage 1 Pilot

Status: passed for a mixed templated/noisy controlled pilot.

Setup:

- dataset: `data/controlled_stage1_mixed_45.jsonl`;
- 45 cases, 90 queries, 9 scenarios;
- extractor: rule;
- methods: raw A-MEM, VVM, VVM+noop, VVM+scoped, VVM+noop+scoped.

Results:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_basic | 0.6444 | 0.7091 | 0.5429 | 0.1889 |
| amem_vvm_basic | 0.7778 | 0.6364 | 1.0000 | 0.1000 |
| amem_vvm_noop | 0.8889 | 0.8182 | 1.0000 | 0.0000 |
| amem_vvm_scoped | 0.8889 | 0.8182 | 1.0000 | 0.1000 |
| amem_vvm_scoped_noop | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

Decision:

- Continue scaling Stage 1.
- Keep the factorial ablation with `noop` and `scoped` separated.
- Next validation should either run multiple seeds at this scale or increase to
  hundreds of controlled cases before public benchmark transfer.

## Controlled Stage 1 Multi-Seed Sweep

Status: passed.

Setup:

- original seeds: 31, 37, 43;
- expanded seeds: 31, 37, 43, 47, 53;
- 90 cases / 180 queries per seed;
- 450 cases / 900 queries total;
- extractor: rule;
- surface: mixed templated/parser-friendly noisy.

Updated 5-seed mean results:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_basic | 0.6111 +/- 0.0152 | 0.7073 +/- 0.0207 | 0.4600 +/- 0.0396 | 0.1778 +/- 0.0162 |
| amem_vvm_basic | 0.7778 +/- 0.0000 | 0.6364 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0811 +/- 0.0084 |
| amem_vvm_noop | 0.8889 +/- 0.0000 | 0.8182 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped | 0.8889 +/- 0.0000 | 0.8182 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0811 +/- 0.0084 |
| amem_vvm_scoped_noop | 1.0000 +/- 0.0000 | 1.0000 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |

Decision:

- Stage 1 is strong enough to proceed to noisy/stress extraction boundaries.
- The useful paper ablation is factorial: VVM, VVM+noop, VVM+scoped,
  VVM+noop+scoped.

## Controlled Stage 2 Stress Slice

Status: diagnostic pass.

Setup:

- dataset: `data/controlled_stage2_stress_27.jsonl`;
- 27 cases / 54 queries;
- surface: stress;
- compared `rule` and `gold` extractors.

Key result:

- With rule extraction, full `amem_vvm_scoped_noop` accuracy is only `0.3519`
  because extraction quality drops to event `0.7544` and query `0.7130`.
- With gold extraction, full `amem_vvm_scoped_noop` returns to `1.0000`
  accuracy and `0.0000` stale rate.

Decision:

- The current rule extractor is only a smoke extractor.
- The next paper-level noisy-language step should use public labels, a stronger
  local extractor, or a small cached LLM extractor.

## Controlled Stage 2 Qwen Stress Probe

Status: passed on a 9-scenario diagnostic slice.

Setup:

- dataset: `data/controlled_stage2_stress_qwen_probe9.jsonl`;
- 9 cases / 18 queries, one case from each stress scenario;
- compared `rule`, `gold`, and `qwen-plus` extractors;
- same official A-MEM retrieval, same `k=5`, same module ablations.

Extractor comparison:

| Extractor | Scoped Event All Fields | Scoped Query All Fields | Full Accuracy | Full Stale Rate |
|---|---:|---:|---:|---:|
| rule | 0.7500 | 0.7083 | 0.3333 | 0.0000 |
| gold | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| qwen-plus + noop-marker guard | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

Qwen ablation:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_basic | 0.5556 | 0.6364 | 0.4286 | 0.2222 |
| amem_vvm_basic | 0.7778 | 0.6364 | 1.0000 | 0.1111 |
| amem_vvm_noop | 0.8889 | 0.8182 | 1.0000 | 0.0000 |
| amem_vvm_scoped | 0.8889 | 0.8182 | 1.0000 | 0.1111 |
| amem_vvm_scoped_noop | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

Decision:

- Qwen extraction is now working and nearly matches gold on this diagnostic
  stress slice.
- The current result is strong enough that the next step is scaling the Qwen
  extractor to the full 27-case stress set, not immediately searching for a new
  algorithmic module.
- Keep the claim narrow: this is a small synthetic stress probe, not a public
  benchmark result.

## Controlled Stage 2 Full Qwen Stress Run

Status: passed.

Setup:

- dataset: `data/controlled_stage2_stress_27.jsonl`;
- output: `results/controlled_stage2_stress_27_qwen.json`;
- 27 cases / 54 queries across 9 stress scenarios;
- extractor: `qwen-plus` with a deterministic noop-marker guard in modes that
  allow `noop`;
- same official A-MEM retrieval, same `k=5`, same module ablations.

Extraction quality:

| Mode | Event All Fields | Query All Fields |
|---|---:|---:|
| basic | 0.8816 | 0.9306 |
| noop | 0.9342 | 0.9306 |
| scoped_basic | 0.9474 | 1.0000 |
| scoped | 1.0000 | 1.0000 |

Task metrics:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_basic | 0.5185 | 0.6061 | 0.3810 | 0.2037 |
| amem_vvm_basic | 0.7778 | 0.6364 | 1.0000 | 0.1111 |
| amem_vvm_noop | 0.8889 | 0.8182 | 1.0000 | 0.0000 |
| amem_vvm_scoped | 0.8889 | 0.8182 | 1.0000 | 0.1111 |
| amem_vvm_scoped_noop | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

Decision:

- The full stress run passes with Qwen plus the noop-marker guard.
- Do not trigger the fallback literature-search-and-transfer loop yet, because
  the current task direction has a clear positive validation signal.
- Next scale should be a larger controlled noisy set or a public benchmark
  transfer, not a new algorithmic module.

## Controlled Stage 1 Larger Sweep

Status: passed.

Setup:

- generated five mixed-surface seeds with 20 examples per scenario;
- dataset files: `data/controlled_stage1_mixed_seed*_n180.jsonl`;
- 900 cases / 1800 queries total;
- extractor: rule;
- same official A-MEM retrieval, same `k=5`, same module ablations.

Updated 5-seed mean results:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate |
|---|---:|---:|---:|---:|
| official_amem_raw_basic | 0.6122 +/- 0.0155 | 0.7000 +/- 0.0161 | 0.4743 +/- 0.0172 | 0.1878 +/- 0.0085 |
| amem_vvm_basic | 0.7778 +/- 0.0000 | 0.6364 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0856 +/- 0.0023 |
| amem_vvm_noop | 0.8889 +/- 0.0000 | 0.8182 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |
| amem_vvm_scoped | 0.8889 +/- 0.0000 | 0.8182 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0856 +/- 0.0023 |
| amem_vvm_scoped_noop | 1.0000 +/- 0.0000 | 1.0000 +/- 0.0000 | 1.0000 +/- 0.0000 | 0.0000 +/- 0.0000 |

Decision:

- Controlled module validation is complete for this project round.
- The three gain modules are clear: VVM, noop adjudication, and scoped keys.

## Controlled Stage 2 Larger Stress and Qwen Cache Run

Status: passed.

Setup:

- generated `data/controlled_stage2_stress_90.jsonl`;
- ran rule and gold extractors on all 90 stress cases / 180 queries;
- ran `qwen-plus` on a cached 45-case subset / 95 queries;
- added incremental Qwen cache writes so long API runs can be resumed.

Results:

| Extractor | Scope | Full Accuracy | Full Stale Rate | Scoped Event All Fields | Scoped Query All Fields |
|---|---|---:|---:|---:|---:|
| rule | 90 cases | 0.3444 | 0.0000 | 0.77 | 0.71 |
| gold | 90 cases | 1.0000 | 0.0000 | 1.00 | 1.00 |
| qwen-plus | 45 cases | 1.0000 | 0.0000 | 1.00 | 1.00 |

Decision:

- The state-validity modules remain effective under freer phrasing when
  extraction is correct.
- The paper should frame extraction robustness as the main remaining limitation,
  not as a failure of the memory-state algorithm.

## Public Benchmark Retrieval Transfer

Status: partial pass.

Setup:

- LoCoMo: 10 conversations, 2541 extracted observations, 1542 QA pairs, `k=5`.
- LongMemEval: 211 knowledge-update / temporal-reasoning questions, `k=5`.
- No reader model or LLM judge was used; these are retrieval/evidence checks.

Results:

| Benchmark | Method | Recall@any | Recall@frac | MRR | Stale Recall |
|---|---|---:|---:|---:|---:|
| LoCoMo | raw_amem | 0.6141 | 0.5298 | 0.4718 | 0.1743 |
| LoCoMo | amem_recency_weighted | 0.5921 | 0.5103 | 0.3844 | 0.1367 |
| LongMemEval | bm25 | 0.9716 | 0.9142 | 0.9126 | n/a |
| LongMemEval | dense_minilm | 0.9431 | 0.8439 | 0.8184 | n/a |
| LongMemEval | hybrid | 0.9763 | 0.9215 | 0.8852 | n/a |
| LongMemEval | recency | 0.2701 | 0.1428 | 0.1248 | n/a |

Decision:

- LoCoMo supports the stale-retrieval motivation but also shows a recall/stale
  tradeoff for simple recency reranking.
- LongMemEval is currently a strong lexical/hybrid retrieval benchmark, so any
  paper-level reader QA must include BM25/hybrid baselines.
- Do not overclaim the current A-MEM LongMemEval wrapper; its 30-item diagnostic
  was weak and should be treated as integration risk.

## Reader QA and Mem0 Framework Comparison

Status: partial pass.

Setup:

- Controlled reader QA: `qwen-plus` reader, balanced 45-case stress subset, 90
  queries, same prompt and exact/null/stale scorer for all evidence methods.
- Framework comparison: balanced 18-case stress subset, 36 queries, same Qwen
  reader; Mem0 installed in isolated `.venv-mem0` with `mem0ai==2.0.2`.
- Public reader QA: LongMemEval 30-question knowledge-update subset, Qwen reader
  over BM25/dense/hybrid/recency retrieved sessions.

Controlled reader QA:

| Evidence Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate | Avg Evidence Chars |
|---|---:|---:|---:|---:|---:|
| raw_amem | 0.9778 | 0.9636 | 1.0000 | 0.0222 | 74.4 |
| amem_vvm_scoped_noop | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 28.8 |
| bm25 | 0.9778 | 0.9636 | 1.0000 | 0.0222 | 74.4 |
| full_context | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 74.4 |

Same-subset framework comparison:

| Method | Accuracy | Current Accuracy | As-of Accuracy | Stale Rate | Avg Evidence Chars |
|---|---:|---:|---:|---:|---:|
| raw_amem | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 74.1 |
| amem_vvm_scoped_noop | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 28.6 |
| mem0_raw | 0.9722 | 0.9545 | 1.0000 | 0.0278 | 74.1 |
| mem0_infer | 0.9444 | 1.0000 | 0.8571 | 0.0000 | 111.9 |

LongMemEval knowledge-update reader QA:

| Retrieval Method | Exact | Token F1 | Contains Gold | Retrieval Recall@any |
|---|---:|---:|---:|---:|
| bm25 | 0.2000 | 0.2427 | 0.2333 | 1.0000 |
| dense_minilm | 0.2333 | 0.2731 | 0.2333 | 0.9667 |
| hybrid | 0.2000 | 0.2398 | 0.2000 | 1.0000 |
| recency | 0.1000 | 0.1133 | 0.1000 | 0.3667 |

Decision:

- The VVM adapter still helps after adding a reader: it reaches full controlled
  reader QA accuracy and uses much shorter evidence.
- Mem0 infer is a credible framework baseline for current facts, but it is not
  designed to preserve explicit historical `as_of` answers and uses extra LLM
  calls during memory updates.
- Public reader QA is currently diagnostic only. Retrieval is strong, but the
  simple reader prompt/scorer is not good enough for a strong end-to-end claim.
