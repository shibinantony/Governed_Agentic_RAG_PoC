from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Iterable

from .schemas import Document, RetrievedDocument


TOKEN_PATTERN = re.compile(r"[a-z0-9][a-z0-9-]+", re.IGNORECASE)
IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "does", "for",
    "from", "how", "in", "is", "it", "of", "on", "or", "provide",
    "poc", "that", "the", "this", "to", "what", "when", "where", "which",
    "who", "why", "with",
}
CLASSIFICATION_RANK = {
    "public": 0,
    "internal": 1,
    "confidential": 2,
    "restricted": 3,
}


def tokenize(text: str) -> list[str]:
    return [
        token.casefold()
        for token in TOKEN_PATTERN.findall(text)
        if token.casefold() not in STOPWORDS
    ]


def load_documents(path: str | Path) -> list[Document]:
    documents: list[Document] = []
    document_ids: set[str] = set()
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            value = json.loads(line)
            required = {
                "document_id", "source_id", "text", "tenant_id",
                "classification", "allowed_groups",
            }
            missing = required.difference(value)
            if missing:
                raise ValueError(
                    f"Document line {line_number} is missing: {sorted(missing)}"
                )
            allowed_groups = value["allowed_groups"]
            keywords = value.get("keywords", [])
            classification = str(value["classification"]).casefold()
            if (
                not isinstance(allowed_groups, list)
                or not allowed_groups
                or not all(isinstance(item, str) and item.strip() for item in allowed_groups)
            ):
                raise ValueError(
                    f"Document line {line_number} has invalid allowed_groups metadata"
                )
            if not isinstance(keywords, list) or not all(
                isinstance(item, str) for item in keywords
            ):
                raise ValueError(f"Document line {line_number} has invalid keywords metadata")
            if classification not in CLASSIFICATION_RANK:
                raise ValueError(
                    f"Document line {line_number} has an invalid classification"
                )
            for field in ("document_id", "source_id", "text", "tenant_id"):
                if not isinstance(value[field], str) or not value[field].strip():
                    raise ValueError(
                        f"Document line {line_number} has an invalid {field}"
                    )
            if not IDENTIFIER_PATTERN.fullmatch(value["document_id"]):
                raise ValueError(f"Document line {line_number} has an unsafe document_id")
            if not IDENTIFIER_PATTERN.fullmatch(value["source_id"]):
                raise ValueError(f"Document line {line_number} has an unsafe source_id")
            if value["document_id"] in document_ids:
                raise ValueError(f"Document line {line_number} duplicates document_id")
            document_ids.add(value["document_id"])
            documents.append(Document(
                document_id=str(value["document_id"]),
                source_id=str(value["source_id"]),
                text=str(value["text"]),
                tenant_id=str(value["tenant_id"]),
                classification=classification,
                allowed_groups=tuple(item.strip() for item in allowed_groups),
                keywords=tuple(item for item in keywords),
            ))
    return documents


class InMemoryVectorStore:
    """Small deterministic vector-store equivalent for an inspectable PoC."""

    def __init__(self, documents: Iterable[Document]) -> None:
        self._documents = list(documents)
        self._vectors = {
            document.document_id: Counter(tokenize(document.text))
            for document in self._documents
        }

    @staticmethod
    def _authorized(
        document: Document,
        *,
        tenant_id: str,
        groups: frozenset[str],
        clearance: str,
    ) -> bool:
        if (
            not IDENTIFIER_PATTERN.fullmatch(document.document_id)
            or not IDENTIFIER_PATTERN.fullmatch(document.source_id)
            or not isinstance(document.allowed_groups, tuple)
            or not document.allowed_groups
            or not all(isinstance(item, str) and item for item in document.allowed_groups)
        ):
            return False
        if document.tenant_id != tenant_id:
            return False
        if document.classification not in CLASSIFICATION_RANK:
            return False
        if clearance not in CLASSIFICATION_RANK:
            return False
        if CLASSIFICATION_RANK[document.classification] > CLASSIFICATION_RANK[clearance]:
            return False
        return "*" in document.allowed_groups or bool(
            groups.intersection(document.allowed_groups)
        )

    @staticmethod
    def _cosine(left: Counter[str], right: Counter[str]) -> float:
        numerator = sum(value * right.get(term, 0) for term, value in left.items())
        left_norm = math.sqrt(sum(value * value for value in left.values()))
        right_norm = math.sqrt(sum(value * value for value in right.values()))
        if not left_norm or not right_norm:
            return 0.0
        return numerator / (left_norm * right_norm)

    def search(
        self,
        query: str,
        *,
        top_k: int,
        tenant_id: str,
        groups: frozenset[str],
        clearance: str,
        minimum_score: float = 0.01,
    ) -> list[RetrievedDocument]:
        query_vector = Counter(tokenize(query))
        matches: list[RetrievedDocument] = []

        for document in self._documents:
            if not self._authorized(
                document,
                tenant_id=tenant_id,
                groups=groups,
                clearance=clearance,
            ):
                continue
            score = self._cosine(query_vector, self._vectors[document.document_id])
            if score >= minimum_score:
                matches.append(RetrievedDocument(document=document, score=score))

        matches.sort(key=lambda item: (-item.score, item.document_id))
        return matches[:top_k]
