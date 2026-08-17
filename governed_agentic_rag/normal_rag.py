from __future__ import annotations

import uuid
import re
from pathlib import Path

from .models import DeterministicDemoModel, ModelAdapter
from .retrieval import InMemoryVectorStore
from .schemas import RAGResult
from .tracing import TraceWriter, sha256_text


SAFE_MODEL_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


class NormalRAG:
    """Linear baseline: retrieve once, then generate once."""

    def __init__(
        self,
        vector_store: InMemoryVectorStore,
        *,
        model: ModelAdapter | None = None,
        top_k: int = 3,
        tenant_id: str = "demo",
        groups: frozenset[str] = frozenset(),
        clearance: str = "internal",
        log_dir: str | Path = "logs",
    ) -> None:
        self.vector_store = vector_store
        self.model = model or DeterministicDemoModel()
        if not SAFE_MODEL_ID_PATTERN.fullmatch(self.model.model_id):
            raise ValueError("model_id must be a non-sensitive stable identifier")
        self.top_k = top_k
        self.tenant_id = tenant_id
        self.groups = groups
        self.clearance = clearance
        self.log_dir = Path(log_dir)

    def run(self, objective: str) -> RAGResult:
        objective = objective.strip()
        if not objective:
            raise ValueError("objective must not be empty")

        run_id = str(uuid.uuid4())
        trace = TraceWriter(self.log_dir, run_id, "normal", objective)
        try:
            trace.append(
                event_type="run_started",
                node="START",
                iteration=0,
                query=objective,
                decision="retrieve_once",
                details={"model_id": self.model.model_id, "top_k": self.top_k},
            )
            documents = self.vector_store.search(
                objective,
                top_k=self.top_k,
                tenant_id=self.tenant_id,
                groups=self.groups,
                clearance=self.clearance,
            )
            trace.append(
                event_type="node_completed",
                node="retrieve_context",
                iteration=1,
                query=objective,
                documents=documents,
                decision="generate",
                reason_code="SINGLE_PASS_RETRIEVAL",
            )

            if documents:
                answer, citations = self.model.generate(objective, documents)
                allowed_ids = {item.document_id for item in documents}
                if not citations or not set(citations).issubset(allowed_ids):
                    answer = "The baseline could not produce a cited answer."
                    citations = ()
                    status = "abstained"
                    reason = "CITATION_VALIDATION_FAILED"
                else:
                    status = "answered"
                    reason = "SINGLE_PASS_ANSWER"
            else:
                answer = "No context was retrieved in the single normal-RAG pass."
                citations = ()
                status = "abstained"
                reason = "NO_CONTEXT_SINGLE_PASS"

            trace.append(
                event_type="node_completed",
                node="generate_output",
                iteration=1,
                query=objective,
                documents=documents,
                decision=status,
                reason_code=reason,
                citation_ids=citations,
                details={"answer_sha256": sha256_text(answer)},
            )
            final_hash = trace.append(
                event_type="run_completed",
                node="END",
                iteration=1,
                query=objective,
                decision=status,
                reason_code=reason,
                citation_ids=citations,
                details={"answer_sha256": sha256_text(answer)},
            )
            return RAGResult(
                run_id=run_id,
                mode="normal",
                status=status,
                answer=answer,
                citations=tuple(citations),
                retrieval_attempts=1,
                query_rewrites=0,
                termination_reason=reason,
                trace_file=trace.path.as_posix(),
                final_event_hash=final_hash,
            )
        except Exception as exc:
            try:
                trace.append(
                    event_type="run_failed",
                    node="ERROR",
                    iteration=1,
                    query=objective,
                    decision="failed",
                    reason_code=exc.__class__.__name__,
                )
            except Exception:
                pass
            raise
        finally:
            trace.close()
