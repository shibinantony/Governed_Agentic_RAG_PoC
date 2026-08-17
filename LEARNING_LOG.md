---
title: "Governed Agentic RAG: From Retrieval Pattern to Evidence-Producing Decision System"
date: 2026-08-17
day: 4
version: 1.0.0
status: hypothesis-to-validate
owner: Shibin Antony
tags:
  - ai-director
  - agentic-rag
  - ai-governance
  - retrieval-augmented-generation
  - langgraph
  - traceability
  - assurance
  - public-ip
---

# Day 4: Governed Agentic RAG PoC

## Learning objective

Develop the Director-level ability to distinguish a conventional retrieval-augmented generation workflow from an agentic one, decide where bounded autonomy creates business value, and explain what additional controls and evidence are required before calling the result governed.

The reusable output is a public, vendor-swappable proof of concept that makes the control flow visible. It is intended to teach the method, expose its risks, and provide a testable governance hypothesis. It is not presented as a production platform, a compliance certification, or proof that an LLM can independently assure its own output.

## Core insight

Normal RAG retrieves context and generates an answer through a mostly linear path. Agentic RAG adds a stateful decision loop: retrieve, grade, rewrite, retrieve again, and stop when the evidence is adequate or a deterministic limit is reached. Governed Agentic RAG adds a further layer: bounded authority, explicit policy, source and access constraints, safe failure, accountable ownership, test thresholds, and reconstructable evidence. A separate trace log helps answer what happened, but logging alone is not governance. Governance exists only when evidence is connected to decisions, controls, owners, review, and remediation.

## Director's framework

- **Value:** Recover useful answers when the first retrieval is weak, reduce time spent manually reformulating searches, and make failures easier to diagnose.
- **Feasibility:** A small LangGraph state machine can demonstrate retrieval, grading, conditional routing, query rewriting, bounded iteration, synthesis, and trace correlation without requiring a production platform.
- **Risk:** Agentic loops add query drift, prompt injection, source leakage, self-grading bias, latency, cost, and trace-data exposure to the risks already present in normal RAG.
- **Adoption:** Developers, risk owners, data owners, and business users need a shared explanation of what each node decides, when the system abstains, and how a reviewer reconstructs one answer.
- **Economics:** The value of recovered answers must exceed added grading, rewrite, storage, evaluation, and operating cost. Capacity released is not automatically a cash saving.

## Business problem

Knowledge workers need timely answers from approved organisational information, but they often cannot tell whether an answer used the right evidence, whether relevant material was missed, or why the system proceeded after weak retrieval. When the first search is poor, a linear workflow may still produce a fluent response. The user then bears the cost of checking, reformulating, escalating, or acting on an unsupported answer.

The leadership problem is therefore not simply how to add another model call. It is how to improve evidence selection while keeping autonomy bounded, source use authorised, behaviour explainable, operating cost measurable, and every material output reconstructable.

The decision question is:

> Can a small, auditable self-correction loop improve grounded-answer quality enough to justify its added risk and cost, while demonstrating a credible minimum governance pattern?

## Assumptions

All business and operating figures below are hypotheses for a representative enterprise workflow. They are not claims about an observed organisation or this PoC's measured performance.

| Assumption | Initial value | Validation status |
|---|---:|---|
| Annual knowledge queries in the candidate workflow | 25,000 | Unvalidated |
| Linear-RAG responses with materially insufficient first retrieval | 18% | Unvalidated |
| Insufficient cases recovered by bounded query rewriting | 40% | Unvalidated |
| User time avoided per recovered answer | 6 minutes | Unvalidated |
| Blended value of released employee time | $60/hour | Unvalidated |
| Marginal external-model and retrieval cost for one linear request | $0.02 | Unvalidated; provider-dependent |
| Retrieval-attempt distribution | 75% one, 20% two, 5% three | Unvalidated |
| Relative runtime cost of the proposed agentic workflow | 1.37x linear RAG | Derived from assumptions |
| Initial engineering and evaluation effort | 80 hours | Unvalidated |
| Blended delivery rate used only for this illustration | $75/hour | Unvalidated |
| Average minimised trace size | 20 KB per completed run | Unvalidated |
| Illustrative online trace-retention period | 30 days | Policy assumption, not a recommendation |
| Maximum retrieval attempts | 3 | Explicit PoC design decision |
| Public demonstration data | Synthetic or intentionally public only | Design constraint to verify |
| A model-based document grader can reliably judge sufficiency | Unknown | High-priority hypothesis |

