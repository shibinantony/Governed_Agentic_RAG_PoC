# Synthetic examples

These files were generated from the public synthetic corpus in
[`data/sample_documents.jsonl`](../data/sample_documents.jsonl). They contain
no private prompts, production documents, credentials, or employer material.

- [`normal-output.json`](normal-output.json) shows the one-pass baseline
  abstaining after weak retrieval.
- [`agentic-output.json`](agentic-output.json) shows query rewriting, a second
  retrieval, approved evidence, and cited generation.
- [`traces/`](traces/) contains the corresponding hash-chained JSONL traces.

The traces contain hashes, document identifiers, scores, decisions, and reason
codes. They deliberately omit raw questions, document text, and generated
answers.
