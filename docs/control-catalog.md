# Governance Control Catalog

## Purpose

This catalog identifies the controls demonstrated by the Governed Agentic RAG PoC, where each control is enforced, and what evidence a reviewer can inspect. It separates an implemented application control from a production governance claim.

The control types used here are:

- **Preventive:** blocks an unsafe action before it occurs.
- **Detective:** records or identifies an unsafe or unexpected condition.
- **Corrective:** moves execution into a bounded safe state after a problem is detected.

No individual control is sufficient. The governance story is the combination of policy boundaries, deterministic enforcement, grounded output, audit evidence, and explicit residual risk.

## Control catalog

| ID | Control | Type | Status | Enforcement point and evidence | PoC limitation |
|---|---|---|---|---|---|
| GOV-01 | Access context is separate from question text | Preventive | Implemented, unauthenticated | CLI passes tenant, groups, and clearance separately to the runner | No enterprise identity provider verifies those self-supplied values |
| GOV-02 | Malformed authorization metadata is rejected | Preventive | Implemented for the PoC schema | Loader validates required non-empty core strings, ACL/keyword list shapes, and known classifications; search rechecks metadata | Metadata correctness and ownership still depend on corpus stewardship |
| GOV-03 | Authorization is applied before similarity scoring | Preventive | Implemented for the in-memory store | `_authorized()` is called before `_cosine()`; restricted-document test; trace shows returned IDs | No dedicated policy event or rejected count; remote store semantics would need separate proof |
| GOV-04 | Returned metadata is revalidated after search | Preventive / Detective | Production roadmap | Recommended boundary before graph state/model prompting | Not implemented in the PoC |
| GOV-05 | Retrieval attempts are capped at three | Preventive | Implemented | LangGraph state and conditional route; attempts `1..3`; `MAX_ATTEMPTS_WITHOUT_EVIDENCE` | Does not independently cap input length, token volume, or provider latency |
| GOV-06 | Original objective is not modified by rewrite nodes | Preventive | Implemented | Typed state and rewrite code update only current query/history; tests can compare state transitions | The trace writer repeats its initial objective hash, so trace equality alone does not prove state immutability |
| GOV-07 | Model output crosses a typed and validated adapter boundary | Preventive | Implemented for grader contract | `ModelAdapter`; grader validates boolean, finite coverage range, ID tuple/subset, allowlisted reason, and exceptions | No external JSON parser is implemented; rewrite/generation types rely on their narrower runtime operations |
| GOV-08 | Grader exception or unknown approved ID fails closed | Corrective | Implemented | `grade_documents` records `GRADER_FAILED_CLOSED` and selects the restrictive path | Repeated failures can consume all three attempts |
| GOV-09 | Generation receives only grader-approved evidence | Preventive | Implemented | `generate_output` selects the approved subset; grade trace lists approved IDs | A false-positive grade can still approve weak evidence |
| GOV-10 | Citations are allowlisted | Preventive | Implemented | Inline/returned citations must match and be a subset of approved IDs | Citation presence alone does not prove source truth or authority |
| GOV-11 | Extractive grounding gate rejects unsupported cited output | Preventive / Corrective | Implemented, limited | Each substantive cited claim must be an exact normalized substring of every approved document it cites; failure causes `GENERATION_FAILED_CLOSED` | Paraphrase/entailment is not evaluated, and a source can itself be wrong or malicious |
| GOV-12 | Insufficient evidence produces abstention | Corrective | Implemented | `status=abstained`; `termination_reason=MAX_ATTEMPTS_WITHOUT_EVIDENCE` | Users can ignore or work around abstention outside the application |
| GOV-13 | Every returned result has a separate trace | Detective | Implemented | Exclusive `logs/<run_id>.jsonl`, plus run ID/path/final hash in output | Failed runs may leave incomplete traces; local availability is not centralized availability |
| GOV-14 | Trace records are hash chained | Detective | Implemented | `previous_event_hash`, `event_hash`, and verifier result | An attacker with filesystem control can rebuild or delete a chain |
| GOV-15 | A completed result is traced before release | Preventive / Detective | Implemented | `run_completed` append/fsync precedes `RAGResult` construction | Process/OS compromise can bypass application code |
| GOV-16 | Trace failure prevents normal result delivery | Preventive / Corrective | Implemented | Trace errors propagate; `run_failed` is attempted where possible | Reduces availability; no centralized failed-write alert exists |
| GOV-17 | Trace content is minimized by default | Preventive | Implemented | Objective/query/answer hashes, IDs, scores, reason codes; no raw text | IDs, scores, model ID, and hashes remain sensitive metadata |
| GOV-18 | Model implementation is replaceable through a protocol | Architectural seam | Demonstrated | `ModelAdapter` and recorded `model_id` | Only the deterministic adapter is bundled; provider security and parsing are not implemented |
| GOV-19 | Runtime traces exclude secrets and raw content | Preventive | Implemented for current fields | Serializer has no credential fields; privacy test checks raw question/document absence | No secret manager, automated redaction engine, or comprehensive secret scan is supplied |
| GOV-20 | Trace integrity is locally verifiable | Detective | Implemented, limited | Strict schema/core-type checks, UUID/UTC/mode/iteration validation, sequence/hash/run consistency, terminal rules, CLI, and tampering tests | Verifier omits filename correlation, transition semantics, citations, answer hashes, and event truthfulness |
| GOV-21 | Logged model/reason identifiers are bounded | Preventive | Implemented | Stable model-ID pattern, grader reason-code allowlist, and exception class on `run_failed` | CLI error output includes `str(exc)`; production sanitization remains a roadmap item |
| GOV-22 | Normal and agentic modes share the retrieval policy boundary | Preventive | Implemented | Both runners use the same `InMemoryVectorStore.search()` | Normal RAG has no grading/rewrite correction loop |

