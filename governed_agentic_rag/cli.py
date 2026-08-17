from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Sequence

from .agentic_rag import AgenticRAG
from .normal_rag import NormalRAG
from .retrieval import CLASSIFICATION_RANK, InMemoryVectorStore, load_documents
from .tracing import verify_trace


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DOCUMENTS = PROJECT_ROOT / "data" / "sample_documents.jsonl"


def _add_runtime_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--question", required=True)
    parser.add_argument("--documents", type=Path, default=DEFAULT_DOCUMENTS)
    parser.add_argument("--log-dir", type=Path, default=Path(os.getenv("RAG_LOG_DIR", "logs")))
    parser.add_argument("--tenant-id", default=os.getenv("RAG_TENANT_ID", "demo"))
    parser.add_argument("--group", action="append", default=[])
    parser.add_argument(
        "--clearance",
        choices=sorted(CLASSIFICATION_RANK),
        default=os.getenv("RAG_CLEARANCE", "internal"),
    )
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--pretty", action="store_true")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Governed Agentic RAG PoC")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run normal or Agentic RAG")
    _add_runtime_arguments(run_parser)
    run_parser.add_argument("--mode", choices=["normal", "agentic"], default="agentic")

    compare_parser = subparsers.add_parser("compare", help="Run both modes")
    _add_runtime_arguments(compare_parser)

    verify_parser = subparsers.add_parser("verify-trace", help="Verify a JSONL trace")
    verify_parser.add_argument("trace_file", type=Path)
    verify_parser.add_argument("--pretty", action="store_true")
    return parser


def _runner(args: argparse.Namespace, mode: str):
    store = InMemoryVectorStore(load_documents(args.documents))
    common = {
        "top_k": args.top_k,
        "tenant_id": args.tenant_id,
        "groups": frozenset(args.group),
        "clearance": args.clearance,
        "log_dir": args.log_dir,
    }
    return AgenticRAG(store, **common) if mode == "agentic" else NormalRAG(store, **common)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "verify-trace":
            output = verify_trace(args.trace_file)
            print(json.dumps(output, indent=2 if args.pretty else None))
            return 0 if output["valid"] else 1

        if not 1 <= args.top_k <= 20:
            parser.error("--top-k must be between 1 and 20")

        if args.command == "run":
            output: object = _runner(args, args.mode).run(args.question).to_dict()
        else:
            output = {
                "normal_rag": _runner(args, "normal").run(args.question).to_dict(),
                "agentic_rag": _runner(args, "agentic").run(args.question).to_dict(),
            }
        print(json.dumps(output, indent=2 if args.pretty else None, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({
            "error": exc.__class__.__name__,
            "message": str(exc),
        }), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
