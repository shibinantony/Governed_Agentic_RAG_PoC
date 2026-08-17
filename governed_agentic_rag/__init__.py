"""Governed Agentic RAG educational proof of concept."""

from .agentic_rag import AgenticRAG
from .normal_rag import NormalRAG
from .retrieval import InMemoryVectorStore, load_documents
from .tracing import verify_trace

__all__ = [
    "AgenticRAG",
    "NormalRAG",
    "InMemoryVectorStore",
    "load_documents",
    "verify_trace",
]

__version__ = "1.0.0"
