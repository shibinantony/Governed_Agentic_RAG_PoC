# Architecture

## Purpose

This proof of concept demonstrates the architectural difference between a conventional retrieval-augmented generation (RAG) pipeline and a bounded, traceable Agentic RAG workflow. It is intentionally small enough to read end to end. The design favors visible control points over framework abstraction.

The repository uses the word **governed** in a deliberately limited sense: the application demonstrates enforceable controls and emits evidence that those controls ran. It does not claim that a local Python process and local log directory provide enterprise-grade governance on their own.

## Scope and invariants

The implementation has six non-negotiable invariants:

1. Authorization metadata is converted into a mandatory vector-store filter **before** similarity search or scoring.
2. An Agentic RAG run can enter `retrieve_context` no more than three times.
3. Retrieved context is graded before it can be used to answer the objective.
4. A factual answer can cite only document chunks returned by the authorized retrieval path.
5. Insufficient or unverifiable evidence produces a controlled abstention, not a best-effort answer.
6. Every returned answer or abstention is associated with a completed, per-run JSONL trace.

These invariants belong to deterministic application code. Prompt wording can support them, but prompt instructions alone are not treated as controls.

## Normal RAG and Agentic RAG

Both examples use the same retrieval, model, policy, and tracing interfaces so the orchestration difference remains visible.

| Concern | Normal RAG | Agentic RAG |
|---|---|---|
| Retrieval | One retrieval | Up to three retrieval attempts |
| Relevance assessment | Context is passed directly to generation | A grader decides whether context is sufficient |
| Query correction | None | An insufficient query can be rewritten and retried |
| State | Question, documents, answer | Original objective, current query, history, documents, grade, attempt count, result |
| Control flow | Linear | Conditional and cyclical |
| Insufficient context | Generator may still attempt an answer unless constrained | Deterministic abstention after the bounded loop |
| Cost and latency | Relatively predictable | Dependent on branch path, but capped |
| Risk surface | Retrieval and generation | Retrieval, grading, routing, rewriting, generation, and accumulated state |

“Agentic” therefore refers to explicit state, a model-assisted decision, conditional routing, and a corrective loop. Merely making several LLM calls does not make a workflow agentic.

## System context

```mermaid
flowchart LR
    U[CLI user] --> I[Input validation]
    I --> PC[Trusted policy context]
    PC --> O[Normal or LangGraph orchestrator]
    O --> VS[(Vector store)]
    O --> LLM[Swappable LLM adapter]
    O --> TW[Per-run trace writer]
    TW --> JL[(Hash-chained JSONL)]
    O --> OUT[Answer or abstention\nrun ID and final trace hash]
    V[Offline trace verifier] --> JL
```

The user question is untrusted input. Document text is also untrusted input because retrieved content can contain malicious instructions. Identity, tenant, group membership, clearance, loop limits, and logging policy are control-plane values and must not be derived from the question or from retrieved text.

## Agentic execution graph

```mermaid
flowchart TD
    S([START]) --> R[retrieve_context\nincrement retrieval attempt]
    R --> G[grade_documents]
    G -->|sufficient| GEN[generate_output]
    G -->|insufficient and attempt < 3| W[rewrite_query]
    W --> R
    G -->|insufficient and attempt = 3| ABS[controlled abstention]
    GEN --> CV[citation and provenance validation]
    CV -->|valid| DONE[write terminal trace event]
    CV -->|invalid| ABS
    ABS --> DONE
    DONE --> E([END])
```

The controlled abstention may be implemented inside `generate_output` to keep the public graph focused on the four educational nodes. It must not invoke unconstrained generation when the grade is insufficient.

### Retrieval-attempt semantics

The iteration counter means **retrieval attempts**, not graph transitions or rewrite calls.

- It starts at `0`.
- Conditional routing prevents a fourth entry; `retrieve_context` computes the next attempt and returns the incremented value with its search result.
- Valid values after retrieval are `1`, `2`, and `3`.
- An insufficient grade at attempts `1` or `2` routes to `rewrite_query`.
- An insufficient grade at attempt `3` routes to abstention.
- No exception, invalid grader response, or query rewrite is allowed to reset or decrement the counter.

This definition makes the limit deterministic and testable. A successful third retrieval can still generate an answer. A failed third retrieval cannot start a fourth search.

## Working state

LangGraph state is a `TypedDict` with explicit fields rather than an unstructured message history.

