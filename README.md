# Governed Agentic RAG PoC

**Bounded autonomy, inspectable decisions, evidence-based answers.**

This public proof of concept demonstrates the practical difference between a
normal Retrieval-Augmented Generation (RAG) pipeline and an Agentic RAG
workflow. The Agentic workflow can evaluate weak retrieval, rewrite its query,
retrieve again, and decide whether to answer or abstain. LangGraph provides the
stateful, cyclical execution graph.

The project adds application-level governance controls around that autonomy:
authorization-aware retrieval, a relevance gate, a deterministic three-attempt
limit, citation validation, controlled abstention, and a separate
hash-chained JSONL trace for every output.

> **Important scope statement:** This is a governed-by-design educational PoC.
> It is not production-ready, independently audited, certified, or evidence of
> compliance with any regulation or enterprise policy.

## The question this repository answers

A normal RAG application can retrieve weak context and still produce a fluent
answer. When that happens, an enterprise reviewer needs more than the answer:

- Was the retrieved evidence relevant?
- Did the application search again when evidence was weak?
- Was authorization applied to every search?
- Which documents were approved for generation?
- Why did execution answer or abstain?
- Can the path be inspected without placing raw private content in a log?
- Was the agent free to loop forever?

This PoC makes those questions visible in code, tests, output metadata, and a
per-run trace.

## What “governed” means here

Traceability alone does **not** make an AI application governed.

| Governance question | Required element |
|---|---|
| What may the agent do? | Policy |
| Where is the rule applied? | Enforcement |
| What proves that it was applied? | Evidence |
| Who reviews and corrects failures? | Accountability |

The trace supplies evidence. The state machine, filters, gates, validation, and
attempt limit supply application-level enforcement. Human ownership, source
approval, retention rules, incident response, independent assurance, and
regulatory mapping remain organizational responsibilities.

The precise claim for this repository is:

> It demonstrates bounded and traceable application-level governance controls
> for an educational Agentic RAG workflow.

See [GOVERNANCE.md](GOVERNANCE.md) for the control model, risk register,
responsibility boundary, and maturity roadmap.

## Normal RAG versus Agentic RAG

The repository implements both modes against the same synthetic corpus,
retriever, access context, deterministic model adapter, and trace format. That
makes the control-flow difference observable rather than theoretical.

| Dimension | Normal RAG baseline | Agentic RAG in this PoC |
|---|---|---|
| Shape | Linear | Cyclical and conditional |
| Retrieval | Exactly one search | Up to three searches |
| State | Minimal request state | Typed state persists the objective, current query, evidence, decisions, and counters |
| Evidence evaluation | No relevance-grading node | `grade_documents` must approve evidence |
| Query correction | None | `rewrite_query` reformulates a weak search |
| Routing | Retrieve, then generate | Retrieve, grade, rewrite/retry, generate or abstain |
| Autonomy | No autonomous correction | Bounded autonomous correction |
| Exit rule | Ends after the single pass | Ends on sufficient evidence or the third attempt |
| Generation boundary | Uses retrieved documents | Uses only grader-approved document IDs |
| Failure behaviour | No context causes a single-pass abstention | Insufficient evidence causes a controlled bounded abstention |
| Main benefit | Simplicity and lower latency | Better opportunity to recover from weak retrieval |
| Added risk | Weak retrieval can flow directly to generation | Rewrites can drift, loops add cost, and the grader can be wrong |

“Agentic” here does not mean multiple personas, unrestricted tools, or unlimited
autonomy. It means the application independently chooses between retrieve,
grade, rewrite, retry, answer, and abstain actions while retaining state and
obeying a fixed boundary.

### Work and cost implication

For `n` Agentic retrieval attempts, where `1 <= n <= 3`, the workflow
performs:

- `n` retrieval operations;
- `n` grading operations;
- at most `n - 1` rewrite operations; and
- at most one generation operation.

The third-attempt successful path therefore has three retrievals, three grades,
two rewrites, and one generation. In this deterministic PoC those operations
do not create provider charges. If an adapter maps each operation to an
external model call, retries directly increase latency and cost. Bounded
autonomy is therefore an economic control as well as a safety control.

## Execution graph

