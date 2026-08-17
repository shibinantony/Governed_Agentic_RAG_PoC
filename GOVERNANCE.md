# Governance Model

## Status and scope

This repository is a **governed-by-design educational proof of concept**. It
demonstrates application-level controls for bounded Agentic Retrieval-Augmented
Generation (RAG). It is not production-ready, independently audited, certified,
or evidence of compliance with any law, regulation, framework, or internal
enterprise policy.

The name “Governed Agentic RAG” describes the design intent and the controls
that can be inspected in this repository. It does not mean that the software,
by itself, creates a fully governed enterprise AI service.

This document separates four ideas that are sometimes incorrectly treated as
equivalent:

| Question | Governance component |
|---|---|
| What is the application allowed to do? | Policy |
| Where is that rule technically applied? | Enforcement |
| What demonstrates that the rule was applied? | Evidence |
| Who reviews, approves, and corrects the system? | Accountability |

Traceability primarily supplies **evidence**. A trace without enforced
boundaries, an accountable owner, review procedures, and remediation merely
makes ungoverned behaviour observable.

## Governance objective

The PoC is designed to demonstrate this proposition:

> A RAG workflow becomes more governable when its autonomy is bounded, its
> evidence is explicitly evaluated, its terminal behaviour is predictable,
> and each material runtime decision produces reviewable evidence.

The governance objective is not to guarantee that every answer is true.
Instead, it is to make the permitted workflow explicit and testable:

1. Preserve the user's original objective.
2. retrieve only documents permitted by the supplied access context;
3. evaluate whether retrieved evidence directly addresses the objective;
4. retry with a rewritten query only within a fixed limit;
5. generate only from evidence approved by the grader;
6. cite the evidence used;
7. abstain when the evidence gate is not passed; and
8. produce a separate, correlated trace of the decisions made.

## System boundary

### Included in the PoC

- A LangGraph state machine with explicit nodes and conditional routing.
- A deterministic maximum of three retrieval attempts.
- Tenant, group, and classification filtering on every retrieval.
- A relevance grade before generation.
- Query rewriting after an insufficient grade.
- Generation from the grader-approved document set only.
- Citation IDs tied to retrieved document IDs.
- Controlled abstention after insufficient evidence.
- A unique UUID for every run.
- A separate JSONL trace file for every run.
- Sequence numbers and a SHA-256 event hash chain.
- Hashes of the objective and active query rather than their raw values.
- A deterministic model adapter and in-memory retrieval implementation for
  reproducible education and testing.

### Outside the PoC boundary

- Enterprise identity federation and authoritative group membership.
- A production policy decision point or policy administration service.
- Encryption key management, secrets management, or hardware-backed signing.
- An immutable/WORM audit service or independently timestamped evidence.
- Enterprise DLP, SIEM, SOC, alerting, incident, or legal-hold integrations.
- A production vector database and corpus-ingestion approval workflow.
- Formal model validation, red-team certification, or independent assurance.
- Data residency, privacy-impact, regulatory, or records-management approval.
- High availability, disaster recovery, capacity planning, and service-level
  objectives.
- Human approval for high-impact decisions.
- Verification that a source document is current, complete, or authoritative.

The deployer remains responsible for all controls outside the repository's
application boundary.

## Operating principles

### 1. Purpose preservation

The original objective is retained separately from the current retrieval
query. Rewriting can alter search terminology but must not silently replace
the requested purpose.

### 2. Bounded autonomy

The agent may retrieve, grade, rewrite, retry, generate, or abstain. It may not
continue indefinitely. The attempt counter and graph route enforce a maximum
of three retrieval attempts.

### 3. Evidence before assertion

Topical similarity is not enough. The workflow requires an explicit
sufficiency grade before evidence is admitted to generation.

### 4. Least privilege at retrieval

Tenant, classification, clearance, and allowed-group checks are applied during
every search. Rewriting a query does not broaden the caller's authorization.

### 5. Fail safely

When sufficient evidence is not found, the expected terminal behaviour is an
abstention, not a plausible answer based on general model knowledge.

### 6. Provenance over fluency

Document identifiers accompany factual output. A fluent response without
admissible evidence is not considered a successful outcome.

