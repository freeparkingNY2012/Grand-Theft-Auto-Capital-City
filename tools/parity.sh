#!/usr/bin/env bash
# Parity check (step 2.6.1): one test pack written by Python, read by both
# the Python reader and the Godot reader (via the ReaderTest scene).
# Compares record counts and the body sha256. Prints PARITY OK only when
# the Godot output shows PASS with the same body_sha256 the Python reader
# recorded in out/packs/test/expected.json.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
GODOT="${GODOT:-tools/bin/godot}"

python3 tools/pack/write_test_pack.py || { echo "PARITY FAIL: python fixture write failed"; exit 1; }
EXPECTED_SHA="$(python3 -c "import json; print(json.load(open('out/packs/test/expected.json'))['body_sha256'])")"
echo "python reader: body_sha256=${EXPECTED_SHA}"

if [ ! -x "$GODOT" ] && ! command -v "$GODOT" >/dev/null 2>&1; then
  echo "PARITY FAIL: no Godot at $GODOT (run tools/get_godot.sh; sandbox cannot download it)"
  exit 1
fi

LOG="$(mktemp)"
trap 'rm -f "$LOG"' EXIT
GODOT="$GODOT" tools/shot.sh game/scenes/tests/ReaderTest.tscn out/preview/reader.png 5 >"$LOG" 2>&1
cat "$LOG"
grep -q "^PASS:" "$LOG" || { echo "PARITY FAIL: Godot reader did not print PASS"; exit 1; }
grep -q "body_sha256=${EXPECTED_SHA}" "$LOG" || { echo "PARITY FAIL: Godot body_sha256 differs from python (${EXPECTED_SHA})"; exit 1; }
echo "PARITY OK"