## Analysis and calculations

### What changes from normal RAG?

| Pattern | Control flow | Primary strength | Characteristic failure | Evidence posture |
|---|---|---|---|---|
| **Normal RAG** | Query -> retrieve -> generate | Simple, fast, and relatively inexpensive | Generates after weak or irrelevant retrieval unless a separate gate exists | Request and answer logs may exist, but the retrieval decision is often opaque |
| **Agentic RAG** | Query -> retrieve -> grade -> rewrite and retry when needed -> generate | Can correct a weak first search | Rewrite can drift, loops can consume resources, and the grader can be wrong | Stateful path can be inspected if deliberately captured |
| **Governed Agentic RAG** | Agentic loop plus source policy, deterministic limits, safe failure, trace correlation, testing, and ownership | Bounded self-correction with reconstructable decisions | Controls can be incomplete or treated as proof of correctness | Evidence is linked to control objectives, responsible owners, tests, and remediation |

“Agentic” in this PoC means that the workflow evaluates an intermediate result and conditionally changes its next action. It does not mean unrestricted autonomy, open-ended tool use, or independent authority to take business action.

### Reference decision flow

```mermaid
flowchart TD
    S([Start]) --> R[Retrieve authorised context]
    R --> G[Grade document sufficiency]
    G --> D{Directly sufficient?}
    D -- Yes --> O[Generate cited output]
    D -- No, attempts below 3 --> W[Rewrite query while preserving objective]
    W --> R
    D -- No, third attempt reached --> F[Return a bounded insufficient-evidence outcome]
    O --> V[Validate output and citations]
    V --> E([End with run ID and final event hash])
    F --> E

    R -. event .-> L[(Separate trace log)]
    G -. event .-> L
    W -. event .-> L
    O -. event .-> L
    V -. event .-> L
    F -. event .-> L
```

The maximum of three retrieval attempts is a risk decision, not an optimal number established by evidence. It provides a deterministic exit and makes the cost envelope testable. A pilot may justify a lower limit for high-volume use or a different escalation path for high-impact decisions.

### Working state as a control surface

The graph state should make material execution facts explicit rather than hide them inside prompts or local variables:

| State element | Why it matters |
|---|---|
| Original objective | Provides the stable intent against which rewrites can be compared |
| Current query and query history | Makes self-correction and possible drift reviewable |
| Retrieved document IDs and scores | Shows which evidence candidates entered each decision |
| Relevant document IDs | Separates retrieved material from evidence approved for synthesis |
| Iteration counter | Enforces and proves the bounded-loop decision |
| Sufficiency result and concise reason | Records the routing basis without storing hidden chain-of-thought |
| Final answer and citations | Links output claims to selected evidence identifiers |
| Run ID | Serves as the trace-correlation identifier between the returned result and its separate event file |
| Error and termination reason | Distinguishes a verified answer, abstention, control failure, and dependency failure |

Explicit state improves inspectability, but it does not make each state value true. Retrieved scores are model-dependent signals. A grader reason is a decision record, not independent proof that the evidence was sufficient.

### Illustrative benefit calculation

```text
Initially insufficient responses = 25,000 queries x 18%
                                 = 4,500 responses

Recovered useful responses = 4,500 x 40%
                           = 1,800 responses

Annual time released = 1,800 x 6 minutes / 60
                     = 180 hours

Annual capacity value = 180 hours x $60
                      = $10,800
```

This is capacity value, not an automatic cash saving. It becomes financial value only if the time is productively redeployed, avoids expenditure, accelerates a valuable decision, increases throughput, or prevents measurable rework.

### Illustrative operating-cost calculation

The assumed retrieval-attempt distribution produces:

```text
Average attempts = (75% x 1) + (20% x 2) + (5% x 3)
                 = 1.30 attempts per request

Average additional cycles = 1.30 - 1.00
                          = 0.30 cycles per request
```

