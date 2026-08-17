from __future__ import annotations

import hashlib
import json
import math
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from .schemas import RetrievedDocument


SCHEMA_VERSION = "1.0"
APP_VERSION = "1.0.0"
POLICY_VERSION = "poc-governance-v1"
ZERO_HASH = "0" * 64
HASH_PATTERN = re.compile(r"^[0-9a-f]{64}$")
REQUIRED_EVENT_FIELDS = {
    "schema_version", "app_version", "policy_version", "timestamp_utc",
    "run_id", "sequence", "mode", "event_type", "node", "iteration",
    "objective_sha256", "query_sha256", "document_ids", "retrieval_scores",
    "decision", "reason_code", "citation_ids", "details",
    "previous_event_hash", "event_hash",
}
ALLOWED_EVENT_TYPES = {"run_started", "node_completed", "run_completed", "run_failed"}


class TraceError(RuntimeError):
    pass


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _canonical(value: Mapping[str, Any]) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def _strict_json_object(line: str) -> dict[str, Any]:
    def reject_constant(value: str) -> None:
        raise ValueError(f"Non-finite JSON constant: {value}")

    def reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    def finite_float(value: str) -> float:
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError("Non-finite JSON number")
        return parsed

    value = json.loads(
        line,
        parse_constant=reject_constant,
        parse_float=finite_float,
        object_pairs_hook=reject_duplicates,
    )
    if not isinstance(value, dict):
        raise ValueError("Trace event must be a JSON object")
    return value


def _valid_event_shape(event: Mapping[str, Any]) -> bool:
    if set(event) != REQUIRED_EVENT_FIELDS:
        return False
    if event.get("schema_version") != SCHEMA_VERSION:
        return False
    if not all(isinstance(event.get(field), str) for field in (
        "app_version", "policy_version", "run_id", "mode", "event_type",
        "node", "objective_sha256", "query_sha256", "decision", "reason_code",
        "previous_event_hash", "event_hash",
    )):
        return False
    try:
        uuid.UUID(str(event["run_id"]))
        timestamp = datetime.fromisoformat(str(event["timestamp_utc"]))
    except (ValueError, TypeError):
        return False
    if timestamp.utcoffset() != timezone.utc.utcoffset(timestamp):
        return False
    if event["mode"] not in {"normal", "agentic"}:
        return False
    if event["event_type"] not in ALLOWED_EVENT_TYPES:
        return False
    if type(event.get("sequence")) is not int or type(event.get("iteration")) is not int:
        return False
    if event["sequence"] < 1 or not 0 <= event["iteration"] <= 3:
        return False
    for field in ("objective_sha256", "query_sha256", "previous_event_hash", "event_hash"):
        if not HASH_PATTERN.fullmatch(str(event[field])):
            return False
    if not isinstance(event.get("document_ids"), list) or not all(
        isinstance(item, str) for item in event["document_ids"]
    ):
        return False
    if not isinstance(event.get("citation_ids"), list) or not all(
        isinstance(item, str) for item in event["citation_ids"]
    ):
        return False
    if not isinstance(event.get("retrieval_scores"), dict) or not all(
        isinstance(key, str)
        and type(value) in {int, float}
        and math.isfinite(value)
        for key, value in event["retrieval_scores"].items()
    ):
        return False
    return isinstance(event.get("details"), dict)


