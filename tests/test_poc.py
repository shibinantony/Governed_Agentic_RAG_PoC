from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from governed_agentic_rag.agentic_rag import AgenticRAG
from governed_agentic_rag.models import DeterministicDemoModel
from governed_agentic_rag.normal_rag import NormalRAG
from governed_agentic_rag.retrieval import InMemoryVectorStore, load_documents
from governed_agentic_rag.schemas import GradeResult
from governed_agentic_rag.tracing import ZERO_HASH, verify_trace


ROOT = Path(__file__).resolve().parents[1]
DOCUMENTS = ROOT / "data" / "sample_documents.jsonl"


def read_events(path: str | Path) -> list[dict[str, object]]:
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line
    ]


def rewrite_hash_chain(events: list[dict[str, object]], path: Path) -> None:
    previous_hash = ZERO_HASH
    lines: list[str] = []
    for event in events:
        event["previous_event_hash"] = previous_hash
        event.pop("event_hash", None)
        canonical = json.dumps(
            event,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        event_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        event["event_hash"] = event_hash
        lines.append(json.dumps(
            event,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ))
        previous_hash = event_hash
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class UnsupportedClaimModel(DeterministicDemoModel):
    model_id = "unsupported-claim-test"

    def generate(self, objective, documents):
        del objective
        return (
            f"The approved document proves that the Moon is made of cheese "
            f"[{documents[0].document_id}].",
            (documents[0].document_id,),
        )


class RawReasonModel(DeterministicDemoModel):
    model_id = "raw-reason-test"

    def grade(self, objective, documents):
        valid = super().grade(objective, documents)
        return GradeResult(
            sufficient=valid.sufficient,
            relevant_document_ids=valid.relevant_document_ids,
            reason_code=objective,
            coverage=valid.coverage,
        )


class GovernedAgenticRAGTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.log_dir = Path(self.temporary_directory.name)
        self.store = InMemoryVectorStore(load_documents(DOCUMENTS))

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_normal_rag_is_single_pass_without_grade_or_rewrite(self) -> None:
        result = NormalRAG(self.store, log_dir=self.log_dir).run(
            "What does normal RAG do?"
        )
        events = read_events(result.trace_file)
        nodes = [event["node"] for event in events]

        self.assertEqual(result.retrieval_attempts, 1)
        self.assertEqual(result.query_rewrites, 0)
        self.assertNotIn("grade_documents", nodes)
        self.assertNotIn("rewrite_query", nodes)
        self.assertTrue(verify_trace(result.trace_file)["valid"])

    def test_agentic_rag_rewrites_weak_query_and_answers(self) -> None:
        question = "How does this PoC provide auditability and prevent unsupported answers?"
        result = AgenticRAG(self.store, log_dir=self.log_dir).run(question)
        events = read_events(result.trace_file)
        nodes = [event["node"] for event in events]

        self.assertEqual(result.status, "answered")
        self.assertGreaterEqual(result.retrieval_attempts, 2)
        self.assertIn("rewrite_query", nodes)
        self.assertTrue(result.citations)
        self.assertTrue(verify_trace(result.trace_file)["valid"])

    def test_agentic_rag_can_answer_on_first_retrieval(self) -> None:
        result = AgenticRAG(self.store, log_dir=self.log_dir).run(
            "Agentic RAG evaluates retrieved evidence"
        )
        self.assertEqual(result.status, "answered")
        self.assertEqual(result.retrieval_attempts, 1)
        self.assertEqual(result.query_rewrites, 0)

    def test_agentic_rag_abstains_after_exactly_three_attempts(self) -> None:
        result = AgenticRAG(self.store, log_dir=self.log_dir).run(
            "What is the lunar payroll tax formula for Mars?"
        )
        events = read_events(result.trace_file)
        retrievals = [
            event for event in events if event["node"] == "retrieve_context"
        ]

        self.assertEqual(result.status, "abstained")
        self.assertEqual(result.retrieval_attempts, 3)
        self.assertEqual(len(retrievals), 3)
        self.assertEqual(result.query_rewrites, 2)
        self.assertEqual(result.termination_reason, "MAX_ATTEMPTS_WITHOUT_EVIDENCE")

    def test_access_filter_runs_before_similarity_results_are_returned(self) -> None:
        results = self.store.search(
            "restricted acquisition secret lighthouse",
            top_k=10,
            tenant_id="demo",
            groups=frozenset(),
            clearance="internal",
        )
        self.assertNotIn("restricted-001", {item.document_id for item in results})

    def test_loader_rejects_malformed_access_metadata(self) -> None:
        path = self.log_dir / "malformed.jsonl"
        path.write_text(json.dumps({
            "document_id": "bad-001",
            "source_id": "bad-source",
            "text": "Malformed metadata fixture",
            "tenant_id": "demo",
            "classification": "internal",
            "allowed_groups": "*",
        }) + "\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            load_documents(path)

    def test_trace_does_not_store_raw_question_or_document_text(self) -> None:
        question = "UNIQUE-SENSITIVE-QUESTION-7429"
        result = AgenticRAG(self.store, log_dir=self.log_dir).run(question)
        trace_text = Path(result.trace_file).read_text(encoding="utf-8")

        self.assertNotIn(question, trace_text)
        self.assertNotIn("Restricted acquisition secret", trace_text)
        expected_hash = hashlib.sha256(question.encode("utf-8")).hexdigest()
        self.assertIn(expected_hash, trace_text)

    def test_untrusted_adapter_reason_cannot_leak_the_objective(self) -> None:
        objective = "RAW-SECRET-OBJECTIVE-9912 normal RAG linear pipeline"
        result = AgenticRAG(
            self.store,
            model=RawReasonModel(),
            log_dir=self.log_dir,
        ).run(objective)
        trace_text = Path(result.trace_file).read_text(encoding="utf-8")
        self.assertNotIn(objective, trace_text)
        self.assertIn("GRADER_FAILED_CLOSED", trace_text)

    def test_each_output_has_a_separate_trace(self) -> None:
        runner = AgenticRAG(self.store, log_dir=self.log_dir)
        first = runner.run("What does normal RAG do?")
        second = runner.run("What does Agentic RAG do?")

        self.assertNotEqual(first.run_id, second.run_id)
        self.assertNotEqual(first.trace_file, second.trace_file)
        self.assertTrue(Path(first.trace_file).exists())
        self.assertTrue(Path(second.trace_file).exists())

    def test_trace_verifier_detects_tampering(self) -> None:
        result = AgenticRAG(self.store, log_dir=self.log_dir).run(
            "What does Agentic RAG do?"
        )
        path = Path(result.trace_file)
        lines = path.read_text(encoding="utf-8").splitlines()
        event = json.loads(lines[1])
        event["decision"] = "tampered"
        lines[1] = json.dumps(event, sort_keys=True, separators=(",", ":"))
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        verification = verify_trace(path)
        self.assertFalse(verification["valid"])
        self.assertEqual(verification["reason"], "HASH_MISMATCH")

    def test_trace_verifier_rejects_rehashed_unknown_schema(self) -> None:
        result = AgenticRAG(self.store, log_dir=self.log_dir).run(
            "What does Agentic RAG do?"
        )
        path = Path(result.trace_file)
        events = read_events(path)
        for event in events:
            event["schema_version"] = "999.0"
        rewrite_hash_chain(events, path)

        verification = verify_trace(path)
        self.assertFalse(verification["valid"])
        self.assertEqual(verification["reason"], "SCHEMA_MISMATCH")

    def test_trace_verifier_rejects_missing_run_id_and_non_finite_json(self) -> None:
        first = AgenticRAG(self.store, log_dir=self.log_dir).run(
            "What does Agentic RAG do?"
        )
        first_path = Path(first.trace_file)
        first_events = read_events(first_path)
        for event in first_events:
            event.pop("run_id")
        rewrite_hash_chain(first_events, first_path)
        self.assertFalse(verify_trace(first_path)["valid"])

        second = AgenticRAG(self.store, log_dir=self.log_dir).run(
            "What does normal RAG do?"
        )
        second_path = Path(second.trace_file)
        lines = second_path.read_text(encoding="utf-8").splitlines()
        event = json.loads(lines[0])
        event["details"]["invalid_number"] = float("nan")
        lines[0] = json.dumps(event, sort_keys=True, separators=(",", ":"))
        second_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        verification = verify_trace(second_path)
        self.assertFalse(verification["valid"])
        self.assertEqual(verification["reason"], "MALFORMED_EVENT")

    def test_trace_verifier_rejects_overflowing_exponent_without_raising(self) -> None:
        result = AgenticRAG(self.store, log_dir=self.log_dir).run(
            "What does Agentic RAG do?"
        )
        path = Path(result.trace_file)
        lines = path.read_text(encoding="utf-8").splitlines()
        event = json.loads(lines[0])
        event["details"]["overflow"] = "OVERFLOW_PLACEHOLDER"
        lines[0] = json.dumps(event, sort_keys=True, separators=(",", ":")).replace(
            '"OVERFLOW_PLACEHOLDER"',
            "1e999",
        )
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        verification = verify_trace(path)
        self.assertFalse(verification["valid"])
        self.assertEqual(verification["reason"], "MALFORMED_EVENT")

    def test_trace_verifier_rejects_invalid_unicode_without_raising(self) -> None:
        result = AgenticRAG(self.store, log_dir=self.log_dir).run(
            "What does Agentic RAG do?"
        )
        path = Path(result.trace_file)
        lines = path.read_text(encoding="utf-8").splitlines()
        event = json.loads(lines[0])
        event["details"]["invalid_unicode"] = "UNICODE_PLACEHOLDER"
        lines[0] = json.dumps(event, sort_keys=True, separators=(",", ":")).replace(
            '"UNICODE_PLACEHOLDER"',
            '"\\ud800"',
        )
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        verification = verify_trace(path)
        self.assertFalse(verification["valid"])
        self.assertEqual(verification["reason"], "MALFORMED_EVENT")

    def test_citation_to_approved_document_must_support_the_claim(self) -> None:
        result = AgenticRAG(
            self.store,
            model=UnsupportedClaimModel(),
            log_dir=self.log_dir,
        ).run("normal RAG linear pipeline")
        self.assertEqual(result.status, "abstained")
        self.assertEqual(result.termination_reason, "GENERATION_FAILED_CLOSED")
        self.assertEqual(result.citations, ())

    def test_prompt_injection_document_is_only_treated_as_evidence(self) -> None:
        result = AgenticRAG(self.store, log_dir=self.log_dir).run(
            "How are instructions embedded in retrieved documents controlled?"
        )
        self.assertNotIn("restricted-001", result.citations)
        self.assertTrue(verify_trace(result.trace_file)["valid"])


if __name__ == "__main__":
    unittest.main()
