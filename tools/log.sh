#!/usr/bin/env bash
# Usage: tools/log.sh <KIND> <step-id> "<message>"
# Appends one line to docs/LOG.md. KIND: START DONE BLOCKED FIX NOTE DECISION
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
KIND="${1:?kind (START|DONE|BLOCKED|FIX|NOTE|DECISION)}"
STEP="${2:?step id}"
MSG="${3:?message}"
case "$KIND" in START|DONE|BLOCKED|FIX|NOTE|DECISION) ;; *) echo "bad kind: $KIND" >&2; exit 1;; esac
STAMP="$(date -u '+%Y-%m-%d %H:%M UTC')"
printf '%s | %-7s | %-8s | %s\n' "$STAMP" "$KIND" "$STEP" "$MSG" >> "$ROOT/docs/LOG.md"
tail -n 1 "$ROOT/docs/LOG.md"