```mermaid
flowchart TD
    U([User objective]) --> R[retrieve_context]
    R --> G[grade_documents]
    G --> D{Evidence directly sufficient?}
    D -->|Yes| O[generate_output]
    D -->|No and attempts less than 3| W[rewrite_query]
    W --> R
    D -->|No and attempt equals 3| O
    O --> T{Grounded cited answer?}
    T -->|Yes| A([Answer plus run_id])
    T -->|No| X([Controlled abstention plus run_id])

    R -. structured event .-> L[(Per-run JSONL trace)]
    G -. structured event .-> L
    W -. structured event .-> L
    O -. structured event .-> L
```

The four Agentic nodes are:

1. **`retrieve_context`** — searches the deterministic in-memory vector-store
   equivalent after tenant, classification, clearance, and group filtering.
2. **`grade_documents`** — evaluates whether the retrieved evidence covers
   the objective and records an explicit reason code.
3. **`rewrite_query`** — preserves the original objective while adding search
   terms, then routes back to retrieval.
4. **`generate_output`** — generates from approved documents only, validates
   citations, or returns a deterministic abstention.

The third insufficient grade routes to `generate_output`, which recognizes
that no evidence was approved and emits the terminal abstention. There is no
fourth retrieval path.

## State carried across the graph

The LangGraph `TypedDict` state makes the workflow explicit:

| State field | Purpose |
|---|---|
| `run_id` | Correlates output with one trace file |
| `original_objective` | Retains the user's immutable purpose |
| `current_query` | Holds the active retrieval query |
| `query_history` | Shows how many rewrites occurred |
| `retrieved_documents` | Holds evidence from the current attempt |
| `retrieval_attempts` | Enforces the deterministic limit |
| `grade_sufficient` | Records whether evidence passed the gate |
| `approved_document_ids` | Constrains evidence available to generation |
| `grade_reason_code` | Gives a structured grading outcome |
| `final_answer` and `citations` | Hold the terminal user-facing result |
| `status` and `termination_reason` | Explain how and why execution ended |

## Governance controls demonstrated

| Control objective | PoC enforcement | Runtime evidence |
|---|---|---|
| Bound autonomy | Maximum three retrieval attempts | Iteration events and terminal reason |
| Preserve purpose | Original objective remains separate from rewritten query | Objective and query hashes |
| Apply least privilege | Tenant, classification, group, and clearance filter on every search | Returned document IDs |
| Reject weak context | Sufficiency grade before generation | Grade decision, coverage, and reason code |
| Constrain generation | Only approved IDs are passed to the generator | Approved IDs and citations |
| Fail safely | Insufficient context and invalid citations cause abstention | Status and termination reason |
| Provide provenance | Citations use stable document IDs | Citation list in output and trace |
| Support investigation | One UUID and JSONL trace per run | Correlated node event sequence |
| Detect ordinary trace editing | Sequence validation and SHA-256 event hash chain | Final event hash and verifier result |
| Minimise logged content | Hash objectives/queries; omit document and answer text | Inspectable trace schema |

These are real controls inside the demonstration, but their scope is narrow.
For example, demo metadata is not enterprise IAM, and a local hash chain is not
an independently administered immutable audit ledger.

## Repository map

| Path | Purpose |
|---|---|
| [`governed_agentic_rag/agentic_rag.py`](governed_agentic_rag/agentic_rag.py) | LangGraph nodes, routes, bounded loop, citation gate, and abstention |
| [`governed_agentic_rag/normal_rag.py`](governed_agentic_rag/normal_rag.py) | Linear one-retrieval baseline |
| [`governed_agentic_rag/models.py`](governed_agentic_rag/models.py) | Swappable model protocol and deterministic demo adapter |
| [`governed_agentic_rag/retrieval.py`](governed_agentic_rag/retrieval.py) | Synthetic-document loader, retrieval, and authorization filtering |
| [`governed_agentic_rag/schemas.py`](governed_agentic_rag/schemas.py) | Documents, graph state, grades, and public result schema |
| [`governed_agentic_rag/tracing.py`](governed_agentic_rag/tracing.py) | Per-run JSONL writer, hash chain, and verifier |
| [`governed_agentic_rag/cli.py`](governed_agentic_rag/cli.py) | `run`, `compare`, and `verify-trace` commands |
| [`data/sample_documents.jsonl`](data/sample_documents.jsonl) | Synthetic public demonstration corpus, including a denied document |
| [`tests/test_poc.py`](tests/test_poc.py) | Behaviour, boundary, authorization, privacy, and trace-integrity tests |
| [`examples/`](examples/) | Committed normal/Agentic outputs and sanitized traces |
| [`scripts/run_demo.ps1`](scripts/run_demo.ps1) | Windows comparison demonstration |
| [`scripts/run_demo.sh`](scripts/run_demo.sh) | macOS/Linux comparison demonstration |
| [`LEARNING_LOG.md`](LEARNING_LOG.md) | Personal leadership learning record using the CXO template |
| [`GOVERNANCE.md`](GOVERNANCE.md) | Governance boundary, control register, risks, and roadmap |
| [`docs/source-register.md`](docs/source-register.md) | Source provenance and distinction between sourced facts and design choices |
| [`SECURITY.md`](SECURITY.md) | Security scope and responsible disclosure guidance |
| [`LICENSE`](LICENSE) | Public-use and copyright terms |

