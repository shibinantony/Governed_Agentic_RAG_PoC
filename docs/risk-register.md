# Risk Register

## Purpose and rating method

This register makes the risks introduced or amplified by Agentic RAG explicit. It covers the public proof of concept, not a particular production deployment.

Likelihood and impact are scored from 1 to 5. Inherent exposure is `likelihood × impact` before the listed controls:

| Score | Rating |
|---:|---|
| 1–4 | Low |
| 5–9 | Moderate |
| 10–16 | High |
| 17–25 | Critical |

Residual descriptions are qualitative because this PoC has not undergone a statistically meaningful quality evaluation, penetration test, privacy assessment, or business-impact assessment. Numerical scores should not be interpreted as certification.

## Risks

| ID | Risk scenario | L | I | Exposure | PoC controls | Residual risk and production action |
|---|---|---:|---:|---:|---|---|
| R-01 | Retrieved text contains prompt injection that attempts to change routing, reveal secrets, or instruct the generator | 4 | 4 | 16 High | Deterministic demo treats text as evidence; application—not text—controls routing and the attempt bound; citation allowlist | **High for a real LLM.** No external prompt-isolation implementation is bundled. Add adversarial testing, strict provider-response parsing, least-privilege tools, and monitoring; never treat prompt wording as a security boundary |
| R-02 | The grader falsely marks weak or irrelevant evidence as sufficient | 4 | 4 | 16 High | Explicit sufficiency criteria; schema validation; approved-document subset; citations; abstention path | **High.** Evaluate on representative labelled queries, set acceptance thresholds, use independent verification or human review for material decisions |
| R-03 | The grader rejects useful evidence or the rewrite drifts from the original objective | 3 | 3 | 9 Moderate | Immutable original objective; bounded rewrite length; query history; maximum two rewrites | **Moderate.** Measure false-negative and semantic-drift rates and provide user-visible recovery paths |
| R-04 | A future external LLM adapter sends confidential objectives or retrieved text to a provider | 3 | 5 | 15 High | Only a deterministic local adapter is bundled; raw content is omitted from traces | **High if such an adapter is added.** Implement endpoint allowlisting/TLS and perform data classification, DPIA where applicable, egress enforcement, private networking, contractual review, and provider retention/training controls |
| R-05 | Cross-tenant or unauthorized documents are retrieved | 3 | 5 | 15 High | Tenant/group/classification authorization before in-memory similarity scoring; missing required corpus keys fail loading; unknown classifications are denied | **High.** CLI access values are self-asserted, there is no post-result recheck or policy trace event, and remote store semantics are untested; integrate enterprise identity/policy and isolation |
| R-06 | Incorrect or malicious ingestion metadata causes authorization policy to approve a document | 3 | 5 | 15 High | Required non-empty core strings, ACL/keyword list shapes, known-classification validation, and search-time metadata recheck | **High.** Structural validation does not establish that a classification or ACL is correct. Add source ownership, approval, lineage, recertification, and deletion propagation |
| R-07 | Trace logs leak questions, document identifiers, model reasons, or answers | 3 | 4 | 12 High | Metadata-only default; hashes instead of raw content; bounded reasons; live logs gitignored | **Moderate to high.** Encrypt logs, restrict access, minimize identifiers, define retention/deletion policy, detect secrets, and conduct a privacy review |
| R-08 | A trace is edited, replaced, truncated, or deleted, undermining audit evidence | 3 | 4 | 12 High | Exclusive per-run file; monotonic sequence; SHA-256 chain; required terminal event; verifier | **High against privileged attackers.** Use signed events or HMAC, protected centralized ingestion, WORM storage, external timestamps, backups, and access monitoring |
| R-09 | A crash or full disk leaves an incomplete trace while an answer is delivered | 3 | 4 | 12 High | Synchronous append and flush; terminal event required before release; trace failure fails closed | **Moderate.** Add transactional outbox/central acknowledgement, capacity monitoring, recovery procedures, and integration fault tests |
| R-10 | Citations create an appearance of reliability although cited content is wrong, stale, or only superficially supportive | 4 | 4 | 16 High | Deterministic extraction; citation correspondence/allowlist; each normalized claim must be an exact substring of every approved document it cites | **High.** Exact text support is not source truth, freshness, authority, or semantic evaluation of paraphrases. Add source display/quality controls, entailment evaluation for richer generation, and human review |
| R-11 | Poisoned, stale, duplicated, or low-quality corpus content biases retrieval and generation | 3 | 4 | 12 High | Stable IDs, source metadata, retrieval scores, traceability | **High.** Establish provenance, freshness SLAs, malware/content scanning, deduplication, document approval, rollback, and index reconciliation |
| R-12 | Agentic retries amplify cost, latency, denial-of-service potential, or future provider rate-limit pressure | 4 | 3 | 12 High | Hard maximum of three retrievals and two rewrites; `top_k` cap; deterministic termination | **Moderate to high.** Context/output/token and time budgets are not implemented. Add authentication, quotas, concurrency limits, deadlines, cancellation, telemetry, and circuit breakers |
| R-13 | Model or dependency updates change grading, rewriting, or answer behavior | 4 | 3 | 12 High | Provider/model metadata in traces; deterministic mock tests; schema contracts | **Moderate to high.** Pin versions, maintain golden evaluations, require change approval, canary releases, and retain rollback capability |
| R-14 | Future API keys or credentials are committed, logged, exposed in exceptions, or placed in CLI arguments | 3 | 5 | 15 High | Current deterministic PoC uses no provider credential and has no credential fields in its trace | **Moderate if an adapter is added.** Use a secret manager, short-lived identity, scanning, rotation, least privilege, redaction, and incident playbooks |
| R-15 | A future provider returns malformed data or a network failure produces partial or unsafe output | 3 | 4 | 12 High | `ModelAdapter` is a typed seam; node exceptions fail closed in selected paths | **High until implemented.** There is no external adapter, JSON response parser, timeout, or retry policy. Add strict parsing, deadlines, provider SLOs, circuit breakers, telemetry, and chaos tests |
| R-16 | A user interprets the public PoC as production-certified or relies on it for consequential advice | 4 | 4 | 16 High | Prominent PoC scope; controlled abstention; limitations in all governance documents | **High.** Define acceptable-use policy, product notices, human decision ownership, legal/compliance review, and use-case approval |
| R-17 | The same public sample trace is mistaken for evidence of a live run | 3 | 2 | 6 Moderate | Sanitized example is labelled; live logs are separate and ignored | **Low to moderate.** Watermark examples and ensure dashboards distinguish fixture, test, and production evidence |
| R-18 | Hash-chain verification is overclaimed as proof that an event actually occurred at the stated time | 3 | 4 | 12 High | Documentation calls it tamper-evident, not immutable; verifier checks internal consistency only | **Moderate.** Use trusted timestamps, signer identity, protected keys, external anchoring, and independent retention |
| R-19 | Unbounded objective text, corpus size, document text, or adapter output causes memory pressure or excessive context | 3 | 3 | 9 Moderate | CLI constrains `top_k` to `1..20`; rewritten queries are truncated to 2,000 characters | **High for hostile input.** Objective, file, document, corpus, and generated-output limits are not implemented; add gateway limits, streaming quotas, resource isolation, load tests, and admission control |
| R-20 | Trace or error handling records personal data without a lawful purpose or keeps it too long | 3 | 5 | 15 High | Data-minimized schema; no raw content by default; explicit logging warnings | **High until deployment-specific review.** Complete privacy assessment, purpose limitation, retention schedule, data-subject process, residency mapping, and access audit |
| R-21 | A caller self-asserts a permissive tenant, group, or clearance through CLI settings | 3 | 4 | 12 High | Clearance is restricted to known labels; search still applies supplied values consistently | **High outside the trusted local demo.** There is no authentication or authorization of those values; derive access context from authoritative identity and policy services |
| R-22 | Automated grounding or policy checks become unavailable and the system silently bypasses them | 2 | 5 | 10 High | Controls are in the required path; failure blocks governed output | **Moderate.** Add control-health monitoring, explicit degraded modes that cannot answer, alerts, and tested recovery procedures |

