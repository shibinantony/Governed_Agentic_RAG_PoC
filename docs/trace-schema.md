# Per-Run Trace Schema

## Purpose and implementation status

Every normal or agentic execution creates one JSON Lines file:

```text
logs/<run_id>.jsonl
```

The public result contains the same `run_id`, the trace path, and the final event hash. This makes an answer or controlled abstention traceable to one execution record without copying the raw question, document text, or answer into the trace.

This document first specifies the **implemented version 1.0 format** in `governed_agentic_rag/tracing.py`. The final section lists recommended production hardening separately. A recommendation must not be interpreted as a feature of the current verifier.

The trace is governance evidence about application control flow. It is not chain-of-thought, proof that a model decision was correct, or an immutable audit ledger.

## File lifecycle

The current `TraceWriter` performs these steps:

1. The runner generates a UUIDv4 `run_id`; the writer rejects a value that is not a UUID.
2. The writer resolves `logs/<run_id>.jsonl` beneath the configured log directory and rejects an escaped path.
3. It creates the directory when needed and opens the run file with exclusive `x` mode. An existing trace is not overwritten.
4. It writes one compact UTF-8 JSON object per line.
5. After every event it calls `flush()` and `os.fsync()`.
6. The runner writes `run_completed` before constructing and returning a successful `RAGResult`.
7. On an execution exception it attempts to append `run_failed`, then re-raises the exception.
8. It closes the file in `finally`.

If a trace append or synchronization fails, the run raises an error rather than returning an output labelled as governed. The attempted `run_failed` append can also fail when the underlying storage is unavailable; consequently, a failed run can leave an incomplete trace.

Live `logs/*.jsonl` files are ignored by Git. The committed files under `examples/traces/` use only the synthetic public corpus and are demonstration fixtures, not operational evidence.

## Implemented event envelope

`TraceWriter.append()` emits the following top-level fields on every line:

| Field | Current type | Current meaning |
|---|---|---|
| `schema_version` | string | Trace format version; currently `1.0` |
| `app_version` | string | PoC application version; currently `1.0.0` |
| `policy_version` | string | Application policy label; currently `poc-governance-v1` |
| `timestamp_utc` | string | Application clock in UTC using Python ISO format |
| `run_id` | string | UUID shared by every event in one file |
| `sequence` | integer | Monotonic event number starting at `1` |
| `mode` | string | `normal` or `agentic` as supplied by the runner |
| `event_type` | string | `run_started`, `node_completed`, `run_completed`, or `run_failed` in the current runners |
| `node` | string | `START`, `END`, `ERROR`, or a graph node name |
| `iteration` | integer | Retrieval attempt associated with the event; `0` before retrieval |
| `objective_sha256` | string | SHA-256 of the normalized objective passed to the runner |
| `query_sha256` | string | SHA-256 of the current query supplied with this event |
| `document_ids` | array of strings | IDs of documents associated with the event |
| `retrieval_scores` | object | Document-ID-to-rounded-score mapping for associated documents |
| `decision` | string | Structured next action or terminal status |
| `reason_code` | string | Low-cardinality reason code; empty where none is supplied |
| `citation_ids` | array of strings | Citation IDs associated with generation or terminal output |
| `details` | object | Small event-specific values such as coverage, model ID, or answer hash |
| `previous_event_hash` | string | Prior event hash, or 64 zeroes for sequence `1` |
| `event_hash` | string | SHA-256 of canonical event content excluding only this field |

There is no top-level `status`, `duration_ms`, policy digest, principal identity, rejected-document count, or explicit access-policy event in version 1.0. The effective answer/abstention status appears in `decision` on generation and terminal events, and in the public `RAGResult.status`.

The verifier requires this exact field set, validates the core field types and hash shapes, and rejects unsupported `schema_version`, mode, or event type values. It does not yet validate event-specific `details` schemas or low-cardinality node/decision/reason allowlists.

## Current event paths

### Normal RAG

The normal baseline emits:

```text
run_started / START
node_completed / retrieve_context
node_completed / generate_output
run_completed / END
```

If execution raises, it attempts `run_failed / ERROR` instead of returning a result.

### Agentic RAG

The agentic path emits:

```text
run_started / START
node_completed / retrieve_context      iteration 1
node_completed / grade_documents       iteration 1
[node_completed / rewrite_query        iteration 1]
[node_completed / retrieve_context     iteration 2]
[node_completed / grade_documents      iteration 2]
[node_completed / rewrite_query        iteration 2]
[node_completed / retrieve_context     iteration 3]
[node_completed / grade_documents      iteration 3]
node_completed / generate_output
run_completed / END
```