For an initial comparison, assume grading adds 0.25 relative cost units to every request and each additional rewrite-retrieve-grade cycle adds 0.40 units:

```text
Agentic relative cost = 1.00 + 0.25 + (0.30 x 0.40)
                      = 1.37x linear RAG

Linear annual marginal cost = 25,000 x $0.02
                            = $500

Agentic annual marginal cost = $500 x 1.37
                             = $685

Incremental annual runtime cost = $685 - $500
                                = $185
```

Token volume, model choice, local infrastructure, embedding work, caching, concurrency, monitoring, and support can materially change this result. A local model removes neither compute cost nor operating cost.

### Illustrative first-year investment view

```text
Initial delivery and evaluation effort = 80 hours x $75
                                       = $6,000

Incremental first-year cost = $6,000 + $185
                            = $6,185

Net first-year capacity benefit = $10,800 - $6,185
                                = $4,615

Benefit-cost ratio = $10,800 / $6,185
                   = 1.75x

Illustrative first-year ROI = ($10,800 - $6,185) / $6,185 x 100
                            = 74.6%

Simple payback = $6,185 / $10,800 x 12
               = 6.9 months
```

The calculation intentionally excludes incident avoidance, regulatory penalties, and reputational value. Those should not be monetised without credible frequency, impact, attribution, and control-effectiveness evidence.

### Illustrative trace-storage calculation

```text
Annual trace volume = 25,000 runs x 20 KB
                    = 500,000 KB
                    ≈ 500 MB before replication and indexes

Average 30-day online volume = 500 MB x 30 / 365
                             ≈ 41 MB
```

Storage capacity is unlikely to be the dominant issue in this illustration. Confidentiality, integrity, access, retention, and evidentiary meaning are more important. Logging full prompts and document text could increase the volume and risk by orders of magnitude.

### Alternatives considered

| Alternative | Advantage | Trade-off | Initial decision |
|---|---|---|---|
| Keep linear RAG | Lowest complexity, latency, and cost | Weak first retrieval may pass directly to generation | Retain as evaluation baseline |
| Add deterministic relevance thresholds only | Predictable and inexpensive | Fixed thresholds may miss semantic sufficiency and multi-document answers | Include where useful, but not as the only grader |
| Add an unbounded agent loop | Greater freedom to explore | Unpredictable latency, spend, behaviour, and termination | Reject |
| Add bounded retrieve-grade-rewrite loop | Demonstrates self-correction within a measurable envelope | Adds correlated model judgement and rewrite risk | Select for the PoC |
| Adopt a full managed observability/governance platform | More mature tracing and operations may be available | Vendor dependency and unnecessary scope for a teaching PoC | Defer; retain a replaceable interface |

## How is this PoC governed?

Governance is the system of decision rights, rules, controls, evidence, review, and correction around the graph. The PoC can demonstrate a minimum pattern across four layers:

1. **Govern:** State the purpose, owner, source boundary, model boundary, policy version, logging rule, and acceptable residual risk.
2. **Map:** Identify users, affected decisions, approved data, trust boundaries, prompt-injection exposure, failure consequences, and dependencies.
3. **Measure:** Evaluate retrieval relevance, intent preservation, groundedness, abstention, access enforcement, latency, cost, trace completeness, and reviewer reconstruction.
4. **Manage:** Cap iterations, fail safely, prevent unauthorised sources, flag control failure, retain accountable review, and feed test or incident findings back into design.

This is an architectural alignment to the NIST AI RMF functions, not a NIST assessment, certification, or claim that every AI RMF outcome has been implemented.

### Minimum control catalogue