| Field | Purpose | Governance relevance |
|---|---|---|
| `run_id` | Internally generated unique run identifier | Links output to one trace file |
| `original_objective` | Immutable normalized user objective | Prevents query rewriting from changing the requested task |
| `current_query` | Query currently sent to retrieval | Makes each corrective attempt observable |
| `query_history` | Ordered retrieval-query hashes or values, depending on log policy | Supports loop diagnosis |
| `retrieved_documents` | Authorized chunks and retrieval scores | Defines the evidence boundary |
| `retrieval_attempts` | Number of retrieval attempts already made | Enforces deterministic termination |
| `grade_sufficient` | Grader decision after application validation | Drives conditional routing |
| `approved_document_ids` | Grader-approved subset | Constrains generation and citations |
| `grade_reason_code` | Bounded diagnostic reason code | Explains routing without granting authority |
| `final_answer` | Cited answer or controlled abstention | User-visible result |
| `citations` | Validated evidence identifiers | Connects claims to authorized chunks |
| `status` | `running`, `answered`, or `abstained` | Makes result handling explicit |
| `termination_reason` | Success, exhaustion, validation failure, or system failure | Makes the terminal state explicit |

Policy context should be immutable configuration supplied to the application, not mutable graph state that an LLM can rewrite.

## Component responsibilities

### Input and configuration boundary

The current CLI requires a non-empty objective, constrains `top_k` to `1..20`, restricts classification clearance to known values, and keeps access-context arguments separate from question text. It does **not** enforce an objective length limit, authenticate the supplied tenant or groups, select an external provider, or load credentials. Those belong to a production input and identity boundary.

### Access-policy evaluator

The current retriever receives separately supplied access-context values:

- tenant identifier;
- principal group membership;
- maximum classification clearance.

They are logically control-plane values, but the CLI demonstration does not authenticate them. A production caller must derive them from trusted identity and policy services rather than letting a user self-assert access.

The current in-memory store evaluates authorization before similarity scoring. It requires the same tenant, a wildcard or allowed-group intersection, and a known document classification no higher than the supplied clearance. The corpus loader validates required core strings, ACL and keyword list shapes, and known classifications; search rechecks authorization metadata. The PoC still does not authenticate CLI-supplied access context.

For a vector store that supports metadata filtering, the predicate is pushed into the search operation. For the in-memory teaching store, filtering occurs before similarity scores are calculated. Fetching an unrestricted top set and removing unauthorized chunks afterward is not considered equivalent, because unauthorized content has already crossed the retrieval boundary.

The current PoC does not perform a second metadata revalidation after `search()` returns. A defense-in-depth result check is a production hardening item, especially for a remote vector-store adapter.

### Retriever

The retriever exposes `search(query, top_k, tenant_id, groups, clearance)`. Both normal and agentic examples use it. The store returns stable document identifiers, source records, text, and a score. The score assists retrieval but is not treated as proof that a document answers the objective.

### LLM adapter

The orchestration code depends on the `ModelAdapter` protocol, not on a provider SDK. The bundled `DeterministicDemoModel` permits the complete branch behavior to run without credentials. External API and air-gapped local adapters are extension seams; they are **not implemented or security-approved integrations** in this repository.

Changing the adapter does not bypass policy filtering, the iteration cap, citation checks, abstention, or tracing. Those remain application responsibilities. A real provider adapter must add strict validation at its own untrusted-response boundary.

### `retrieve_context`

This node:

1. is reached only through a graph route that has not exhausted the three-attempt bound;
2. increments the attempt counter;
3. applies the mandatory authorization filter;
4. searches the vector store;
5. records returned document IDs, scores, and outcome in the trace.

An access-policy, store, or trace exception prevents a normal result from being returned and is recorded as `run_failed` when the trace remains writable. The current implementation does not convert every store failure into a typed public result.

### `grade_documents`

The grader receives the immutable objective plus the authorized retrieved chunks. It must determine whether the evidence directly and sufficiently covers the material objective, not merely whether the text is topically similar.

The bundled adapter returns a typed `GradeResult`. The node validates the boolean decision, finite `0..1` coverage, tuple of string IDs, allowlisted non-sensitive reason code, and approved-ID subset. Any invalid value or exception is treated as insufficient with `GRADER_FAILED_CLOSED`. There is no external JSON-response parser in this PoC; an external adapter would require its own strict boundary validation.

An LLM grader remains fallible. The trace records its decision for review; it does not convert a probabilistic judgment into objective truth.

### `rewrite_query`

The rewrite node can improve retrieval vocabulary and specificity, but it cannot replace the original objective. Rewrites are length-limited, normalized, and recorded as hashes by default. The original objective remains unchanged throughout the run.

Only an insufficient grade at attempts `1` or `2` can reach this node. A rewrite failure uses a bounded deterministic fallback or proceeds toward fail-closed termination according to configuration; it never resets the retrieval count.

### `generate_output`

Generation sees only the grader-approved subset of authorized chunks. The answer must cite stable chunk IDs using the documented citation form. Application validation rejects:

- unknown citations;
- citations to a retrieved but grader-rejected chunk;
- factual statements without citations under the strict policy; and
- disagreement between inline citations and the citation tuple returned by the adapter.