Additional focused references are available under [`docs/`](docs/) as they
are developed.

## Quick start

### Prerequisites

- Python 3.11 or later.
- A terminal opened at this repository's root.
- No API key, hosted model, or network service is needed for the deterministic
  demonstration.

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install the project

```powershell
py -m pip install --upgrade pip
py -m pip install -e .
```

The only runtime dependency is LangGraph. The deterministic adapter and
in-memory vector-store equivalent keep the learning path inspectable.

### 3. Compare normal and Agentic RAG

```powershell
py -m governed_agentic_rag compare --question "How does this PoC provide auditability and prevent unsupported answers?" --pretty
```

The result contains separate `normal_rag` and `agentic_rag` objects. Each
object includes:

- `run_id`;
- mode and terminal status;
- answer and citation IDs;
- retrieval-attempt and rewrite counts;
- a structured termination reason;
- the trace-file path; and
- the final event hash.

The included comparison question is intentionally useful for observing a weak
first Agentic retrieval, query rewriting, another retrieval, evidence approval,
and cited generation. The normal mode does not get that correction path.

### 4. Run one mode

Agentic:

```powershell
py -m governed_agentic_rag run --mode agentic --question "What makes an Agentic RAG workflow governable?" --pretty
```

Normal baseline:

```powershell
py -m governed_agentic_rag run --mode normal --question "What does normal RAG do?" --pretty
```

### 5. Observe deterministic abstention

```powershell
py -m governed_agentic_rag run --mode agentic --question "What is the lunar payroll tax formula for Mars?" --pretty
```

Expected control outcome:

- `status` is `abstained`;
- `retrieval_attempts` is exactly `3`;
- `query_rewrites` is exactly `2`; and
- `termination_reason` is `MAX_ATTEMPTS_WITHOUT_EVIDENCE`.

This is a governance feature: the system stops predictably when its evidence
requirement is not met.

## Access-context demonstration

Runtime search options include:

- `--tenant-id` for tenant isolation;
- repeatable `--group` values;
- `--clearance public|internal|confidential|restricted`; and
- `--top-k` from 1 to 20.

Example:

```powershell
py -m governed_agentic_rag run --mode agentic --tenant-id demo --clearance internal --group analysts --question "How are retrieved documents controlled?" --pretty
```

The sample corpus contains a restricted document owned by another tenant.
Tests confirm that it is filtered before similarity results are returned and
never becomes approved evidence or a citation. This demonstrates the
enforcement location; it is not a replacement for an enterprise identity or
policy service.

### Configuration

Command-line values take precedence over these environment-backed defaults:

| Environment variable | Default | Purpose |
|---|---|---|
| `RAG_LOG_DIR` | `logs` | Directory for live per-run JSONL traces |
| `RAG_TENANT_ID` | `demo` | Tenant used by the retrieval policy |
| `RAG_CLEARANCE` | `internal` | Maximum permitted document classification |

Copy [`.env.example`](.env.example) as a reference, but note that this PoC
does not automatically load `.env` files. Set variables in the shell or pass
the equivalent command-line option. The repeatable `--group`, corpus path,
and `--top-k` are command-line options.

## Trace every output

Each execution creates a different UUID and writes:

```text
logs/<run_id>.jsonl
```

The public output's `run_id` and `trace_file` identify the corresponding
trace. The trace is intentionally separate from the answer so that user-facing
output and governance evidence can have different access and retention
policies.

