#!/usr/bin/env bash
# Step 2.6.1: do the Python reader and the Godot reader agree about one pack?
#
# Writes a test pack with Python, asks both readers for the same two facts — the
# record counts and the sha256 of the uncompressed body — and compares them.
# The body hash is the honest comparison: two zlib builds may compress the same
# body to different bytes, so comparing files would fail for a reason that is not
# a bug.
#
# Needs Godot (tools/get_godot.sh) and xvfb-run. Prints PARITY OK, or says which
# side disagreed.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export GODOT="${GODOT:-tools/bin/godot}"

echo "[1/4] write the test pack with Python"
python3 tools/pack/make_test_pack.py --out out/packs/test

echo "[2/4] read it with the Python reader"
PY_LINE="$(python3 - <<'PY'
import sys
sys.path.insert(0, 'tools/pack')
import dcp1
pack = dcp1.read_pack('out/packs/test/P_0_0.dcp1')
counts = {kind: len(rows) for kind, rows in pack['records'].items()}
print("READER counts building=%d road=%d body_sha=%s" % (
    counts.get('building', 0), counts.get('road', 0),
    dcp1.body_sha256('out/packs/test/P_0_0.dcp1')))
PY
)"
echo "    python: $PY_LINE"

echo "[3/4] read it with the Godot reader"
if [ ! -x "$GODOT" ] && ! command -v "$GODOT" >/dev/null 2>&1; then
  echo "PARITY BLOCKED: no Godot at $GODOT (run tools/get_godot.sh; in the Arena sandbox that download is blocked)"
  exit 3
fi
if ! command -v xvfb-run >/dev/null 2>&1; then
  echo "PARITY BLOCKED: no xvfb-run, so the Godot scene cannot open a window"
  exit 3
fi
OUT="$(GODOT="$GODOT" tools/shot.sh game/scenes/tests/ReaderTest.tscn out/preview/reader.png 5 2>&1 || true)"
echo "$OUT" | sed 's/^/    godot: /'
GODOT_LINE="$(printf '%s\n' "$OUT" | grep -m1 '^READER counts ' || true)"
if [ -z "$GODOT_LINE" ]; then
  echo "PARITY FAILED: the Godot scene printed no READER line"
  exit 1
fi

echo "[4/4] compare"
normalise() { printf '%s' "$1" | tr -s ' '; }
if [ "$(normalise "$PY_LINE")" = "$(normalise "$GODOT_LINE")" ]; then
  echo "PARITY OK: $(normalise "$PY_LINE")"
  exit 0
fi
echo "PARITY FAILED:"
echo "  python: $PY_LINE"
echo "  godot : $GODOT_LINE"
exit 1
