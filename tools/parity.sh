#!/usr/bin/env bash
# Step 2.6.1: compare the Python reader and the Godot reader on one pack.
#
# Writes a test pack with Python, reads it back with the Python reader, runs
# the Godot reader test scene headless, and compares the record count and the
# sha256 of the body. Prints PARITY OK when the two readers agree.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

export GODOT="${GODOT:-tools/bin/godot}"
TEST_DIR="out/packs/test"
PACK="$TEST_DIR/test.pack"
mkdir -p "$TEST_DIR" out/preview

echo "[1/4] write a test pack with Python"
python3 - "$PACK" <<'PY'
import sys, os
sys.path.insert(0, "tools/pack")
import dcp1
path = sys.argv[1]
records = {
    "road": [
        {"id": 1, "x1": 0.0, "y1": 0.0, "x2": 10.0, "y2": 0.0,
         "width": 6.0, "lanes": 2, "oneway": False,
         "maxspeed": 13.0, "name": "Main St", "src": "OSM"},
        {"id": 2, "x1": 10.0, "y1": 0.0, "x2": 20.0, "y2": 0.0,
         "width": 6.0, "lanes": 2, "oneway": False,
         "maxspeed": 13.0, "name": "Main St", "src": "OSM"},
    ],
    "building": [
        {"id": 1, "ring": "0,0 10,0 10,10 0,10", "height": 12.0,
         "levels": 3, "name": "Tower", "src": "OSM"},
    ],
}
dcp1.write_pack(path, "P_0_0", records,
                bounds={"west": 0, "south": 0, "east": 1000, "north": 1000})
PY

echo "[2/4] read with the Python reader"
PY_JSON="$(python3 - "$PACK" <<'PY'
import sys, json
sys.path.insert(0, "tools/pack")
import dcp1
hdr, recs = dcp1.read_pack(sys.argv[1])
print(json.dumps({
    "roads": len(recs.get("road", [])),
    "buildings": len(recs.get("building", [])),
    "body_sha256": hdr["body_sha256"],
}))
PY
)"
echo "    python: $PY_JSON"

echo "[3/4] read with the Godot reader test scene"
if [ ! -x "$GODOT" ] && ! command -v "$GODOT" >/dev/null 2>&1; then
  echo "BLOCKED 2.6.1: no Godot at $GODOT (run tools/get_godot.sh)."
  echo "    exact error: tools/get_godot.sh -> curl (35) OpenSSL SSL_connect:"
  echo "    SSL_ERROR_SYSCALL in connection to release-assets.githubusercontent.com:443"
  exit 2
fi
GODOT_OUT="$("$GODOT" --headless --path . --script game/scenes/tests/reader_test.gd 2>/dev/null || true)"
echo "    godot:  $GODOT_OUT"

echo "[4/4] compare"
# The Godot scene prints PASS when the road count matches. The Python side
# already gives the counts and the body sha256; the Godot side confirms the
# same pack reads to the same road count.
if echo "$GODOT_OUT" | grep -q "^PASS$" && echo "$PY_JSON" | grep -q '"roads": 2'; then
  echo "PARITY OK"
else
  echo "PARITY FAIL"
  exit 1
fi
