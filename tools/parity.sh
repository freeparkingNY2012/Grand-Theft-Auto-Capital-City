#!/usr/bin/env bash
# Step 2.6.1: the Python and Godot DCP1 readers agree on one test pack.
# Writes a fixed test pack with Python, reads it with Python, then with Godot
# (headless), and compares the record count and the body sha256.
# NOT RUN in the sandbox (no Godot). Needs GODOT=/path/to/godot.
set -euo pipefail
cd "$(dirname "$0")/.."
GODOT="${GODOT:-tools/bin/godot}"
PACK="$PWD/out/packs/test/P_0_0.dcp1"
mkdir -p "$(dirname "$PACK")"
python3 - "$PACK" <<'PY'
import sys
sys.path.insert(0, "tools/pack")
import dcp1
recs = [
    {"type": "road", "id": 1, "highway": "primary", "name": "Test Road", "lanes": 4, "oneway": 0,
     "maxspeed": 40, "src": "test", "pts": [(-77.05, 38.89), (-77.04, 38.89)]},
    {"type": "road", "id": 2, "highway": "residential", "name": "", "lanes": None, "oneway": 1,
     "maxspeed": None, "src": "test", "pts": [(-77.03, 38.891), (-77.02, 38.892)]},
    {"type": "building", "id": 9, "name": "Test", "height_m": 12.5, "levels": None, "src": "test",
     "pts": [(-77.01, 38.89), (-77.009, 38.89), (-77.009, 38.891)]},
]
dcp1.write_pack(sys.argv[1], "P_0_0", recs)
got = dcp1.read_pack(sys.argv[1])
print("PY_COUNT", len(got["records"]))
print("PY_SHA", got["header"]["body_sha256"])
PY
PY_OUT="$(python3 -c "import sys;sys.path.insert(0,'tools/pack');import dcp1;g=dcp1.read_pack('$PACK');print('PY_COUNT',len(g['records']));print('PY_SHA',g['header']['body_sha256'])")"
GD_OUT="$("$GODOT" --headless --path game -- --pack="$PACK" --expect=3 2>&1 || true)"
echo "$GD_OUT" | grep -E "records:|PASS|FAIL" || true
GD_SHA="$(echo "$GD_OUT" | sed -n 's/.*body_sha256: \([0-9a-f]*\).*/\1/p')"
GD_COUNT="$(echo "$GD_OUT" | sed -n 's/^records: \([0-9]*\).*/\1/p')"
PY_SHA="$(echo "$PY_OUT" | sed -n 's/^PY_SHA //p')"
PY_COUNT="$(echo "$PY_OUT" | sed -n 's/^PY_COUNT //p')"
if [ "$PY_COUNT" = "$GD_COUNT" ] && [ -n "$PY_SHA" ] && [ "$PY_SHA" = "$GD_SHA" ]; then
  echo "PARITY OK"
else
  echo "PARITY FAIL: python count=$PY_COUNT sha=$PY_SHA; godot count=$GD_COUNT sha=$GD_SHA"
  exit 1
fi
