#!/usr/bin/env bash
# Ghost AI — TruffleHog integration runner
# Invoked by ghost_agent.py via the trufflehog tool adapter.
# Usage: ./ghost_runner.sh <path_or_git_url> [output_file]
set -euo pipefail

TARGET="${1:-.}"
OUTPUT="${2:-/tmp/trufflehog_ghost.jsonl}"

echo "[Ghost AI / TruffleHog] Scanning: ${TARGET}"
trufflehog filesystem "${TARGET}" \
  --json \
  --no-update \
  2>/dev/null | tee "${OUTPUT}"

COUNT=$(wc -l < "${OUTPUT}" | tr -d ' ')
echo "[Ghost AI / TruffleHog] Complete — ${COUNT} findings written to ${OUTPUT}"