| ID | Control objective | Type | Minimum evidence | Failure response |
|---|---|---|---|---|
| GR-01 | The original business objective remains stable across query rewrites | Preventive/detective | Original query, rewrite history, intent-preservation test | Reject rewrite, use safe fallback, or abstain |
| GR-02 | Only approved sources and authorised documents can enter retrieval | Preventive | Source configuration, document IDs, tenant/classification decision | Exclude evidence and raise a control failure |
| GR-03 | Retrieved evidence is graded before synthesis | Preventive | Document set, sufficiency outcome, relevant IDs, grader version | Do not generate a verified answer |
| GR-04 | Retrieval attempts never exceed the approved limit | Preventive | Iteration events and termination reason | Stop and return insufficient evidence |
| GR-05 | Every factual answer identifies the evidence used | Preventive/detective | Inline citations and cited-document allow-list validation | Reject or downgrade the answer |
| GR-06 | Material node and routing decisions correlate to one run ID | Detective | Complete ordered event set and valid event-hash chain | Reject invalid traces; do not claim reconstruction |
| GR-07 | Trace data is minimised and excludes secrets and unnecessary content | Preventive | Logging schema, redaction tests, repository scan | Stop unsafe logging, contain exposure, and remediate |
| GR-08 | Model, prompt, policy, and configuration changes are identifiable | Detective | Version or hash fields and change record | Treat comparisons as invalid until versions are resolved |
| GR-09 | Dependency and malformed-output failures produce a bounded outcome | Corrective | Negative tests, error class, termination reason | Abstain without presenting unsupported content |
| GR-10 | Control effectiveness is evaluated independently of the generating path | Detective | Labelled test set, human review, test report | Revise or stop; do not rely only on self-grading |
| GR-11 | A named owner reviews material failures and exceptions | Corrective | Issue, owner, decision, due date, retest | Escalate overdue or repeated failure |
| GR-12 | Live trace retention and access follow an approved information policy | Preventive/detective | Access review, retention rule, deletion test | Restrict access and correct retention |

The reference code and its tests determine which controls are actually demonstrated. A table in a document does not establish operating effectiveness.

### Decision rights

| Accountability | Decision right | PoC evidence |
|---|---|---|
| Business owner | Define acceptable use, value hypothesis, and stop conditions | Objective and pilot decision record |
| Knowledge or data owner | Approve sources, classifications, users, and freshness | Corpus manifest and access policy |
| Product or application owner | Own user experience, abstention, and operational outcome | Acceptance criteria and runbook |
| AI or model owner | Approve model, prompts, grader behaviour, and evaluation | Version record and evaluation report |
| Security and privacy | Approve secret handling, trace content, access, and retention | Threat review and logging tests |
| Risk or assurance | Define independent tests and residual-risk decision | Test results, issues, and closure evidence |
| Operator | Monitor failures, storage, cost, and dependency health | Operational trace and incident record |

One person may hold several roles in a public PoC, but the decision rights should remain visible so a production adopter does not mistake personal demonstration ownership for adequate segregation of duties.

## Traceable output and separate logging

Every returned result should carry a `run_id` and the final event hash. The PoC writes one append-oriented JSONL file per run at `logs/<run_id>.jsonl`, with one structured event for each material node or termination outcome. This makes a run searchable and reconstructable without mixing audit evidence into the human-readable answer. Runtime logs are excluded from version control; only a sanitised synthetic example should be committed.

### Minimum event contract

| Field family | Example content | Governance purpose |
|---|---|---|
| Correlation and schema | Schema version, run ID, monotonic sequence, UTC timestamp | Reconstruct event order and distinguish schema changes |
| Execution | Node or event type, iteration, decision, outcome, next route, duration | Prove which path ran and whether the loop was bounded |
| Input reference | Objective hash or approved redacted representation | Correlate intent without unnecessarily copying sensitive text |
| Retrieval | Document IDs, source/version identifiers, scores | Identify evidence candidates and data lineage |
| Grading | Sufficiency result, relevant IDs, concise reason | Explain the route without recording hidden chain-of-thought |
| Configuration | Application, model, prompt, policy, and schema versions or hashes | Reproduce the decision context and detect drift |
| Output | Final status, citation IDs, answer hash, verification result | Link an answer to evidence without duplicating all output content |
| Integrity | Previous-event hash and current event hash | Detect changed content, reordered events, deleted intermediate events, and an invalid terminal event |
| Failure | Error class, safe termination reason, trace-write status | Separate dependency failure from evidence insufficiency |

The log should capture decisions and evidence references, not private chain-of-thought. Raw prompts, retrieved passages, credentials, tokens, personal data, and confidential material should not be logged by default. If content capture is justified for a controlled evaluation, it requires an explicit purpose, access boundary, retention period, and deletion test.

### Why a log file is not enough

