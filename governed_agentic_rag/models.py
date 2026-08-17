from __future__ import annotations

import re
from typing import Protocol, Sequence

from .retrieval import tokenize
from .schemas import GradeResult, RetrievedDocument


CONCEPT_ALIASES: dict[str, set[str]] = {
    "auditability": {"audit", "trace", "traceable", "traceability", "jsonl", "hash"},
    "prevent": {"bounded", "control", "enforcement", "filtering", "grading"},
    "unsupported": {"ungrounded", "citation", "citations", "abstention", "evidence"},
    "answers": {"answer", "response", "generation", "output"},
    "governed": {"governance", "control", "evidence", "accountability"},
    "governance": {"governed", "control", "evidence", "accountability"},
}


class ModelAdapter(Protocol):
    model_id: str

    def grade(
        self,
        objective: str,
        documents: Sequence[RetrievedDocument],
    ) -> GradeResult:
        ...

    def rewrite(self, objective: str, current_query: str, attempt: int) -> str:
        ...

    def generate(
        self,
        objective: str,
        documents: Sequence[RetrievedDocument],
    ) -> tuple[str, tuple[str, ...]]:
        ...


def _concepts(text: str) -> list[set[str]]:
    concepts: list[set[str]] = []
    for token in dict.fromkeys(tokenize(text)):
        concepts.append({token, *CONCEPT_ALIASES.get(token, set())})
    return concepts


class DeterministicDemoModel:
    """Deterministic stand-in that makes routing behavior reproducible."""

    model_id = "deterministic-demo-v1"

    def grade(
        self,
        objective: str,
        documents: Sequence[RetrievedDocument],
    ) -> GradeResult:
        if not documents:
            return GradeResult(False, (), "NO_DOCUMENTS", 0.0)

        objective_concepts = _concepts(objective)
        evidence_tokens: set[str] = set()
        relevant_ids: list[str] = []

        for retrieved in documents:
            document_tokens = set(tokenize(
                retrieved.document.text + " " + " ".join(retrieved.document.keywords)
            ))
            evidence_tokens.update(document_tokens)
            if any(concept.intersection(document_tokens) for concept in objective_concepts):
                relevant_ids.append(retrieved.document_id)

        covered = sum(
            1 for concept in objective_concepts if concept.intersection(evidence_tokens)
        )
        coverage = covered / max(1, len(objective_concepts))
        sufficient = bool(relevant_ids) and coverage >= 0.75
        return GradeResult(
            sufficient=sufficient,
            relevant_document_ids=tuple(relevant_ids) if sufficient else (),
            reason_code="DIRECT_EVIDENCE" if sufficient else "PARTIAL_OBJECTIVE_COVERAGE",
            coverage=coverage,
        )

    def rewrite(self, objective: str, current_query: str, attempt: int) -> str:
        del current_query
        additions: list[str] = []
        for token in tokenize(objective):
            additions.extend(sorted(CONCEPT_ALIASES.get(token, set())))
        if not additions:
            additions = ["authoritative", "evidence", "policy", "details"]
        unique_additions = list(dict.fromkeys(additions))
        return f"{objective} {' '.join(unique_additions)} retrieval-attempt-{attempt + 1}"

    def generate(
        self,
        objective: str,
        documents: Sequence[RetrievedDocument],
    ) -> tuple[str, tuple[str, ...]]:
        del objective
        statements: list[str] = []
        citations: list[str] = []
        for retrieved in documents[:3]:
            sentence = re.split(r"(?<=[.!?])\s+", retrieved.document.text.strip())[0]
            sentence = sentence.rstrip(".!? ")
            statements.append(f"{sentence} [{retrieved.document_id}].")
            citations.append(retrieved.document_id)
        if not statements:
            return "No retrieved evidence was available.", ()
        return " ".join(statements), tuple(citations)