The deterministic generator extracts source sentences before adding citations. The validator checks syntax, allowlist membership, and that every normalized cited claim is an exact substring of every approved document it cites. This is an extractive grounding check, not an independent semantic-entailment model or proof that the source is true.

If evidence was not sufficient after the third retrieval, `generate_output` returns a fixed abstention message and does not ask the model to improvise an answer.

### Trace writer and verifier

Each run creates `logs/<run_id>.jsonl` using an internally generated UUID and exclusive file creation. Each event has a monotonic sequence number and includes `previous_event_hash`. The writer flushes and calls `fsync` for each record before a final response is released.

The verifier strictly checks JSON object shape, duplicate/non-finite values, schema version, UUID and UTC timestamp syntax, core field types, mode/event allowlists, iteration range, run/mode/objective consistency, sequence, hash chain, first `run_started`, terminal presence, and absence of records after termination. It does not validate filename correlation, graph-transition semantics, citations, answer hashes, or event truthfulness. Exact checks are specified in [trace-schema.md](trace-schema.md).

## End-to-end data flow

1. Validate the non-empty objective and CLI settings implemented by the PoC.
2. Generate a run ID and durably record `run_started`.
3. Apply tenant, group, and classification authorization before similarity scoring.
4. Retrieve authorized chunks and trace their identifiers and scores.
5. Grade sufficiency and validate approved IDs against retrieved IDs.
6. Either generate, rewrite and retry, or abstain at the bound.
7. Validate citation syntax, correspondence, and approved-ID membership.
8. Record the answer hash, citation IDs, attempt count, termination reason, and final event hash.
9. Flush the terminal event.
10. Return the answer or abstention with the run ID and trace reference.

If tracing becomes unavailable before step 9, the run fails and does not return a result labeled as governed.

## Trust boundaries

| Boundary | Untrusted side | Trusted enforcement |
|---|---|---|
| User input | Objective and future API payload | Current non-empty check and CLI constraints; length limits are not implemented |
| Corpus ingestion | Text and supplied metadata | Ingestion validation, source ownership, metadata policy |
| Retrieval | Query and vector similarity | Authorization filtering before scoring; post-result recheck is a roadmap item |
| Model adapter | Grade, rewrite, answer, and reasons | Typed protocol, approved-ID check, citation allowlist, deterministic routing limits |
| Future external provider | Network endpoint and provider operations | Not implemented; would require endpoint, TLS, egress, and response controls |
| Audit evidence | Local process and filesystem | Exclusive file creation, sequential writes, hash chain, verifier |

## Failure behavior

| Condition | Required outcome |
|---|---|
| Missing required corpus metadata | Corpus load fails; no run begins |
| Unknown document classification or clearance | Deny the document during search |
| Retrieval implementation error | Attempt `run_failed`; raise rather than generate from absent evidence |
| Empty result | Grade as insufficient and retry only within the bound |
| Grader exception or unknown approved ID | Treat as insufficient with `GRADER_FAILED_CLOSED` |
| Rewrite failure | Use bounded safe fallback or fail closed; retain objective and counter |
| Unknown, missing, or mismatched citation | Reject generated answer and abstain |
| Model generation exception | Abstain with `GENERATION_FAILED_CLOSED`, not partial model text |
| Trace create/write/flush failure | Do not release a governed answer |
| Third insufficient retrieval | Controlled abstention and terminal trace event |

## Deployment assumptions

The PoC assumes a single local process, one writer per run, sample non-sensitive data, and a trusted local operator. Per-run files avoid concurrent writers to the same trace. The deterministic model and in-memory vector store are teaching defaults, not enterprise substitutes. Tenant, group, and clearance CLI values demonstrate an enforcement location; they are not authenticated identity claims.

When using an external model, the operator is responsible for determining whether the objective and retrieved text are permitted to leave the trust boundary. Selecting a provider in configuration is not itself an approval decision.

## Explicit limitations

- Local JSONL files are not immutable or independently anchored audit records.
- Hash chaining detects many changes but cannot stop an authorized filesystem user from deleting a file or recomputing an entire chain.
- The PoC has no enterprise identity provider, role lifecycle, approval workflow, legal hold, retention engine, SIEM export, or WORM storage.
- Metadata authorization is meaningful only if ingestion metadata is trustworthy and maintained.
- A grader can produce false positives or false negatives.
- Citations establish application-level provenance, not the truth or current validity of source content.
- Prompt isolation and output validation reduce prompt-injection risk but do not eliminate it.
- Model, embedding, and dependency versions can change behavior unless pinned and evaluated.
- A bounded loop limits amplification; it does not make resource use free or guarantee a useful answer.
- The design does not replace human review for consequential decisions.

Production hardening would require external identity and policy enforcement, signed or externally anchored events, centralized protected logging, retention controls, observability, red-team testing, quality evaluation, incident response, and business-owner approval.