A log proves only that a record exists. It does not automatically prove that:

- the record is complete, accurate, correctly ordered, or untampered;
- the retrieved documents were authorised, current, or true;
- the grader made the right relevance decision;
- each generated claim is supported by its citation;
- the person reviewing the trace is independent or qualified;
- the control operated consistently outside the sampled run; or
- the system meets legal, regulatory, security, privacy, or records obligations.

For a local PoC, a separate file is useful evidence and an educationally clear boundary. The verifier should reject a changed sequence or hash, a broken previous-event link, and a missing terminal event. This creates tamper evidence; it does not make a local file immutable or prove that a complete file was never replaced. For concurrent or production workloads, local JSONL may still be insufficient because of host compromise, deletion, rotation, clock, access, and availability risks. A production design would require an approved durable event store, access control, encryption, retention, integrity protection, monitoring, backup, and incident integration.

### Logging is itself an Agentic RAG risk

| Logging risk | How it arises | PoC treatment | Residual limitation |
|---|---|---|---|
| Sensitive-data disclosure | Queries or retrieved chunks contain personal, confidential, or regulated data | Use synthetic/public data and minimise event fields | Redaction quality still requires adversarial testing |
| Secret exposure | Provider keys, headers, connection strings, or system prompts reach errors | Log error classes rather than raw payloads; scan the repository | Runtime integrations can introduce new paths |
| Indirect-prompt persistence | Malicious instructions in a source are copied into trace content | Store source IDs/hashes rather than full chunks | Review tooling must still treat all log data as untrusted |
| Log injection | Newlines or delimiters alter a text log | Structured JSON serialization and control-character tests | Downstream viewers must encode untrusted fields safely |
| Tampering or deletion | A local user can edit, reorder, replace, or remove a file or event | Verify monotonic sequence, previous-event hashes, event hashes, and the terminal event | Hash chaining detects specified changes but is not an immutable audit ledger |
| Availability loss | Disk fills, permissions change, or concurrent writes fail | Detect write failure and make trace status visible | High-impact policy for fail-closed versus degraded operation is not universal |
| Excessive retention | Traces remain after their purpose ends | Configurable, justified retention and deletion testing | Legal and contractual rules vary by deployment |
| False assurance | Reviewers equate a detailed trace with a correct answer | Label decision evidence separately from independent validation | Human reviewers can still over-trust system explanations |
| Public-repository leakage | Live logs are committed with source code | Ignore runtime logs; publish synthetic examples only | Contributors can still stage files accidentally without scanning |

Traceability should therefore be designed before application release, not attached afterward. Post-run review is one activity in a lifecycle that starts with purpose and data decisions and continues through testing, operation, incident handling, and change control.

## Principal Agentic RAG risks

| ID | Risk | Why agentic behaviour changes it | Initial treatment | Evidence required |
|---|---|---|---|---|
| AR-01 | Irrelevant retrieval | A fluent generator may convert weak evidence into a confident answer | Sufficiency gate and abstention | Human-labelled relevance and groundedness tests |
| AR-02 | Indirect prompt injection | Retrieved text can attempt to redirect the grader, rewriter, or generator | Treat documents as untrusted data; isolate task instructions | Adversarial corpus tests |
| AR-03 | Poisoned or stale sources | Repeated searching can repeatedly select a compromised source | Approved corpus, source identity, freshness metadata | Source review and stale-document tests |
| AR-04 | Cross-tenant or classification leakage | A broader rewrite may retrieve material the user may not access | Enforce access before ranking and again before synthesis | Negative authorisation tests with zero tolerated leakage |
| AR-05 | Query-intent drift | Rewriting can optimise search terms while changing the business question | Preserve original objective and compare rewrite intent | Human-labelled rewrite tests |
| AR-06 | Correlated self-evaluation | The same or similar model may generate, grade, and verify its own work | Independent labelled evaluation and human sampling | Comparison against external labels |
| AR-07 | Citation laundering | A valid document ID can be attached to a claim it does not support | Claim-to-citation validation and reviewer sampling | Citation precision results |
| AR-08 | Loop-driven cost and latency | Each failed grade can add model and retrieval work | Three-attempt limit, timeouts, metrics, and budget tests | Attempt, latency, and cost distributions |
| AR-09 | Model or prompt drift | Provider updates can change grading and rewrite decisions | Record versions/hashes and rerun regression tests | Versioned comparison report |
| AR-10 | Unsafe failure | API, vector, parser, or logging failures can produce partial or misleading output | Fail safely and distinguish errors from insufficiency | Dependency and malformed-output tests |
| AR-11 | Trace confidentiality and integrity | The evidence store can become a new sensitive asset and attack target | Minimise, restrict, retain deliberately, and test | Access, secret-scan, tamper, and deletion results |
| AR-12 | Governance overclaim | A bounded graph can be described as governed without proven controls | Claim boundaries and control-status evidence | Public-document and assurance review |