## Agentic-specific risk concentration

Normal RAG already carries retrieval, privacy, prompt-injection, grounding, and provider risks. The agentic design adds or amplifies:

- **decision risk:** a grader selects the next path;
- **state risk:** rewritten queries and accumulated evidence can drift across cycles;
- **amplification risk:** one request can cause several retrieval and model calls;
- **observability risk:** a final answer alone does not reveal why a route was selected; and
- **control-bypass risk:** an LLM-produced decision might be mistaken for authorization.

The iteration cap addresses amplification and termination. Typed state and immutable objectives address state drift. The trace addresses observability. Deterministic code—not the grader—enforces authorization, attempt bounds, citation allowlists, and terminal behavior.

## Risk treatment priorities

Before any use with non-public data, the highest-priority treatments are:

1. Establish trusted identity, entitlement, and ingestion metadata controls.
2. Decide whether data may reach the selected LLM provider and enforce that decision at the network boundary.
3. Move trace evidence into protected centralized storage with defined retention and access.
4. Evaluate grader, retrieval, citation, abstention, and prompt-injection performance using representative labelled cases.
5. Add secrets management, dependency governance, monitoring, quotas, and incident response.
6. Assign a human owner for output use and residual-risk acceptance.

## Risk acceptance and ownership

The repository owner can accept the limitations of a public educational demonstration. That does not transfer acceptance to an enterprise deployment. A production risk register should name, at minimum:

- business owner;
- system owner;
- data owner;
- model-risk owner;
- security and privacy reviewers;
- control operator;
- evidence reviewer; and
- residual-risk approver.

Each production risk needs a due date, treatment status, measurable control evidence, exception expiry, and review cadence.

## Review triggers

Review this register when any of the following changes:

- graph nodes, conditional edges, or maximum attempts;
- corpus, embedding model, chunking, or vector-store backend;
- authorization metadata or policy semantics;
- LLM provider, endpoint, model, prompt, or generation parameters;
- trace fields, hash algorithm, storage location, or verifier behavior;
- intended users, data classification, geography, or business purpose; or
- a security incident, quality regression, new regulation, or material vulnerability.
