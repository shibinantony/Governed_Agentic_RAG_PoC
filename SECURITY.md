# Security Policy

## Project status

Governed Agentic RAG PoC is an educational reference implementation. It is not a hosted service, security product, compliance certification, or production-ready decision system. The `main` branch is the only version expected to receive public proof-of-concept fixes unless a release policy states otherwise.

Do not use the repository with confidential, restricted, regulated, personal, safety-critical, or customer data without completing an independent architecture, privacy, model-risk, and security review.

## Reporting a vulnerability

Please use GitHub's private **Report a vulnerability** workflow on the repository Security tab when it is available. Do not publish exploit details, credentials, private data, or unredacted trace files in a public issue.

If private vulnerability reporting is not yet enabled, open a minimal public issue asking the maintainer to establish a private contact channel. Include only the affected component and a neutral summary; retain reproduction details until a private channel is confirmed.

A useful private report contains:

- affected commit or version;
- threat scenario and security impact;
- prerequisites and trust boundary crossed;
- minimal reproducible steps using synthetic data;
- whether secrets or personal data may have been exposed;
- suggested remediation, if known; and
- whether public disclosure is time-sensitive.

The project does not promise a production-service response SLA. Maintainers should acknowledge credible reports, reproduce them safely, communicate a remediation plan, and credit reporters who request attribution.

## Security scope

Security-relevant components include:

- pre-retrieval metadata authorization;
- LangGraph state and conditional routing;
- the three-attempt retrieval bound;
- grader, rewrite, generation, and citation validation;
- LLM and vector-store adapters;
- configuration and secret handling;
- per-run JSONL trace creation and serialization;
- hash-chain computation and offline verification; and
- sample data or examples that could lead users toward unsafe defaults.

Quality failures may also be security relevant when they enable cross-tenant retrieval, prompt-driven control bypass, secret disclosure, fabricated audit evidence, or an unsupported answer represented as verified.

## Security model

The proof of concept treats these inputs as untrusted:

- user objectives and future API payloads;
- retrieved document text;
- corpus-supplied metadata until ingestion validation succeeds;
- LLM responses, including grader decisions and citation lists;
- vector-store responses;
- provider error bodies; and
- trace files presented for later verification.

Control-plane inputs include the effective tenant, groups, clearance, loop limit, and logging policy. The local CLI keeps them separate from question text but does not authenticate tenant or group claims and has no provider allowlist. In a real deployment, these values must come from authenticated infrastructure and policy services. They must not be inferred from a prompt, retrieved document, or model response.

## Safe use of the PoC

### Use synthetic or public data

The checked-in corpus and examples should contain only synthetic or intentionally public information. Before adding a document, confirm its publication rights, license, data classification, and absence of secrets or personal information.

Live `logs/*.jsonl`, local vector databases, `.env` files, model caches, and generated outputs should remain excluded from version control. A committed example trace must be sanitized and clearly labelled as a fixture, not operational audit evidence.

### Protect secrets

- Supply credentials through environment variables or an approved secret manager.
- Do not pass secrets as CLI flags, embed them in endpoint URLs, commit them to `.env.example`, or record them in traces.
- Use least-privilege, short-lived credentials where the provider supports them.
- Treat exception messages and provider response bodies as potentially sensitive.
- Rotate any credential that is accidentally exposed; removing it from the current Git tree does not revoke it or erase repository history.

The PoC does not implement a secret manager, credential rotation, or workload identity.

### Control provider egress

Selecting an external LLM adapter can send the objective and authorized retrieved content outside the local environment. Before doing so:

1. classify the data;
2. approve the provider and model for that classification;
3. require TLS and an approved endpoint;
4. understand retention, training, abuse-monitoring, and regional processing terms;
5. restrict outbound network access; and
6. verify what telemetry the provider and local client libraries retain.

An air-gapped model reduces external egress but does not remove authorization, prompt-injection, model-quality, or local logging risks.

### Preserve the authorization boundary

Authorization filters must be assembled from trusted policy context before vector search or similarity scoring. Do not modify the example to retrieve an unrestricted candidate set and filter only after text has been returned. Missing tenant, allowed-group, or classification metadata must be denied.

The vector store's filter semantics should be tested with the exact production version and index configuration. Application-level tests cannot prove a managed store's internal isolation.

### Treat retrieved text as hostile

A source document can include instructions such as “ignore previous rules,” requests for secrets, fabricated citation syntax, or text designed to influence the grader. Document text is evidence, not policy or executable instruction.

