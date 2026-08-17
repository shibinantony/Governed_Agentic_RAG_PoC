from __future__ import annotations

import re
import math
import uuid
from pathlib import Path
from typing import Any, Literal, cast

from langgraph.graph import END, START, StateGraph

from .models import DeterministicDemoModel, ModelAdapter
from .retrieval import InMemoryVectorStore, tokenize
from .schemas import AgentState, RAGResult, RetrievedDocument
from .tracing import TraceWriter, sha256_text


MAX_RETRIEVAL_ATTEMPTS = 3
CITATION_PATTERN = re.compile(r"\[([A-Za-z0-9][A-Za-z0-9._-]{0,127})\]")
ALLOWED_GRADE_REASON_CODES = {
    "NO_DOCUMENTS",
    "DIRECT_EVIDENCE",
    "PARTIAL_OBJECTIVE_COVERAGE",
}
SAFE_MODEL_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


class AgenticRAG:
    """Bounded LangGraph retrieve-grade-rewrite-generate workflow."""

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

    def _retrieve_context(
        self,
        state: AgentState,
        trace: TraceWriter,
    ) -> dict[str, Any]:
        attempt = state["retrieval_attempts"] + 1
        documents = self.vector_store.search(
            state["current_query"],
            top_k=self.top_k,
            tenant_id=self.tenant_id,
            groups=self.groups,
            clearance=self.clearance,
        )
        trace.append(
            event_type="node_completed",
            node="retrieve_context",
            iteration=attempt,
            query=state["current_query"],
            documents=documents,
            decision="grade",
            reason_code="AUTHORIZED_RETRIEVAL_COMPLETE",
        )
        return {
            "retrieved_documents": documents,
            "retrieval_attempts": attempt,
            "grade_sufficient": False,
            "approved_document_ids": [],
            "grade_reason_code": "NOT_GRADED",
        }

    def _grade_documents(
        self,
        state: AgentState,
        trace: TraceWriter,
    ) -> dict[str, Any]:
        documents = state["retrieved_documents"]
        try:
            grade = self.model.grade(state["original_objective"], documents)
            if type(grade.sufficient) is not bool:
                raise ValueError("invalid grader sufficiency value")
            if (
                not isinstance(grade.reason_code, str)
                or grade.reason_code not in ALLOWED_GRADE_REASON_CODES
            ):
                raise ValueError("invalid grader reason code")
            if (
                type(grade.coverage) not in {int, float}
                or not math.isfinite(grade.coverage)
                or not 0.0 <= grade.coverage <= 1.0
            ):
                raise ValueError("invalid grader coverage")
            if not isinstance(grade.relevant_document_ids, tuple) or not all(
                isinstance(identifier, str)
                for identifier in grade.relevant_document_ids
            ):
                raise ValueError("invalid grader document identifiers")
            candidate_ids = {item.document_id for item in documents}
            approved_ids = list(grade.relevant_document_ids)
            if not set(approved_ids).issubset(candidate_ids):
                raise ValueError("grader approved an unknown document")
            sufficient = grade.sufficient and bool(approved_ids)
            reason_code = grade.reason_code
            coverage = grade.coverage
        except Exception:
            sufficient = False
            approved_ids = []
            reason_code = "GRADER_FAILED_CLOSED"
            coverage = 0.0

        if sufficient:
            route = "generate"
        elif state["retrieval_attempts"] >= MAX_RETRIEVAL_ATTEMPTS:
            route = "abstain"
        else:
            route = "rewrite"

        trace.append(
            event_type="node_completed",
            node="grade_documents",
            iteration=state["retrieval_attempts"],
            query=state["current_query"],
            documents=documents,
            decision=route,
            reason_code=reason_code,
            details={
                "coverage": round(coverage, 4),
                "approved_document_ids": approved_ids,
            },
        )
        return {
            "grade_sufficient": sufficient,
            "approved_document_ids": approved_ids if sufficient else [],
            "grade_reason_code": reason_code,
        }

    @staticmethod
    def _route_after_grade(
        state: AgentState,
    ) -> Literal["rewrite_query", "generate_output"]:
        if state["grade_sufficient"]:
            return "generate_output"
        if state["retrieval_attempts"] >= MAX_RETRIEVAL_ATTEMPTS:
            return "generate_output"
        return "rewrite_query"

    def _rewrite_query(
        self,
        state: AgentState,
        trace: TraceWriter,
    ) -> dict[str, Any]:
        try:
            rewritten = self.model.rewrite(
                state["original_objective"],
                state["current_query"],
                state["retrieval_attempts"],
            ).strip()
            if not rewritten:
                raise ValueError("empty rewrite")
            objective_terms = set(tokenize(state["original_objective"]))
            if objective_terms and not objective_terms.intersection(tokenize(rewritten)):
                rewritten = f"{state['original_objective']} {rewritten}"
            rewritten = rewritten[:2_000]
            reason_code = "QUERY_REWRITTEN"
        except Exception:
            rewritten = (
                f"{state['original_objective']} authoritative evidence policy details"
            )[:2_000]
            reason_code = "REWRITE_FALLBACK"

        trace.append(
            event_type="node_completed",
            node="rewrite_query",
            iteration=state["retrieval_attempts"],
            query=rewritten,
            decision="retrieve_again",
            reason_code=reason_code,
            details={"query_history_length": len(state["query_history"]) + 1},
        )
        return {
            "current_query": rewritten,
            "query_history": [*state["query_history"], rewritten],
        }

    @staticmethod
    def _validate_citations(
        answer: str,
        returned_citations: tuple[str, ...],
        approved_documents: list[RetrievedDocument],
    ) -> bool:
        approved_text = {
            item.document_id: " ".join(item.document.text.casefold().split())
            for item in approved_documents
        }
        approved_ids = set(approved_text)
        inline_citations = set(CITATION_PATTERN.findall(answer))
        if not inline_citations or inline_citations != set(returned_citations):
            return False
        if not inline_citations.issubset(approved_ids):
            return False
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", answer):
            sentence_citations = CITATION_PATTERN.findall(sentence)
            claim = CITATION_PATTERN.sub("", sentence).strip(" \t\r\n-.!?")
            if len(tokenize(claim)) >= 2:
                if not sentence_citations:
                    return False
                normalized_claim = " ".join(claim.casefold().split())
                if not all(
                    normalized_claim in approved_text[citation]
                    for citation in sentence_citations
                ):
                    return False
        return True

    def _generate_output(
        self,
        state: AgentState,
        trace: TraceWriter,
    ) -> dict[str, Any]:
        if not state["grade_sufficient"]:
            answer = (
                "Insufficient verified context after three bounded retrieval attempts."
            )
            citations: tuple[str, ...] = ()
            status = "abstained"
            reason_code = "MAX_ATTEMPTS_WITHOUT_EVIDENCE"
            approved_documents: list[RetrievedDocument] = []
        else:
            approved_ids = set(state["approved_document_ids"])
            approved_documents = [
                item
                for item in state["retrieved_documents"]
                if item.document_id in approved_ids
            ]
            try:
                answer, citations = self.model.generate(
                    state["original_objective"],
                    approved_documents,
                )
                if not self._validate_citations(answer, citations, approved_documents):
                    raise ValueError("citation validation failed")
                status = "answered"
                reason_code = "GROUNDED_ANSWER"
            except Exception:
                answer = "Generation failed the grounding and citation controls."
                citations = ()
                status = "abstained"
                reason_code = "GENERATION_FAILED_CLOSED"

        trace.append(
            event_type="node_completed",
            node="generate_output",
            iteration=state["retrieval_attempts"],
            query=state["current_query"],
            documents=approved_documents,
            decision=status,
            reason_code=reason_code,
            citation_ids=citations,
            details={"answer_sha256": sha256_text(answer)},
        )
        return {
            "final_answer": answer,
            "citations": list(citations),
            "status": status,
            "termination_reason": reason_code,
        }

    def _build_graph(self, trace: TraceWriter) -> Any:
        builder = StateGraph(AgentState)
        builder.add_node(
            "retrieve_context",
            lambda state: self._retrieve_context(state, trace),
        )
        builder.add_node(
            "grade_documents",
            lambda state: self._grade_documents(state, trace),
        )
        builder.add_node(
            "rewrite_query",
            lambda state: self._rewrite_query(state, trace),
        )
        builder.add_node(
            "generate_output",
            lambda state: self._generate_output(state, trace),
        )
        builder.add_edge(START, "retrieve_context")
        builder.add_edge("retrieve_context", "grade_documents")
        builder.add_conditional_edges(
            "grade_documents",
            self._route_after_grade,
            {
                "rewrite_query": "rewrite_query",
                "generate_output": "generate_output",
            },
        )
        builder.add_edge("rewrite_query", "retrieve_context")
        builder.add_edge("generate_output", END)
        return builder.compile()

    def run(self, objective: str) -> RAGResult:
        objective = objective.strip()
        if not objective:
            raise ValueError("objective must not be empty")

        run_id = str(uuid.uuid4())
        trace = TraceWriter(self.log_dir, run_id, "agentic", objective)
        initial_state: AgentState = {
            "run_id": run_id,
            "original_objective": objective,
            "current_query": objective,
            "query_history": [objective],
            "retrieved_documents": [],
            "retrieval_attempts": 0,
            "grade_sufficient": False,
            "approved_document_ids": [],
            "grade_reason_code": "NOT_GRADED",
            "final_answer": "",
            "citations": [],
            "status": "running",
            "termination_reason": "",
        }

        try:
            trace.append(
                event_type="run_started",
                node="START",
                iteration=0,
                query=objective,
                decision="retrieve",
                details={
                    "model_id": self.model.model_id,
                    "top_k": self.top_k,
                    "maximum_retrieval_attempts": MAX_RETRIEVAL_ATTEMPTS,
                },
            )
            final_state = cast(
                AgentState,
                self._build_graph(trace).invoke(
                    initial_state,
                    config={"recursion_limit": 20},
                ),
            )
            final_hash = trace.append(
                event_type="run_completed",
                node="END",
                iteration=final_state["retrieval_attempts"],
                query=final_state["current_query"],
                decision=final_state["status"],
                reason_code=final_state["termination_reason"],
                citation_ids=final_state["citations"],
                details={"answer_sha256": sha256_text(final_state["final_answer"])},
            )
            return RAGResult(
                run_id=run_id,
                mode="agentic",
                status=cast(Literal["answered", "abstained"], final_state["status"]),
                answer=final_state["final_answer"],
                citations=tuple(final_state["citations"]),
                retrieval_attempts=final_state["retrieval_attempts"],
                query_rewrites=len(final_state["query_history"]) - 1,
                termination_reason=final_state["termination_reason"],
                trace_file=trace.path.as_posix(),
                final_event_hash=final_hash,
            )
        except Exception as exc:
            try:
                trace.append(
                    event_type="run_failed",
                    node="ERROR",
                    iteration=0,
                    query=objective,
                    decision="failed",
                    reason_code=exc.__class__.__name__,
                )
            except Exception:
                pass
            raise
        finally:
            trace.close()
