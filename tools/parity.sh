#!/usr/bin/env bash
# Step 2.6.1: the Python and Godot DCP1 readers agree on one test pack.
# Usage: tools/parity.sh   (needs GODOT, default tools/bin/godot)
# Writes out/packs/test/P_test.dcp1 with Python, reads it with Python and with
# the Godot test scene, and compares record counts and the body sha256.
# Prints PARITY OK only when both agree. Anything else exits non-zero.
set -euo pipefail
GODOT="${GODOT:-tools/bin/godot}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
PACK="$ROOT/out/packs/test/P_test.dcp1"
mkdir -p "$(dirname "$PACK")"

PY_LINE="$(python3 - "$PACK" <<'PY'
import sys
sys.path.insert(0, "tools/pack")
import dcp1
recs = {
    "road": [
        {"id": 1, "name": "Constitution Ave", "highway": "primary", "lanes": 4, "oneway": 1,
         "maxspeed_kmh": 40, "src": "osm", "points": [(323000.0, 4307000.0), (323100.5, 4307010.25)]},
        {"id": 2, "name": "", "highway": "residential", "lanes": 0, "oneway": 0,
         "maxspeed_kmh": 0, "src": "proc", "points": [(323300.0, 4307030.0)]},
    ],
    "building": [
        {"id": 42, "name": "Capitol", "building": "yes", "height_cm": 6000000, "levels": 3,
         "src": "osm", "points": [(325700.0, 4306400.0), (325800.0, 4306400.0), (325800.0, 4306500.0)]},
    ],
}
dcp1.write_pack(sys.argv[1], "P_test", recs)
import zlib, struct, json, hashlib
data = open(sys.argv[1], "rb").read()
hlen = struct.unpack_from("<I", data, 6)[0]
hdr = json.loads(data[10:10 + hlen])
print(f"PY counts road={hdr['counts']['road']} building={hdr['counts']['building']} sha={hdr['body_sha256']}")
PY
)"
echo "$PY_LINE"

GD_OUT="$("$GODOT" --headless --path game --scene res://scenes/tests/ReaderTest.tscn -- --pack="$PACK" 2>&1 || true)"
GD_LINE="$(printf '%s\n' "$GD_OUT" | grep '^READER_TEST' || true)"
echo "${GD_LINE:-GODOT no READER_TEST line}"
printf '%s\n' "$GD_OUT" | grep -E '^(PASS|FAIL)' || true

PY_COUNTS="$(echo "$PY_LINE" | sed -E 's/^PY counts (.*) sha=.*/\1/')"
PY_SHA="$(echo "$PY_LINE" | sed -E 's/.*sha=//')"
GD_COUNTS="$(echo "$GD_LINE" | sed -E 's/^READER_TEST counts (.*) sha=.*/\1/')"
GD_SHA="$(echo "$GD_LINE" | sed -E 's/.*sha=//')"

if [ -n "$GD_LINE" ] && [ "$PY_COUNTS" = "$GD_COUNTS" ] && [ "$PY_SHA" = "$GD_SHA" ]; then
  echo "PARITY OK"
else
  echo "PARITY FAILED: python [$PY_COUNTS $PY_SHA] godot [${GD_COUNTS:-none} ${GD_SHA:-none}]" >&2
  exit 1
fi