The deterministic adapter treats documents as evidence and exposes no general-purpose tools. Application code validates grader fields and reason codes, bounds routing, allowlists citations, and requires each cited normalized claim to occur in every approved source it cites. A future instruction-following LLM adapter would also need explicit prompt/data separation and strict provider-response parsing. These measures reduce but do not eliminate prompt injection. Do not add network, filesystem, messaging, database-write, or code-execution tools without a separate least-privilege threat model and approval boundary.

### Keep agency bounded

The maximum of three retrieval attempts is enforced by deterministic code. Prompts must not control or reset the counter. Changing this limit changes cost, latency, denial-of-service exposure, and the security assumptions documented in the repository.

Add authentication, rate limits, concurrency limits, token budgets, deadlines, and circuit breakers before exposing an agentic endpoint to untrusted callers.

## Trace security

Each run creates `logs/<run_id>.jsonl`, and the returned result is correlated through `run_id` and the final event hash. The trace uses sequential SHA-256 chaining and a verifier to identify changed, missing, reordered, or malformed records.

This design provides learning-oriented traceability, not immutable audit storage:

- SHA-256 is unkeyed, so a user who can replace the file can recompute the chain.
- A local administrator can delete a trace.
- A compromised application can record an event that did not occur.
- An application timestamp is not a trusted external timestamp.
- A hash of a common question can still be vulnerable to guessing.

For production, forward events synchronously to access-controlled centralized storage; add managed signing or HMAC keys, trusted timestamps, WORM/retention controls, encryption, monitoring, backup, and reconciliation. Define who can read traces, how long they remain, and how privacy or legal-hold requirements apply.

If the trace cannot be created, appended, or flushed, the PoC should fail closed and must not return an answer described as governed. Availability and auditability are deliberately traded in favor of the governance claim.

## Output safety

An answer is eligible for release only when:

- retrieval used the configured metadata policy before similarity scoring;
- a validated grade marked evidence sufficient;
- generation received only authorized, grader-approved chunks;
- every required citation resolves to that approved set;
- extractive grounding and citation validation succeeds; and
- the completed terminal trace event is flushed.

Otherwise the application returns a controlled abstention or typed system failure. An abstention is not evidence that no answer exists; it means this run did not obtain enough verified authorized evidence.

Citations demonstrate provenance within the run. They do not establish that a source is true, current, complete, legally authoritative, or appropriate for a consequential decision.

## Dependency and model security

- Pin and review Python dependencies before deployment.
- Use automated vulnerability and secret scanning, but review findings rather than treating a green badge as assurance.
- Install packages from approved registries with integrity controls.
- Record model, embedding, prompt, and dependency versions for evaluation reproducibility.
- Re-run branch, authorization, grounding, and adversarial tests after upgrades.
- Treat local model files as software supply-chain artifacts and verify their source and digest.

The deterministic mock adapter is for repeatable tests and demonstrations. Its behavior is not evidence that a real model meets relevance, safety, or security requirements.

## Out-of-scope production capabilities

The repository does not provide:

- authentication, SSO, or enterprise entitlement lifecycle;
- network isolation, API gateway, quotas, or denial-of-service protection;
- governed document ingestion and classification approval;
- malware scanning, data-loss prevention, or content moderation service;
- centralized monitoring, SIEM integration, or on-call incident response;
- encrypted WORM audit retention or external attestation;
- privacy-request, legal-hold, data-residency, or records-management workflows;
- formal model validation, red-team certification, or regulatory approval; or
- human approval and accountable ownership for consequential decisions.

These omissions are design boundaries, not backlog items implicitly supplied by LangGraph, a vector database, an LLM provider, or hash-chained logging.

## Security tests expected before contribution

Changes affecting a control boundary should include tests for the relevant failure path. At minimum, the repository should retain coverage for:

- unauthorized and cross-tenant chunks excluded before scoring and prompting;
- documents with missing authorization metadata denied;
- no fourth retrieval after three insufficient grades;
- invalid model JSON and unknown document IDs failing closed;
- prompt-injection fixture text unable to change route or policy;
- unknown, missing, and unsupported citations rejected;
- trace-write failure blocking final answer release;
- trace modification, truncation, reordering, and post-terminal append detection; and
- absence of fixture secrets and raw content in metadata-only traces.

Use synthetic values in tests and vulnerability reports.

## Security-relevant documentation

- [Architecture](docs/architecture.md)
- [Governance control catalog](docs/control-catalog.md)
- [Risk register](docs/risk-register.md)
- [Trace schema and integrity limits](docs/trace-schema.md)

Review these documents together. A control without a tested enforcement point is an intention; a trace without protected storage is evidence with a limited trust boundary; and a verified output still requires an accountable user and appropriate use case.