class TraceWriter:
    """Creates one exclusive, append-only, hash-chained JSONL file per run."""

    def __init__(self, log_dir: str | Path, run_id: str, mode: str, objective: str) -> None:
        try:
            uuid.UUID(run_id)
        except ValueError as exc:
            raise TraceError("run_id must be a UUID") from exc

        directory = Path(log_dir)
        directory.mkdir(parents=True, exist_ok=True)
        resolved_directory = directory.resolve()
        resolved_path = (resolved_directory / f"{run_id}.jsonl").resolve()
        if resolved_path.parent != resolved_directory:
            raise TraceError("Invalid trace path")

        self.path = directory / f"{run_id}.jsonl"
        self._handle = resolved_path.open("x", encoding="utf-8", newline="\n")
        self._run_id = run_id
        self._mode = mode
        self._objective_hash = sha256_text(objective)
        self._sequence = 0
        self._previous_hash = ZERO_HASH
        self._closed = False

    @property
    def final_hash(self) -> str:
        return self._previous_hash

    def append(
        self,
        *,
        event_type: str,
        node: str,
        iteration: int,
        query: str,
        documents: Sequence[RetrievedDocument] = (),
        decision: str = "",
        reason_code: str = "",
        citation_ids: Sequence[str] = (),
        details: Mapping[str, Any] | None = None,
    ) -> str:
        if self._closed:
            raise TraceError("Cannot append to a closed trace")

        self._sequence += 1
        event: dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "app_version": APP_VERSION,
            "policy_version": POLICY_VERSION,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "run_id": self._run_id,
            "sequence": self._sequence,
            "mode": self._mode,
            "event_type": event_type,
            "node": node,
            "iteration": iteration,
            "objective_sha256": self._objective_hash,
            "query_sha256": sha256_text(query),
            "document_ids": [item.document_id for item in documents],
            "retrieval_scores": {
                item.document_id: round(item.score, 6) for item in documents
            },
            "decision": decision,
            "reason_code": reason_code,
            "citation_ids": list(citation_ids),
            "details": dict(details or {}),
            "previous_event_hash": self._previous_hash,
        }
        event_hash = sha256_text(_canonical(event))
        event["event_hash"] = event_hash

        try:
            self._handle.write(_canonical(event) + "\n")
            self._handle.flush()
            os.fsync(self._handle.fileno())
        except OSError as exc:
            raise TraceError("Failed to durably write governance trace") from exc

        self._previous_hash = event_hash
        return event_hash

    def close(self) -> None:
        if not self._closed:
            self._handle.close()
            self._closed = True

    def __enter__(self) -> "TraceWriter":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()


def verify_trace(path: str | Path) -> dict[str, Any]:
    trace_path = Path(path)
    try:
        lines = trace_path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return {"valid": False, "reason": "TRACE_UNREADABLE", "events": 0}

    if not lines:
        return {"valid": False, "reason": "TRACE_EMPTY", "events": 0}
    if any(not line.strip() for line in lines):
        return {"valid": False, "reason": "BLANK_EVENT", "events": 0}

    expected_previous = ZERO_HASH
    run_id: str | None = None
    mode: str | None = None
    objective_hash: str | None = None
    terminal_seen = False

    for index, line in enumerate(lines, start=1):
        try:
            event = _strict_json_object(line)
        except (json.JSONDecodeError, ValueError, TypeError, OverflowError, RecursionError):
            return {"valid": False, "reason": "MALFORMED_EVENT", "events": index - 1}
        try:
            valid_shape = _valid_event_shape(event)
        except (ValueError, TypeError, OverflowError, UnicodeError, RecursionError):
            return {"valid": False, "reason": "MALFORMED_EVENT", "events": index - 1}
        if not valid_shape:
            return {"valid": False, "reason": "SCHEMA_MISMATCH", "events": index - 1}

        event_hash = event["event_hash"]
        hash_input = dict(event)
        hash_input.pop("event_hash")

        if event.get("sequence") != index:
            return {"valid": False, "reason": "SEQUENCE_MISMATCH", "events": index - 1}
        if event.get("previous_event_hash") != expected_previous:
            return {"valid": False, "reason": "CHAIN_MISMATCH", "events": index - 1}
        try:
            computed_hash = sha256_text(_canonical(hash_input))
        except (ValueError, TypeError, OverflowError, UnicodeError, RecursionError):
            return {"valid": False, "reason": "MALFORMED_EVENT", "events": index - 1}
        if computed_hash != event_hash:
            return {"valid": False, "reason": "HASH_MISMATCH", "events": index - 1}
        if run_id is None:
            run_id = event["run_id"]
            mode = event["mode"]
            objective_hash = event["objective_sha256"]
        elif event.get("run_id") != run_id:
            return {"valid": False, "reason": "RUN_ID_MISMATCH", "events": index - 1}
        if event["mode"] != mode:
            return {"valid": False, "reason": "MODE_MISMATCH", "events": index - 1}
        if event["objective_sha256"] != objective_hash:
            return {"valid": False, "reason": "OBJECTIVE_MISMATCH", "events": index - 1}
        if terminal_seen:
            return {"valid": False, "reason": "EVENT_AFTER_TERMINAL", "events": index - 1}
        terminal_seen = event.get("event_type") in {"run_completed", "run_failed"}
        expected_previous = event_hash

    first = _strict_json_object(lines[0])
    if first.get("event_type") != "run_started":
        return {"valid": False, "reason": "START_EVENT_MISSING", "events": len(lines)}
    if not terminal_seen:
        return {"valid": False, "reason": "TERMINAL_EVENT_MISSING", "events": len(lines)}
    return {
        "valid": True,
        "reason": "TRACE_VERIFIED",
        "events": len(lines),
        "run_id": run_id,
        "final_event_hash": expected_previous,
    }