### 7. Observable decisions

The trace records structured outcomes, reason codes, scores, citations,
versions, and routing information. Hidden chain-of-thought is neither required
nor recorded.

### 8. Data minimisation

The default trace stores SHA-256 hashes for objectives and queries and stores
document IDs rather than raw content. Runtime logs are information assets and
must be governed in their own right.

### 9. Human accountability

The application can produce evidence, but people remain responsible for source
quality, policy definition, model approval, exception handling, and any
business decision made using an answer.

## Control and evidence register

The status column deliberately distinguishes implemented controls from
operator responsibilities and future enterprise controls.

| ID | Objective | Enforcement point | Evidence | Status | Important residual risk |
|---|---|---|---|---|---|
| GAR-01 | Preserve purpose | `original_objective` remains separate from `current_query` | Objective hash and query hashes in the trace | Implemented in PoC | A rewrite can remain semantically weak while retaining related words |
| GAR-02 | Bound autonomy | Conditional graph routing and maximum attempt constant | Iteration number, node events, terminal reason | Implemented in PoC | Three is a demonstration limit, not an empirically proven optimum |
| GAR-03 | Enforce retrieval authorization | Tenant, group, and classification checks on each search | Returned document IDs and retrieval scores | Implemented in PoC | Demo metadata is not authoritative enterprise IAM |
| GAR-04 | Reject weak evidence | `grade_documents` gate | Sufficiency decision, reason code, and coverage | Implemented in PoC | The deterministic grader is illustrative and can misclassify evidence |
| GAR-05 | Constrain evidence used for generation | Only approved IDs are passed to generation | Approved and cited document IDs | Implemented in PoC | A cited document can itself be false, stale, or malicious |
| GAR-06 | Stop safely | Maximum-attempt route produces abstention | `status` and `termination_reason` | Implemented in PoC | False abstentions may reduce usefulness |
| GAR-07 | Provide provenance | Generated statements include document IDs | Citation IDs in output and trace | Implemented in PoC | Citation presence does not prove semantic entailment |
| GAR-08 | Correlate decisions | UUID run ID carried through state and output | One JSONL file per run | Implemented in PoC | Local files can be deleted or withheld |
| GAR-09 | Detect trace alteration | Sequence validation and SHA-256 hash chain | `previous_event_hash`, `event_hash`, final hash | Implemented in PoC | Hash chaining is not external notarisation or immutable storage |
| GAR-10 | Minimise trace content | Hash objectives and queries; omit raw document text | Inspectable trace schema | Implemented in PoC | IDs, scores, timing, and hashes can still be sensitive |
| GAR-11 | Make components replaceable | Model adapter and retrieval boundary | Model ID and version fields | Demonstrated architecture | A replacement can invalidate assumptions and must be re-evaluated |
| GAR-12 | Govern runtime-log access | OS/service permissions, encryption, retention, and monitoring | Access and deletion records | Operator responsibility | Not supplied by this repository |
| GAR-13 | Approve source quality | Corpus ownership, ingestion review, expiry, and provenance | Source register and approval record | Operator responsibility | The PoC cannot establish source truth |
| GAR-14 | Escalate high-impact use | Human review and decision policy | Approval record | Operator responsibility | Not supplied by this repository |
| GAR-15 | Independently assure operation | External evaluator, signed releases, control tests, and audit sink | Assurance reports and signed evidence | Roadmap | Current checks are not independent |

## Traceability model

### What a trace contains

Each run creates `logs/<run-id>.jsonl`. Events contain:

- schema, application, and policy versions;
- UTC timestamp, UUID run ID, and monotonic sequence;
- execution mode, event type, graph node, and iteration;
- SHA-256 hashes of the objective and current query;
- returned document IDs and retrieval scores;
- structured decision and reason code;
- citation IDs and non-sensitive execution details;
- the previous event hash and current event hash.

The first event must be `run_started`. A complete trace must end in
`run_completed` or `run_failed`. No event is permitted after a terminal
event.

### What a trace intentionally excludes

- Raw objectives and rewritten queries.
- Raw document text.
- API credentials, access tokens, and secrets.
- Hidden model reasoning or chain-of-thought.
- Personal data unless an adopter explicitly changes the implementation.