## Enforcement sequence

The ordering of controls is material:

1. **Validate implemented CLI constraints.** The CLI validates `top_k`, clearance choices, and a non-empty objective. Tenant and groups remain unauthenticated demonstration inputs.
2. **Start audit evidence.** The trace file is created exclusively and `run_started` is flushed.
3. **Apply data authorization.** The in-memory store evaluates tenant, group, and classification before calculating similarity.
4. **Bound agency.** The retrieval attempt is incremented and may never exceed three.
5. **Validate adapter decisions.** The grader validates decision type, coverage, ID tuple/subset, and reason allowlist; grader/rewrite exceptions take restrictive paths. A future external adapter needs additional strict response parsing.
6. **Constrain generation evidence.** Only authorized, grader-approved chunks enter generation.
7. **Validate extractive output grounding.** Inline and returned citations must match, remain in the approved subset, appear on substantive sentences, and every cited approved source must contain the normalized claim.
8. **Correct safely.** Insufficient evidence or failed validation becomes abstention or a typed system failure.
9. **Complete evidence before release.** The terminal event is flushed and its final hash is associated with the returned output.

Moving authorization after retrieval, moving citation validation after answer delivery, or writing the terminal trace asynchronously would weaken the stated control design.

## Control evidence by trace event

| Trace event | Principal evidence |
|---|---|
| `run_started` | Run identity, mode, schema/application/policy labels, objective/query hashes, model ID, `top_k`, and agentic maximum |
| `node_completed` for `retrieve_context` | Attempt, returned authorized document IDs, score map, decision, and reason code |
| `node_completed` for `grade_documents` | Route decision, reason code, coverage, and approved IDs |
| `node_completed` for `rewrite_query` | Rewritten-query hash, reason code, and query-history length |
| `node_completed` for `generate_output` | Answered/abstained decision, reason code, citation IDs, approved document IDs, and answer hash |
| `run_completed` | Terminal decision/reason, citations, final iteration, and answer hash |
| `run_failed` | Exception class as reason code and `ERROR` node; exact failing attempt is not reliably represented in agentic mode |

Version 1.0 has no `access_policy_applied` or separate `route_selected` event. Pre-scoring access enforcement is evidenced by code and tests, while the grade event's `decision` records routing. Trace evidence shows what the application recorded and should be correlated with protected infrastructure, identity, provider, and data-governance records in production.

## Required fail-closed conditions

The following conditions must never degrade into an unqualified generated answer:

- missing tenant, group, or classification metadata required by policy;
- inability to create or append the trace;
- a request for a fourth retrieval;
- grader exceptions or an approved ID outside the retrieved set;
- a grader referencing an unknown document identifier;
- no grader-approved document;
- generator citations outside the approved set;
- missing, mismatched, or non-allowlisted citations;
- loss of the original objective or an invalid state transition; and
- adapter/store errors that leave the evidence or result uncertain.

Depending on the condition, the safe terminal state is either an evidence-related abstention or a system failure. The application must distinguish the two so that operational failures are not misrepresented as a lack of relevant knowledge.

## Data-minimization policy

The default trace records enough metadata to reconstruct control flow without duplicating source content:

- SHA-256 of the original objective and each retrieval query;
- stable chunk IDs and numeric retrieval scores;
- grader decision and a reason code;
- citation IDs and answer hash;
- application/policy version labels, model identifier, and exception class on failure; and
- no API keys, authorization headers, full prompts, embeddings, or raw document text.

Raw-content tracing, if ever added for a controlled evaluation, should require an explicit non-production setting, a separate protected destination, a retention period, and confirmation that the data is suitable for logging. It should never be the default.

## Verification expectations

Automated tests should establish that:

- unauthorized chunks are filtered before similarity scoring and never reach the LLM;
- the third failed grade terminates without a fourth retrieval;
- invalid model output always chooses the restrictive path;
- generated citation IDs cannot exceed the approved evidence set;
- an audit-write failure prevents final answer delivery;
- each event increments sequence exactly once and chains to the prior hash;
- changed, reordered, missing, or appended-after-terminal records fail verification; and
- metadata-only tracing does not contain fixture secrets or raw fixture text.

The trace verifier is necessary evidence for GOV-14 and GOV-20, but passing verification only means the file is internally consistent under the documented algorithm.

## Assurance boundary

### What the PoC can demonstrate

- The LangGraph loop is bounded and deterministic at the routing boundary.
- Access metadata is considered before the retrieval operation.
- Model responses cannot directly override iteration, policy, citation, or tracing rules.
- Answers can be connected to retrieved chunk IDs and a per-run execution record.
- Failures and insufficient evidence can terminate safely.
- A trace can be checked for accidental modification, reordering, or truncation.

### What requires production controls

- Federated identity, authentication, entitlement lifecycle, and policy administration.
- Trusted ingestion, provenance approval, document deletion propagation, and re-indexing controls.
- Network segmentation, approved egress, private endpoints, and provider contractual controls.
- Encryption key ownership, rotation, secrets management, and hardware-backed signing.
- Central append-only or WORM audit storage with external time anchoring.
- Retention, legal hold, privacy-subject requests, and regional data-residency enforcement.
- Continuous monitoring, alerting, incident response, red-team exercises, and independent audit.
- Model and retrieval quality thresholds approved for a named business use case.
- Human review and accountable decision ownership for consequential outcomes.

## Control review cadence

For a public PoC, review this catalog whenever graph routing, policy metadata, model adapters, trace fields, or output-validation rules change. A production adoption should assign a named owner, evidence source, test frequency, exception process, and residual-risk approver to every control.