A node event records structured fields such as:

```json
{
  "schema_version": "1.0",
  "run_id": "00000000-0000-0000-0000-000000000000",
  "sequence": 3,
  "mode": "agentic",
  "event_type": "node_completed",
  "node": "grade_documents",
  "iteration": 1,
  "objective_sha256": "<hash>",
  "query_sha256": "<hash>",
  "document_ids": ["traceability-001"],
  "retrieval_scores": {
    "traceability-001": 0.42
  },
  "decision": "rewrite",
  "reason_code": "PARTIAL_OBJECTIVE_COVERAGE",
  "citation_ids": [],
  "previous_event_hash": "<previous-hash>",
  "event_hash": "<current-hash>"
}
```

The default trace does not store the raw question, rewritten query, document
text, or generated answer. It stores hashes and stable identifiers. That is
data minimisation, not anonymisation: document IDs, timing, scores, decisions,
and hashes may still be sensitive.

Runtime traces under `logs/` are excluded from Git. The repository commits
only synthetic examples under [`examples/`](examples/).

## Verify a trace

Copy the `trace_file` value from a run and execute:

```powershell
py -m governed_agentic_rag verify-trace logs/<run_id>.jsonl --pretty
```

A valid result resembles:

```json
{
  "valid": true,
  "reason": "TRACE_VERIFIED",
  "events": 8,
  "run_id": "00000000-0000-0000-0000-000000000000",
  "final_event_hash": "<hash>"
}
```

The verifier checks:

1. readable, non-empty JSONL;
2. contiguous sequence numbers;
3. consistent run IDs;
4. every previous-event link;
5. every canonical event hash;
6. a required `run_started` first event;
7. a required `run_completed` or `run_failed` terminal event; and
8. the absence of events after the terminal event.