Exclusion lowers exposure; it does not make the log non-sensitive.

### What trace verification proves

The included verifier checks that:

1. the JSONL is readable and contains events;
2. every event is valid JSON with an event hash;
3. sequence numbers are contiguous;
4. every previous-hash pointer is correct;
5. each event's canonical content matches its stored hash;
6. all events use the same run ID;
7. a start event is present;
8. a terminal event is present; and
9. nothing follows the terminal event.

This provides useful evidence of internal consistency and detects ordinary
editing, deletion, insertion, and reordering within the available file.

### What trace verification does not prove

- That the recorded event was truthful.
- That an omitted run never occurred.
- That a complete file was not deleted.
- That the machine clock was trustworthy.
- That the original document was authoritative.
- That SHA-256 hashes provide confidentiality.
- That the file was independently witnessed or immutably retained.
- That a response is legally, ethically, or factually correct.

An enterprise deployment should forward events to a separately administered,
access-controlled, encrypted, retention-managed, and preferably immutable
evidence service.

## Trace logs are an Agentic RAG risk

Trace collection occurs after and during application execution, but it is part
of the Agentic RAG risk surface. Logs can reveal:

- which objectives users pursued;
- which sources were available or denied;
- document sensitivity through IDs and metadata;
- authorization and organizational relationships;
- system weaknesses, routing patterns, and failure modes; and
- information that can be correlated with external datasets.

Required deployment decisions include:

| Topic | Required decision |
|---|---|
| Collection | Which fields are necessary for a declared audit purpose? |
| Confidentiality | Who can read a trace, and how is access authenticated? |
| Integrity | Where is the independent copy or immutable sink? |
| Retention | How long is each event category retained? |
| Deletion | How are privacy deletion and legal-hold conflicts handled? |
| Residency | In which region or jurisdiction may traces be stored? |
| Monitoring | Who is alerted for failed writes, missing terminal events, or unusual access? |
| Review | Which role reviews an abstention, policy denial, or control failure? |

Runtime traces are ignored by Git. Only synthetic, sanitised examples should
ever be committed to the public repository.

## Risk register

| Risk | Agentic cause | Current PoC control | Residual risk and production need |
|---|---|---|---|
| Unsupported answer | A generator may overstate retrieved text | Sufficiency gate, approved-document boundary, citations, abstention | Add an independent entailment evaluator and sampled human review |
| Correlated evaluator failure | One adapter supplies grading, rewriting, and generation | Deterministic, inspectable behaviour for the demo | Separate evaluators, diversify tests, and calibrate against labelled data |
| Recursive error amplification | A poor rewrite can make subsequent retrieval worse | Immutable objective and three-attempt limit | Add semantic drift detection and rewrite evaluation |
| Prompt injection in context | Retrieved text may contain instructions | Deterministic generator treats documents as evidence text | External LLM adapters need explicit data/instruction separation and adversarial tests |
| Excess cost or latency | Every retry adds retrieval and grading work | Hard maximum attempts | Add budgets, timeouts, usage telemetry, and service limits |
| Cross-tenant disclosure | Query rewrites could reach broader sources | Authorization applied during every retrieval | Bind to authoritative identity and test policy configuration continuously |
| Malicious or stale source | A cited source may not be trustworthy | Stable source and document identifiers | Add ingestion approval, ownership, expiry, signing, and revocation |
| False acceptance | Grader approves incomplete evidence | Coverage threshold and structured reason | Validate thresholds on a representative labelled evaluation set |
| False abstention | Strict grading rejects useful evidence | Trace records the decision path | Measure abstention precision and provide controlled human escalation |
| Log leakage | Trace becomes a shadow information store | Data minimisation and Git exclusion | Add encryption, RBAC, DLP, retention, and access monitoring |
| Log tampering or deletion | Local writer and reviewer may share control | Exclusive files, fsync, sequence and hash chain | Send to independently administered immutable storage |
| Trace failure | Disk or permission error prevents evidence creation | Trace writes raise a failure instead of silently disappearing | Define operational fail-closed policy, alerting, and recovery |
| Automation bias | “Verified” can be mistaken for universally true | Documentation limits the meaning of evidence | Design UX for uncertainty and require review for consequential use |
| Model/provider substitution | A different model changes control behaviour | Adapter boundary makes the change explicit | Re-run evaluations and approve each model, prompt, and policy version |