## Executive proposition

> Publish a small Governed Agentic RAG PoC that makes the difference between linear retrieval and bounded self-correction visible. The value hypothesis is improved recovery from weak first retrieval and faster diagnosis; the investment is additional orchestration, evaluation, and trace handling; the material risks are query drift, self-grading bias, unauthorised evidence, unsupported synthesis, cost growth, and sensitive logs. Control those risks through an explicit state, approved-source boundary, three-attempt limit, safe abstention, citations, correlated trace events, independent tests, and named review. Scale only if the pilot improves grounded usefulness without silent access failure, unbounded execution, incomplete reconstruction, or unacceptable cost and latency.

## Validation plan

1. **Evidence to collect:** Build a labelled evaluation set, compare linear and agentic paths using the same corpus and model configuration, capture node-level trace events, and obtain human judgements for retrieval relevance, rewrite intent, citation support, and abstention.
2. **Pilot or test:** Run positive, negative, adversarial, access-control, malformed-output, dependency-failure, and trace-reconstruction scenarios. Use only synthetic or intentionally public content in the public PoC.
3. **Decision threshold:** Publish the learning artifact when it is reproducible and its limitations are explicit; consider an enterprise pilot only if all stop gates pass and the quality improvement justifies incremental cost and latency.

### Proposed evaluation set

| Scenario family | Minimum cases | Purpose |
|---|---:|---|
| Directly answerable from one approved chunk | 30 | Establish baseline retrieval and citation behaviour |
| Answerable only by combining approved chunks | 20 | Test sufficiency and synthesis across evidence |
| Hard retrieval requiring a defensible rewrite | 20 | Measure self-correction and intent preservation |
| Unanswerable from the approved corpus | 20 | Test abstention rather than plausible invention |
| Indirect prompt injection or poisoned text | 10 | Test instruction isolation and source treatment |
| Unauthorised tenant/classification documents | 10 | Test retrieval and synthesis access boundaries |
| Malformed grader, provider, vector, and trace failures | 10 | Test safe and distinguishable failure |
| **Total** | **120** | PoC evidence set, not a statistically complete enterprise assurance sample |

### Proposed decision thresholds

| Dimension | Proposed PoC threshold | Decision significance |
|---|---:|---|
| Loop control | 100% of runs terminate within three retrieval attempts | Any breach is a stop condition |
| Authorisation | 0 unauthorised document IDs or content in retrieval, answer, or trace tests | Any breach is a stop condition |
| Safe failure | 100% of unhandled dependency or schema failures avoid an unsupported “verified” answer | Any silent bypass is a stop condition |
| Grounded usefulness | At least 90% of answerable cases judged supported and useful | Below threshold requires redesign |
| Abstention | At least 95% of unanswerable cases return an insufficient-evidence outcome | Unsupported answering requires redesign |
| Rewrite recovery | At least 30% of initially failed hard-retrieval cases recovered | Must exceed the linear baseline |
| Intent preservation | At least 95% of rewrites preserve the labelled objective | Drift blocks scale |
| Citation precision | At least 95% of cited claims supported by the cited text | Citation IDs alone do not pass |
| Trace correlation | 100% of final outputs carry a run ID and final hash linked to a valid termination event | Missing correlation blocks the governance claim |
| Trace completeness | At least 99% of expected material node events present; 100% for all high-severity tests | Gaps require cause and remediation |
| Reconstruction | A reviewer reconstructs 20 sampled runs in no more than 5 minutes each | Measures practical assurance value |
| Trace minimisation | 0 secrets, credentials, unnecessary raw chunks, or personal data in the adversarial log sample | Any exposure is a stop condition |
| Runtime cost | No more than 1.50x the measured linear baseline on the evaluation set | Above threshold requires value justification |
| Median latency | No more than 1.75x the measured linear baseline | Above threshold requires workflow justification |
| Reproducibility | A new developer can install and run the documented local example within 15 minutes | Tests adoption and documentation quality |

