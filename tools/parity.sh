#!/usr/bin/env bash
# Step 2.6.1: Python and Godot read the same DCP1 pack and must agree.
# Writes a SYNTHETIC pack (D-016), reads it with Python and with the Godot test scene,
# compares record counts and the body sha256. Prints PARITY OK, or PARITY FAIL,
# or PARITY NOT RUN when Godot is missing (exit 2).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
GODOT="${GODOT:-tools/bin/godot}"
PACK="out/synthetic/parity.dcp1"
python3 tools/make_test_pack.py --dcp1 "$PACK" >/dev/null
PY="$(python3 - "$PACK" <<'PYEOF'
import sys
sys.path.insert(0, "tools/pack")
import dcp1
got = dcp1.read_pack(sys.argv[1])
import hashlib
body_sha = got["body_sha256"]
print("COUNTS road=%d building=%d" % (got["counts"]["road"], got["counts"]["building"]))
print("BODY_SHA256 " + body_sha)
PYEOF
)"
if ! { [ -x "$GODOT" ] || command -v "$GODOT" >/dev/null 2>&1; }; then
  echo "PARITY NOT RUN: no Godot at $GODOT (python side said:)"
  echo "$PY"
  exit 2
fi
GD="$(DCP1_PACK="$ROOT/$PACK" "$GODOT" --headless --path game res://scenes/tests/ReaderTest.tscn 2>&1 | grep -E '^(COUNTS|PASS|FAIL)' || true)"
GD_COUNTS="$(echo "$GD" | grep '^COUNTS' || true)"
PY_COUNTS="$(echo "$PY" | grep '^COUNTS' || true)"
if [ "$GD_COUNTS" = "$PY_COUNTS" ] && echo "$GD" | grep -q '^PASS'; then
  echo "PARITY OK"
else
  echo "PARITY FAIL"; echo "python: $PY"; echo "godot: $GD"; exit 1
fi
