#!/usr/bin/env bash
# Step 2.6.1: compare the Python and Godot DCP1 readers on one synthetic
# test pack (D-016): record counts and body sha256 must agree.
# Prints PARITY OK on success. Needs Godot at ${GODOT:-tools/bin/godot};
# in the sandbox that binary cannot be downloaded, so the script stops
# with a PARITY BLOCKED line there and CI (which has Godot) runs it green.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
GODOT="${GODOT:-tools/bin/godot}"

python3 tools/make_test_pack.py --test-pack >/dev/null
eval "$(python3 - <<'PY'
import sys
sys.path.insert(0, "tools/pack")
import dcp1
header, records = dcp1.read_pack_with_header("out/packs/test/test_pack.dcp1")
counts = header["record_counts"]
print(f"PY_ROADS={counts['road']}")
print(f"PY_BUILDINGS={counts['building']}")
print(f"PY_SHA={header['body_sha256']}")
PY
)"

if [ ! -x "$GODOT" ]; then
  echo "PARITY BLOCKED: no Godot at $GODOT (python side: roads=$PY_ROADS buildings=$PY_BUILDINGS sha256=$PY_SHA)"
  exit 2
fi

LOG_FILE="$(mktemp)"
if ! GODOT="$GODOT" tools/shot.sh game/scenes/tests/ReaderTest.tscn out/preview/reader.png 5 >"$LOG_FILE" 2>&1; then
  echo "PARITY FAIL: shot.sh failed; output:"
  cat "$LOG_FILE"
  exit 1
fi
cat "$LOG_FILE"
GODOT_LINE="$(grep -E '^records=' "$LOG_FILE" | head -1 || true)"
GODOT_SHA="$(printf '%s' "$GODOT_LINE" | sed -n 's/.*body_sha256=\([0-9a-f]*\).*/\1/p')"
if ! grep -q '^PASS$' "$LOG_FILE"; then
  echo "PARITY FAIL: Godot reader did not print PASS"
  exit 1
fi
if [ "$GODOT_SHA" != "$PY_SHA" ]; then
  echo "PARITY FAIL: body sha256 python=$PY_SHA godot=$GODOT_SHA"
  exit 1
fi
echo "PARITY OK (roads=$PY_ROADS buildings=$PY_BUILDINGS body_sha256=$PY_SHA)"