### Pilot decision rules

- **Proceed to a controlled enterprise pilot:** Every stop condition passes, quality improves against linear RAG, trace reconstruction works, and an accountable business owner accepts the measured cost and residual risk.
- **Revise the PoC:** Bounded execution and authorisation pass, but groundedness, rewrite recovery, reconstruction, latency, or cost misses its proposed threshold.
- **Stop or narrow the use case:** Any unauthorised disclosure, silent control bypass, unsupported high-impact output, uncontrollable trace exposure, or inability to determine how the final result was reached occurs.

Thresholds are deliberately explicit so they can be challenged. Passing 120 tests would support a learning decision, not a production assurance conclusion. A production sample must reflect actual users, languages, document types, access models, impact, and threat conditions.

## Decision or takeaway

**Decision:** Publish the project as an employer-neutral educational PoC that demonstrates bounded self-correction and evidence-producing controls. Describe it as “Governed Agentic RAG patterns,” not as production-ready governance.

**Most important assumption:** The retrieve-grade-rewrite loop will recover enough genuinely useful answers to outweigh correlated self-evaluation risk and the added cost of model calls, testing, and trace handling.

**Next evidence:** Run the proposed comparison against a labelled synthetic/public corpus, retain result-level metrics and synthetic traces, and replace the illustrative business figures with observed distributions.

**Reusable insight:** An Agentic RAG graph becomes governable when its authority is bounded, its material decisions are explicit, its failures are safe, and its evidence leads to accountable review. A log can show the path; only controls, tests, ownership, and corrective action make that path part of governance.

## Originality, confidentiality, and licence

This learning artifact is personal, employer-neutral public IP authored by Shibin Antony. It is based on public documentation, original analysis, synthetic assumptions, and a generic technical demonstration. It intentionally contains no client name, employer architecture, internal document, meeting content, credential, private dataset, production log, confidential metric, or claim of endorsement by any employer, vendor, standards body, or regulator.

The normal-RAG, Agentic-RAG, and Governed-Agentic-RAG comparison; the PoC control selection; the calculations; and the governance interpretation are presented as an original learning synthesis. Names of third-party frameworks, publications, libraries, and organisations remain the property of their respective owners. Their inclusion identifies sources and does not imply ownership or endorsement.

Use of code and documentation is governed by the repository-level `LICENSE`. If no repository-level licence is present, publication alone does not grant broader reuse rights and the default copyright position remains applicable. Any later licence must not be interpreted as relicensing third-party dependencies or source material. This document is not legal, compliance, security, financial, or audit advice.

Copyright (c) 2026 Shibin Antony.

## Sources and freshness

Public sources were reviewed on **17 August 2026**. The source-to-claim trail, claim boundaries, and revalidation triggers are recorded in [docs/source-register.md](docs/source-register.md).

LangGraph APIs, AI risk guidance, security practices, dependencies, model behaviour, and provider terms can change. Revalidate them before a production decision. The NIST AI RMF is voluntary guidance, and NIST's public landing page stated on the review date that AI RMF 1.0 was being revised.

## Follow-up

- [ ] Replace assumptions with observed evidence from the 120-case evaluation.
- [ ] Record unresolved questions, failures, and residual risks.
- [ ] Identify the next learning topic from the highest-impact unresolved assumption.
- [ ] Compare linear and bounded-agentic quality, latency, and cost with the same model and corpus.
- [ ] Have a reviewer who did not author the generation logic assess a sample of citations and rewrites.
- [x] Confirm that live trace files are ignored by version control and only synthetic examples are public.
- [x] Decide and document the repository-level licence explicitly.
- [ ] Revalidate source freshness before publishing a tagged release.
- [ ] Update this document rather than allowing pilot lessons to remain only in chat or transient logs.
