# Module Registry

The project should treat each idea as a separable module. Do not merge modules
until individual evidence exists.

## Module Interfaces

### Memory Event

Input fields:

- `timestamp`
- `entity`
- `attribute`
- `value`
- `operation`: `upsert` or `revoke`
- `text`: source evidence

### Memory Query

Input fields:

- `timestamp`
- `entity`
- `attribute`
- `scope`: `current` or `as_of`
- `as_of`: timestamp for historical queries

Output:

- answer value or `None`
- optional evidence record IDs in later stages

## Candidate Modules

| Module | Placement | Algorithmic idea | Current status |
|---|---|---|---|
| VVM: Versioned Validity Memory | storage + retrieval filter | Keep all versions, but mark only current valid records active | implemented smoke version |
| A-MEM Retriever Adapter | retrieval | Use official A-MEM `AgenticMemorySystem` as candidate memory retriever | implemented smoke version |
| Temporal Query Router | query parser | Decide whether a query asks for current or historical state | planned |
| Conflict Linker | write/update | Link a new event to superseded memories by entity/attribute and later semantic conflict | partial deterministic version |
| Evidence-Aware FAMA | evaluation | Penalize answers supported by revoked or superseded evidence | planned |
| Extraction Noise Adapter | write/update | Convert natural language turns into structured events with confidence | rule and Qwen small validation passed |
| State Adjudicator: Noop Operation | write/update | Add `noop` for uncertain, hypothetical, future-only, and temporary mentions that should not overwrite stable state | hard-slice validation passed |
| State Adjudicator: Scoped State Keys | write/update + query parse | Preserve contextual facts with keys such as `drink@work` and `phone@home` so scoped facts can coexist or be revoked independently | hard-slice validation passed |
| Qwen Extraction Adapter | write/query parse | Extract event/query fields from natural-language text through DashScope OpenAI-compatible API | passed small validation |
| Extractor Interface | write/query parse | Switch among `rule`, `gold`, and `qwen` extractors without changing memory modules | implemented |
| Rule Extraction Adapter | write/query parse | Deterministic zero-cost parsing for templated data and fast local smoke tests | passed small validation |

## Compatibility Matrix

| Module x Baseline | Compatible? | Expected benefit | Risk |
|---|---|---|---|
| VVM + append-only | no | append-only has no validity state | serves only as weak baseline |
| VVM + latest-only | partial | restores historical queries that latest-only loses | may have similar current accuracy |
| VVM + vector retrieval | yes | filter stale candidates after semantic retrieval | needs embedding dependency |
| VVM + official A-MEM | yes | preserves A-MEM candidate recall while suppressing stale/revoked candidates | passed smoke test |
| VVM + graph memory | yes | validity state can be node/edge metadata | more engineering |
| Temporal Router + VVM | yes | separates current vs historical intent | LLM parser errors |
| Evidence-Aware FAMA + any method | yes | detects stale evidence use | requires evidence outputs |
| State Adjudicator + VVM | yes | moves stale filtering to write time | needs robust conflict detection |
| Qwen Extraction Adapter + A-MEM + VVM | yes | tests whether gains survive non-oracle field extraction | passed small validation |
| Noop Operation + A-MEM + VVM | yes | prevents false updates before retrieval filtering | passed offline hard-slice ablation |
| Scoped State Keys + A-MEM + VVM | yes | prevents false conflicts between context-limited facts | passed offline hard-slice ablation |
| Rule Extraction Adapter + A-MEM + VVM | yes | removes paid API dependency from default validation | passed no-API small validation |

## Deepening Rule

Only deepen a module if it wins on at least one meaningful metric without
creating an unfair comparison:

- lower stale rate at similar current accuracy;
- better historical accuracy at similar stale rate;
- lower cost at similar quality;
- clearer failure diagnosis.
