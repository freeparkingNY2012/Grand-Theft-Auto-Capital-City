#!/usr/bin/env bash
# DCP1 parity check (step 2.6.1). Writes one test pack with Python, reads it
# with the Python reader and with the Godot reader, and compares record counts
# and the sha256 of the body. Prints PARITY OK if they agree.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export GODOT="${GODOT:-tools/bin/godot}"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
PACK="$TMP/parity.dcp1"

# 1. Write one test pack with Python and get the expected count + body sha256.
EXPECTED="$(python3 - "$PACK" <<'PY'
import sys, os
sys.path.insert(0, os.path.join(os.getcwd(), "tools", "pack"))
import dcp1
records = [
    {"id": 1, "highway": "primary", "name": "Main St", "lanes": 2,
     "oneway": 0, "maxspeed": 50, "points": [(100, 200), (150, 210)]},
    {"id": 2, "highway": "residential", "name": "Side Rd", "lanes": 1,
     "oneway": 1, "maxspeed": 25, "points": [(300, 400), (350, 410)]},
]
dcp1.write_pack(sys.argv[1], "P_0_0", records)
import struct, json, zlib, hashlib
with open(sys.argv[1], "rb") as fh:
    data = fh.read()
header_len = struct.unpack("<I", data[5:9])[0]
body = data[9 + header_len:]
print("%d %s" % (len(records), hashlib.sha256(body).hexdigest()))
PY
)"
PY_COUNT="${EXPECTED%% *}"
PY_SHA="${EXPECTED##* }"

# 2. Read the same pack with the Godot reader.
GODOT_OUT="$("$GODOT" --headless game/world/streaming/parity_check.gd "$PACK" 2>/dev/null | grep '^count=')"
GODOT_COUNT="${GODOT_OUT#count=}"
GODOT_SHA="${GODOT_OUT##* }"
GODOT_SHA="${GODOT_SHA#sha256=}"

# 3. Compare.
if [ "$PY_COUNT" = "$GODOT_COUNT" ] && [ "$PY_SHA" = "$GODOT_SHA" ]; then
  echo "PARITY OK (count=$PY_COUNT, sha256=$PY_SHA)"
  exit 0
fi
echo "PARITY FAIL: python count=$PY_COUNT sha256=$PY_SHA | godot count=$GODOT_COUNT sha256=$GODOT_SHA"
exit 1
