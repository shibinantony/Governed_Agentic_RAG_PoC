from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal, TypedDict


@dataclass(frozen=True)
class Document:
    document_id: str
    source_id: str
    text: str
    tenant_id: str
    classification: str
    allowed_groups: tuple[str, ...]
    keywords: tuple[str, ...] = ()


@dataclass(frozen=True)
class RetrievedDocument:
    document: Document
    score: float

    @property
    def document_id(self) -> str:
        return self.document.document_id


@dataclass(frozen=True)
class GradeResult:
    sufficient: bool
    relevant_document_ids: tuple[str, ...]
    reason_code: str
    coverage: float


@dataclass(frozen=True)
class RAGResult:
    run_id: str
    mode: Literal["normal", "agentic"]
    status: Literal["answered", "abstained"]
    answer: str
    citations: tuple[str, ...]
    retrieval_attempts: int
    query_rewrites: int
    termination_reason: str
    trace_file: str
    final_event_hash: str

    def to_dict(self) -> dict[str, object]:
        value = asdict(self)
        value["citations"] = list(self.citations)
        return value


class AgentState(TypedDict):
    run_id: str
    original_objective: str
    current_query: str
    query_history: list[str]
    retrieved_documents: list[RetrievedDocument]
    retrieval_attempts: int
    grade_sufficient: bool
    approved_document_ids: list[str]
    grade_reason_code: str
    final_answer: str
    citations: list[str]
    status: Literal["running", "answered", "abstained"]
    termination_reason: str