Square-bracketed records depend on the grade. The route is captured in the grading event's `decision` (`generate`, `rewrite`, or `abstain`) rather than in a separate `route_selected` event. A rewrite event records `decision=retrieve_again`. No implemented path permits retrieval attempt `4`.

The final insufficient grade routes to `generate_output`, which emits a fixed controlled abstention and reason code `MAX_ATTEMPTS_WITHOUT_EVIDENCE` without asking the model to invent an answer.

## Event details used by the PoC

### `run_started`

Both modes record the selected `model_id` and `top_k` in `details`. Agentic mode also records `maximum_retrieval_attempts: 3`.

The event hashes the objective and current query at the top level. It does not record a policy digest, the group list, tenant, clearance, provider endpoint, or document content.

### Retrieval completion

The `retrieve_context` event records:

- the attempt in `iteration`;
- current-query hash;
- authorized returned `document_ids`;
- a score map in `retrieval_scores`;
- `decision=grade` for Agentic RAG or `decision=generate` for normal RAG; and
- a reason code identifying completion.

The in-memory store filters tenant, group, and classification authorization before calculating similarity. Version 1.0 does not emit a separate access-policy event, rejected count, or policy digest. Therefore the trace shows which documents crossed the retrieval boundary, while the pre-scoring enforcement claim is supported by code inspection and tests rather than by a dedicated runtime event.

### Grading completion

`grade_documents` records:

- the route in `decision`;
- a typed reason code;
- associated retrieved document IDs and scores;
- coverage rounded to four decimal places; and
- `approved_document_ids` inside `details`.

The deterministic adapter returns a `GradeResult` dataclass. The node verifies that approved IDs are a subset of the retrieved IDs and fails closed on any exception. It does not parse provider JSON in the current PoC.

### Rewrite completion

`rewrite_query` uses the rewritten query as the source for `query_sha256`, records `decision=retrieve_again`, and places only `query_history_length` in `details`. Raw original or rewritten query text is not logged.

### Generation completion

`generate_output` records:

- `decision=answered` or `decision=abstained`;
- a reason code such as `GROUNDED_ANSWER`, `GENERATION_FAILED_CLOSED`, or `MAX_ATTEMPTS_WITHOUT_EVIDENCE`;
- grader-approved document IDs and scores supplied to generation;
- returned citation IDs; and
- `details.answer_sha256`.

In this PoC, “grounded” means the deterministic generator extracts statements from approved documents and the application validates citation syntax, agreement between inline and returned citations, membership in the approved ID set, the presence of a citation on each substantive sentence, and that each normalized cited claim is an exact substring of every approved document it cites. This is stronger than citation presence alone, but it is still an extractive check rather than an independent semantic-entailment judgment.

### Terminal events

`run_completed` repeats terminal decision, reason code, citation IDs, and `answer_sha256`. It records the final retrieval iteration. The public `RAGResult` separately returns status, answer, citations, retrieval-attempt count, rewrite count, termination reason, trace path, and final event hash.

`run_failed` records the exception class name in `reason_code`. The Agentic runner currently uses iteration `0` for this event, while normal mode uses iteration `1`; consumers must not infer the precise failing attempt from this field in version 1.0.

## Canonicalization and hash chaining

The implemented algorithm is:

1. Build the event with every field except `event_hash`, including `previous_event_hash`.
2. Serialize with `json.dumps` using `ensure_ascii=False`, `sort_keys=True`, compact separators `(',', ':')`, and `allow_nan=False`.
3. Encode that canonical string as UTF-8.
4. Compute SHA-256 over those canonical bytes.
5. Store the lowercase hexadecimal result as `event_hash`.
6. Write the now-complete event using the same canonical serializer plus `\n`.
7. Copy this `event_hash` to the next record's `previous_event_hash`.

In notation:

```text
event_hash[n] = SHA256(canonical_json(event[n] without event_hash))
event[n].previous_event_hash = event_hash[n-1]
```

For sequence `1`, `previous_event_hash` is 64 zero characters. The prior digest is included as a field inside the canonical JSON. It is **not** separately decoded or prepended to the hash input.

## What the current verifier checks

`py -m governed_agentic_rag verify-trace <path> --pretty` invokes `verify_trace()` and returns process exit code `0` for valid or `1` for invalid.

The implemented verifier checks:

1. The file is readable, valid UTF-8, non-empty, and contains no blank event line.
2. Every line is a JSON object with no duplicate key or non-finite JSON constant.
3. Every event has the exact version 1.0 field set and supported `schema_version`.
4. Run ID parses as UUID; timestamp parses with a UTC offset; mode and event type are allowlisted.
5. Sequence and iteration are true integers; sequence is positive and iteration is in `0..3`.
6. Hash fields are 64 lowercase hexadecimal characters; document/citation arrays, score map, and details object have the expected core types.
7. `sequence` equals the one-based line position.
8. `previous_event_hash` matches the last verified event hash, including the zero genesis value.
9. Recomputed canonical content matches `event_hash`.
10. Every event uses the same run ID, mode, and objective hash.
11. No event follows a terminal `run_completed` or `run_failed` event.
12. The first event is `run_started` and the last event is terminal.

On success it reports `valid`, reason `TRACE_VERIFIED`, event count, run ID, and final event hash. On failure it reports `valid: false`, a stable reason code, and the number of events verified before the failure.

## What the current verifier does not check

Version 1.0 does **not** currently validate:

- filename stem against `run_id`;
- exact supported `app_version` or `policy_version` values beyond requiring strings;
- timestamp ordering or independently trusted time;
- known node, decision, or reason-code allowlists;
- graph-transition validity beyond the `0..3` iteration range;
- correspondence between `document_ids` and `retrieval_scores` keys;
- citation membership, answer-hash correctness, or event-specific `details` schemas;
- correlation against a separately supplied public `RAGResult`; or
- whether the logged event truthfully reflects an underlying retrieval or model call.

Those are production-hardening opportunities and should not be attributed to the current verifier. The application tests separately establish selected loop, authorization, privacy, and citation behaviors.

## Linking output to evidence

A public result has this shape:

```json
{
  "run_id": "generated UUID",
  "mode": "agentic",
  "status": "answered",
  "answer": "Grounded response [document-id].",
  "citations": ["document-id"],
  "retrieval_attempts": 2,
  "query_rewrites": 1,
  "termination_reason": "GROUNDED_ANSWER",
  "trace_file": "logs/<run_id>.jsonl",
  "final_event_hash": "64 lowercase hexadecimal characters"
}
```

To correlate it:

1. verify the referenced trace;
2. compare output `run_id` with verifier `run_id`;
3. compare output `final_event_hash` with verifier `final_event_hash`;
4. hash the exact UTF-8 answer and compare it with terminal `details.answer_sha256`; and
5. compare output citations and termination reason with the terminal record.

Steps 4 and 5 are currently manual consumer checks; the trace verifier does not accept a result object or perform them automatically.

## Data minimization and privacy

The writer does not log raw objectives, rewritten queries, document text, or answers. It records hashes, document IDs, scores, citations, model ID, decisions, and bounded details.

It must never be extended to record:

- API keys, bearer tokens, passwords, cookies, private keys, or connection strings;
- authorization headers or provider response bodies;
- raw identity tokens or unrestricted group rosters;
- embeddings, hidden model reasoning, or chain-of-thought; or
- unbounded exception strings.

Metadata-only does not mean anonymous. Document IDs, score patterns, reason codes, timing, and hashes can reveal information. Hashing does not protect a predictable, low-entropy question from dictionary guessing. Production deployments may require keyed hashing, pseudonymous IDs, encryption, access control, purpose limitation, retention, deletion, residency, and privacy review.

## Integrity and governance limitations

The current file is **append-only by application behavior** and **tamper-evident under the implemented checks**. It is not tamper-proof or immutable:

- a privileged filesystem user can delete the file;
- a privileged user can alter all records and recompute the unkeyed chain;
- a compromised process can write a truthful-looking false event;
- application time is not independently witnessed;
- local durability is not centralized acknowledgement or disaster recovery;
- an omitted run leaves no discoverable gap because there is no external run ledger; and
- a valid chain proves internal consistency, not factual correctness or regulatory compliance.

## Recommended production hardening—not implemented

A production trace format and verifier should build on the implemented strict parser and add:

- a published machine-readable JSON Schema matching the existing exact-field/type validation;
- exact supported application/policy-version, node, decision, and reason-code allowlists;
- filename/run-ID correlation checks;
- timestamp ordering, route-transition, document/score, citation, and terminal-result validation;
- a dedicated pre-retrieval policy event with a non-secret effective-policy digest;
- an explicit rejected-document count from a defense-in-depth result check;
- deadlines and duration fields using a monotonic clock for performance measurement;
- HMAC or digital signatures using a separately controlled managed key;
- trusted timestamps and synchronous forwarding to protected centralized storage;
- WORM/retention controls, encryption, backup, access monitoring, and reconciliation; and
- a verifier that accepts both result and trace, checks their correlation, and supports every retained schema version.

Any change to required fields or canonicalization must increment `schema_version` and retain immutable fixture traces for each supported version. An unknown version should fail closed rather than being silently reinterpreted.