It detects ordinary editing, deletion, insertion, and reordering within the
available trace. It does **not** prove that an event was truthful, prevent an
entire trace from being deleted, establish trustworthy time, or provide an
independently witnessed immutable record. See
[the traceability model](GOVERNANCE.md#traceability-model).

## Run the tests

```powershell
py -m unittest discover -s tests -v
```

The tests demonstrate:

- normal RAG performs one retrieval with no grading or rewriting;
- Agentic RAG can recover from weak retrieval through rewriting;
- insufficient evidence stops after exactly three attempts;
- authorization is applied before search results are returned;
- malformed authorization metadata is rejected;
- restricted cross-tenant context is excluded;
- each cited extractive claim is present in every document it cites;
- raw questions and document text are absent from traces;
- an untrusted adapter cannot place a raw objective in a trace reason code;
- separate outputs create separate traces;
- the verifier detects event tampering and rejects unknown schemas, missing run
  IDs, and non-finite JSON; and
- instructions embedded in a retrieved document do not override the workflow.

## Model and vector-store modularity

The running demo is deliberately deterministic. It is easy to inspect, has no
provider cost, requires no credentials, and produces repeatable routing for
tests.

[`ModelAdapter`](governed_agentic_rag/models.py) defines three behavioural
operations and a model identifier:

- `grade(objective, documents)`;
- `rewrite(objective, current_query, attempt)`; and
- `generate(objective, documents)`.

An adopter can implement that protocol for an external API or an air-gapped
local model and inject it into `AgenticRAG`. The retrieval implementation is
also isolated behind a small search boundary and can be replaced with Chroma
or another vector store.

Those replacements are extension seams, not production integrations included
in this PoC. A new model, prompt, embedding, threshold, or vector store changes
control behaviour and therefore requires fresh evaluation and approval.

## Why the log is also a risk

Post-application evidence becomes part of the Agentic RAG attack and privacy
surface. A trace can expose user intent, document identifiers, denied access,
organizational relationships, model behaviour, and system weaknesses.

At minimum, a real deployment must define:

- trace-field purpose and minimisation;
- encryption and access control;
- retention, rotation, deletion, legal hold, and residency;
- failed-write alerting;
- integrity protection outside the application administrator's control;
- monitoring of trace access; and
- accountable review and escalation roles.

A log without these controls can become a shadow data store. That is why the
PoC describes traces as **governance evidence**, not governance itself.

## Principal Agentic risks

| Risk | Why it matters | PoC response |
|---|---|---|
| Recursive error amplification | A bad rewrite can worsen later searches | Immutable objective and three-attempt limit |
| Correlated self-evaluation | A grader can confidently approve weak context | Structured grade and fail-closed validation; independent evaluation remains future work |
| Prompt injection | Retrieved text may contain hostile instructions | Documents are treated as evidence data by the deterministic adapter |
| Query drift | A rewrite may alter meaning or scope | Original objective retained; rewrite must share objective terms |
| Cost and latency growth | Each retry adds work | Deterministic upper bound |
| Privilege drift | A rewrite might search broader data | Access filter applied on every retrieval |
| Stale or malicious evidence | A citation can point to a bad source | Stable provenance IDs; source assurance remains an owner duty |
| False abstention | A strict grade can reject useful evidence | Explicit reason and trace support review |
| Trace leakage | Audit evidence may contain sensitive metadata | Raw text omitted and live traces excluded from Git |
| Trace tampering/deletion | Local evidence is not independently immutable | Hash-chain detection; external audit sink remains future work |
| Automation bias | “Grounded” may be mistaken for universally true | Clear scope and documented residual risk |

The detailed register is in [GOVERNANCE.md](GOVERNANCE.md#risk-register).

## Known limitations

- The deterministic keyword/concept model demonstrates routing; it is not a
  semantic foundation model.
- The in-memory vector-store equivalent is suitable for a small synthetic
  corpus, not enterprise-scale retrieval.
- The three-attempt limit is a deliberate control choice, not an empirically
  universal optimum.
- The grader can be wrong. A shared or correlated grader is not independent
  assurance.
- Citation presence proves provenance syntax, not that the source is true,
  current, complete, or semantically sufficient.
- Sample metadata is not an authoritative IAM or policy decision service.
- SHA-256 event chaining detects many changes but provides neither encryption,
  digital signatures, external timestamping, nor immutable retention.
- Hashing low-entropy questions does not prevent dictionary inference.
- A local trace can be deleted, withheld, or generated dishonestly by a
  compromised runtime.
- The PoC does not supply production secrets, KMS, DLP, SIEM, incident,
  privacy, legal-hold, model-risk, availability, or disaster-recovery controls.
- “Answered” means the implemented evidence and citation gates passed. It does
  not mean the answer is universally true.
- External and local LLM adapters are architectural extension points, not
  bundled or certified integrations.

## Governance maturity roadmap

| Level | Description | Capability |
|---|---|---|
| 0 — Linear | Conventional RAG | Retrieve once and generate |
| 1 — Bounded | Controlled Agentic RAG | Stateful correction, evidence gate, hard limit, abstention |
| 2 — Observable | This governed-by-design PoC | Policy filters, provenance, per-run traces, integrity verification |
| 3 — Operational | Managed internal service | Enterprise IAM, encryption, central logs, DLP, monitoring, retention, incident runbooks |
| 4 — Assured | Independently evaluated service | Separate evaluator, red-team evidence, signed releases, immutable audit sink |
| 5 — Institutional | Organization-wide governance | Accountable portfolio ownership, regulatory mapping, periodic control testing |

This repository targets Levels 1 and 2. Later levels require organizational
authority, infrastructure, operating processes, and independent evidence that
application code alone cannot provide.

## Suggested learning path

1. Read the [personal learning log](LEARNING_LOG.md) for the business and
   leadership framing.
2. Run `compare` and inspect the difference in retrieval attempts and query
   rewrites.
3. Open the two trace files and follow their node sequences.
4. Verify both traces.
5. Run the no-evidence question and confirm exact bounded abstention.
6. Read [GOVERNANCE.md](GOVERNANCE.md) and identify which controls are code,
   evidence, operator responsibility, or roadmap.
7. Review [the source register](docs/source-register.md) to distinguish cited
   external concepts from the author's design choices.
8. Replace one deterministic component only after defining how its changed
   behaviour will be evaluated.

## Public repository and intellectual-property notice

The repository is publicly visible for educational review, portfolio
demonstration, and public discussion. Public visibility does not automatically
grant permission to copy, modify, distribute, sublicense, or commercially
exploit the material.

See [LICENSE](LICENSE) for the governing terms. Synthetic data and traces are
used so that no employer, customer, private prompt, credential, or proprietary
corpus needs to be published.

## Author

[Shibin Antony](https://github.com/shibinantony)
