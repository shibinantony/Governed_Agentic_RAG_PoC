#!/usr/bin/env sh
set -eu

python -m governed_agentic_rag compare \
  --question "How does this PoC provide auditability and prevent unsupported answers?" \
  --pretty
