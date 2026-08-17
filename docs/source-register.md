# Public Source Register

## Source policy

Only public sources support this learning package. Internal messages, attachments, employer material, client content, private repositories, production prompts, live traces, and confidential operational data are intentionally excluded.

Sources were checked on **17 August 2026**. A checked date establishes when a source was reviewed; it does not make a web page, software API, risk framework, or interpretation permanently current. Technical and governance claims must be revalidated when a dependency, model, architecture, threat, law, policy, or publication materially changes.

This register separates four kinds of statements:

1. **Public source fact:** A statement directly supported by the identified publication.
2. **Project observation:** A fact demonstrated by inspecting or testing this repository at a specific version.
3. **Architecture recommendation:** A design choice proposed for this PoC, not mandated by a source.
4. **Hypothesis to validate:** A quality, value, cost, risk-reduction, or adoption claim that requires evidence.

## Personal method and prior public work

| Source | Claims supported | Checked on | Revalidation trigger |
|---|---|---|---|
| [Daily learning template](https://github.com/shibinantony/Professional-Life-Ahead/blob/main/CXO_Learning_Log/templates/daily-learning-template.md) | The personal structure used here: learning objective, core insight, Director's framework, business problem, assumptions, analysis, executive proposition, validation, decision, and follow-up | 2026-08-17 | Template structure or repository location changes |
| [AI Director Learning Path](https://github.com/shibinantony/Professional-Life-Ahead/blob/main/CXO_Learning_Log/README.md) | Business-first learning principles; Value, Feasibility, Risk, Adoption, and Economics; separation of assumptions from evidence; one reusable asset per learning day | 2026-08-17 | Learning method or repository index changes |
| [Day 3: Transparency-as-Code assurance bundle](https://github.com/shibinantony/Professional-Life-Ahead/tree/main/CXO_Learning_Log/learning-log/2026-08-07-day-03-transparency-as-code) | Prior public convention for expanding a learning log into architecture, controls, tests, evidence schema, claim boundaries, source register, and originality statement | 2026-08-17 | Prior package is revised or superseded |

These sources establish the author's documentation method. They do not independently validate the technical or governance conclusions of this PoC.

## Retrieval-augmented generation source

| Source | Claims supported | Checked on | Revalidation trigger |
|---|---|---|---|
| [Lewis et al. — Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html) | Original RAG research framing that combines parametric generation with retrieved non-parametric memory; provenance and knowledge updating as relevant motivations | 2026-08-17 | A claim depends on a newer RAG method, benchmark, or production architecture |

The paper does not prescribe this repository's “normal,” “agentic,” or “governed” categories. Those categories are a project-specific explanatory framing and must not be presented as a formal standard taxonomy.

## Official LangGraph sources

| Source | Claims supported | Checked on | Revalidation trigger |
|---|---|---|---|
| [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview) | LangGraph as a low-level orchestration framework for stateful agent workflows; ability to mix deterministic and model-driven steps | 2026-08-17 | LangGraph major release, documentation migration, deprecation, or runtime redesign |
| [LangGraph Graph API overview](https://docs.langchain.com/oss/python/langgraph/graph-api) | Graph concepts of state, nodes, and edges; `StateGraph`; `TypedDict` state; compilation; fixed and conditional routing | 2026-08-17 | Graph API, state semantics, conditional-edge behaviour, or imports change |
| [Use the LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) | Official examples of state updates, sequences, conditional branches, loops, and graph compilation | 2026-08-17 | Examples no longer match the installed dependency version |

LangGraph documentation supports the orchestration mechanics. It does not make a graph governed, validate the document grader, provide access control automatically, or certify the PoC for production. Installed versions and the repository's dependency lock or requirements file remain the executable source of truth for compatibility.

## NIST AI risk-management sources

| Source | Claims supported | Checked on | Revalidation trigger |
|---|---|---|---|
| [NIST AI Risk Management Framework landing page](https://www.nist.gov/itl/ai-risk-management-framework) | AI RMF purpose, voluntary-use status, publication history, related resources, Generative AI Profile, and current revision notice | 2026-08-17 | NIST publishes a revised framework, finalises AI RMF 2.0, or changes the status of cited material |
| [NIST AI RMF 1.0 — NIST AI 100-1](https://doi.org/10.6028/NIST.AI.100-1) | Trustworthy and responsible AI risk-management framework; GOVERN, MAP, MEASURE, and MANAGE functions; documented testing, monitoring, and risk treatment | 2026-08-17 | Revised AI RMF, errata, superseding publication, or materially different deployment context |
| [NIST AI RMF Core](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/) | Public navigable presentation of the four AI RMF Core functions and their outcomes | 2026-08-17 | AIRC content or AI RMF Core is revised |
| [NIST Generative AI Profile — NIST AI 600-1](https://doi.org/10.6028/NIST.AI.600-1) | Generative-AI-specific risk considerations and suggested risk-management actions aligned with AI RMF | 2026-08-17 | NIST publishes an update, supplement, errata, or successor profile |

The PoC's Govern/Map/Measure/Manage discussion is an informal architecture mapping. It is not a complete AI RMF profile, conformity assessment, NIST endorsement, or proof that all relevant outcomes and actions are implemented.

## Security and logging sources

| Source | Claims supported | Checked on | Revalidation trigger |
|---|---|---|---|
| [OWASP Top 10 for Agentic Applications for 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/) | Current OWASP peer-reviewed risk framework for agentic systems and an operational starting point for identifying agent-specific security risks | 2026-08-17 | OWASP publishes a new edition, errata, revised risk taxonomy, or materially updated guidance |
| [OWASP LLM01:2025 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) | Direct and indirect prompt-injection risk; RAG does not fully mitigate prompt injection; suggested controls including constrained behaviour, validated output formats, least privilege, separation of untrusted content, human approval, and adversarial testing | 2026-08-17 | OWASP publishes a successor LLM Top 10 edition or revises LLM01 |
| [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) | Treat log inputs as untrusted; sanitise event data; exclude or protect secrets and sensitive information; protect log confidentiality, integrity, availability, access, retention, and disposal | 2026-08-17 | OWASP revises the guidance or the PoC adopts a different logging architecture |

OWASP guidance informs the threat and control discussion. Listing or mapping OWASP risks does not prove that the PoC is secure, and no mitigation should be described as fool-proof prevention of prompt injection. A local JSONL implementation does not automatically satisfy the logging guidance, and the guidance does not turn a trace file into an immutable audit ledger.

## Claim boundaries

| Statement | Classification and boundary |
|---|---|
| RAG combines generation with retrieved external/non-parametric information | Public research framing; implementations differ |
| LangGraph supports explicit state, nodes, edges, and conditional routing | Verified official documentation fact for the documentation checked date; confirm against the installed version |
| A retrieve-grade-rewrite cycle is “agentic” | Project explanatory definition, not a universal standards definition |
| Three retrieval attempts is the correct limit | Architecture hypothesis; three is a deterministic PoC risk boundary, not an empirically proven optimum |
| A separate JSONL trace is required by NIST AI RMF | Explicitly rejected; it is a project architecture choice |
| A run ID and node events make an output governed | Explicitly rejected; they provide evidence that must be connected to controls, ownership, tests, and remediation |
| The model grader's “sufficient” decision proves relevance | Explicitly rejected; it is a fallible model judgement requiring independent evaluation |
| A citation proves a claim is true | Explicitly rejected; a citation is a provenance pointer whose support and source quality still require validation |
| Bounded loops eliminate Agentic RAG risk | Explicitly rejected; they limit one class of execution risk while other risks remain |
| Referencing the OWASP Agentic Top 10 means the PoC is secure or OWASP-compliant | Explicitly rejected; the sources support threat identification and mitigation design, not certification |
| AI RMF alignment means NIST compliance or certification | Explicitly rejected; AI RMF is voluntary, and this PoC has not undergone such an assessment |
| Trace logging is harmless because it is post-application evidence | Explicitly rejected; logs introduce confidentiality, integrity, availability, retention, and misuse risks |
| The calculated ROI, recovery rate, latency, and cost are observed results | Explicitly rejected; all are hypotheses until measured |
| This repository is production-ready | Explicitly rejected; it is a teaching and validation PoC |

## Evidence still required

The following claims must be supported by repository tests or a pilot rather than by external citations:

- the graph always terminates within the configured maximum;
- the grader correctly separates sufficient and insufficient evidence;
- query rewriting improves retrieval without changing intent;
- unauthorised documents never enter retrieval, synthesis, or trace data;
- citations support the answer statements to which they are attached;
- malformed outputs and dependency failures result in safe termination;
- every returned run ID and final hash map to a complete, ordered, hash-valid event set with a terminal event;
- log minimisation prevents secrets, personal data, and unnecessary source content from being stored;
- Agentic RAG improves useful-answer rate enough to justify incremental latency and cost; and
- a reviewer can reconstruct the material path within the proposed time threshold.

## Freshness note

On **17 August 2026**, the NIST AI RMF landing page stated that AI RMF 1.0 was being revised. Treat AI RMF 1.0 and the Generative AI Profile as current cited guidance for this learning artifact, but check NIST for a final revision before using the mapping in a new release or enterprise decision.

LangGraph is actively developed. Recheck the official overview, Graph API documentation, installed package version, migration notes, and security advisories before changing or deploying the graph. Do not assume a documentation example for the latest release matches a pinned older dependency.

Before any production or regulated use, also validate the applicable legal, privacy, records-retention, cybersecurity, accessibility, sector, contractual, model-provider, and data-licensing requirements for the actual organisation and jurisdiction. This register is an evidence trail for a public learning PoC, not a substitute for qualified review.