## Control testing

The PoC should not call a control implemented merely because a code path
exists. Tests should demonstrate at least:

- a relevant first retrieval produces a cited answer;
- an insufficient first retrieval routes to rewriting;
- rewriting routes back to retrieval;
- the fourth retrieval is impossible;
- three insufficient attempts terminate in abstention;
- the original objective is unchanged across all attempts;
- a cross-tenant or above-clearance document never reaches generation;
- an unknown citation is not accepted;
- a trace has exactly one start and one terminal event;
- an edited, deleted, inserted, or reordered event fails verification;
- no raw objective, raw query, raw document text, or secret appears in a
  default trace; and
- a trace-write failure cannot silently produce an apparently governed answer.

Recommended operational measures include:

| Measure | Why it matters |
|---|---|
| Grounded-answer rate | Estimates how often answers are supported by approved evidence |
| Abstention precision and recall | Distinguishes useful caution from excessive rejection |
| Retry rescue rate | Shows whether rewriting actually recovers useful evidence |
| Unauthorized-document exposure | Must remain zero |
| Trace completeness | Every run must have one start and one terminal event |
| Trace-verification failure rate | Identifies corruption or evidence-pipeline problems |
| Retrieval and model latency | Quantifies the cost of agentic correction |
| Calls or compute per answered query | Makes the economics of retries visible |

## Responsibility model

| Role | Minimum responsibility |
|---|---|
| Repository owner | Maintain transparent control claims, tests, dependencies, and documentation |
| Corpus owner | Approve source authority, classification, retention, and revocation |
| Model owner | Evaluate model behaviour and approve model/prompt changes |
| Platform operator | Secure identity, runtime, logs, keys, network, and availability |
| Risk or compliance owner | Map organizational obligations and approve residual risk |
| Human decision owner | Validate consequential decisions and handle exceptions |

No technical trace transfers accountability from these roles to the model.

## Governance maturity roadmap

| Level | Description | Typical capabilities |
|---|---|---|
| 0 — Linear | Conventional RAG | One retrieval, one generation, little decision evidence |
| 1 — Bounded | Controlled Agentic RAG | Stateful loop, deterministic limit, evidence grade, abstention |
| 2 — Observable | Governed-by-design PoC | Per-run trace, provenance, policy filters, integrity checks |
| 3 — Operational | Managed internal service | IAM, encrypted central logs, DLP, monitoring, retention, incident runbooks |
| 4 — Assured | Independently evaluated service | Separate evaluator, signed releases, red-team tests, immutable evidence, control testing |
| 5 — Institutional | Organization-wide governance | Accountable owners, portfolio oversight, regulatory mapping, periodic review and continuous assurance |

This repository targets Levels 1 and 2. Reaching later levels requires
organizational systems and evidence that cannot be supplied by application code
alone.

## Change governance

Treat these as control-affecting changes:

- graph topology or iteration limit;
- grading threshold, reason logic, or prompt;
- access-filter logic or classification hierarchy;
- model or embedding provider;
- document schema or ingestion process;
- trace schema, fields, hashing, or terminal-event rules; and
- citation or abstention behaviour.

For each such change:

1. record the rationale and accountable owner;
2. update application or policy version;
3. run positive, negative, authorization, and trace-integrity tests;
4. compare quality, abstention, latency, and cost to the accepted baseline;
5. review new privacy and security exposure;
6. approve residual risk before release; and
7. retain the evaluation result with the release evidence.

## Related repository material

- [Project overview and runnable demonstration](README.md)
- [Personal learning record](LEARNING_LOG.md)
- [Source and provenance register](docs/source-register.md)
- [Trace implementation](governed_agentic_rag/tracing.py)
- [Retrieval and authorization implementation](governed_agentic_rag/retrieval.py)
- [State and result schemas](governed_agentic_rag/schemas.py)
- [Synthetic sample corpus](data/sample_documents.jsonl)
- [Public-use terms](LICENSE)
