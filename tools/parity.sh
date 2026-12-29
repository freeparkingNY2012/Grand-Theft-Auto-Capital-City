#!/usr/bin/env bash
# Compare the Python reader and the Godot reader on one test pack.
# Prints "PARITY OK" only when both agree on record counts and on the
# sha256 of the body. The Godot half needs a Godot binary (GODOT env or
# tools/bin/godot); without one it prints PARITY BLOCKED and exits 3.
# The fixture pack is synthetic (docs/DECISIONS.md D-016); it is not pilot data.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
GODOT="${GODOT:-tools/bin/godot}"
OUT_DIR="out/packs/test"
FIXTURE="$OUT_DIR/P_0_0.dcp"
mkdir -p "$OUT_DIR"

echo "[1/4] build test pack with Python (synthetic, D-016)"
python3 - <<'EOF'
import sys
sys.path.insert(0, 'tools/pack')
import dcp1
records = {
    "roads": [
        {"id": 1, "src": "OSM", "highway": "primary", "name": "Pennsylvania Avenue",
         "lanes": 4, "oneway": "no", "maxspeed": 25,
         "geom": [[-77.0502345, 38.8899541], [-77.0400100, 38.8900100]]},
        {"id": 2, "src": "OSM", "highway": "secondary", "name": "Constitution Avenue",
         "lanes": 2, "oneway": "no", "maxspeed": 35,
         "geom": [[-77.0521000, 38.8930000], [-77.0411000, 38.8935000]]},
    ],
    "buildings": [
        {"id": 11, "src": "TIGER", "building": "government", "name": "Fixture Hall",
         "height": 24, "levels": 7,
         "geom": [[-77.0200000, 38.8870000], [-77.0190000, 38.8870000], [-77.0190000, 38.8880000]]},
    ],
}
dcp1.write_pack('out/packs/test/P_0_0.dcp', 'P_0_0', records)
print('fixture written: out/packs/test/P_0_0.dcp')
EOF
EXPECTED_SHA="$(python3 -c "import sys; sys.path.insert(0, 'tools/pack'); import dcp1; print(dcp1.body_sha256('out/packs/test/P_0_0.dcp'))")"
echo "    sha256(body) = $EXPECTED_SHA"

echo "[2/4] Python reads it back"
python3 - <<'EOF'
import sys
sys.path.insert(0, 'tools/pack')
import dcp1
header, records = dcp1.read_pack('out/packs/test/P_0_0.dcp')
roads, buildings = len(records['roads']), len(records['buildings'])
print(f"    python roads={roads} buildings={buildings}")
assert (roads, buildings) == (2, 1), 'python read back wrong counts'
print("    python read OK")
EOF

echo "[3/4] Godot reads it back"
if [ ! -x "$GODOT" ] && ! command -v "$GODOT" >/dev/null 2>&1; then
  echo "PARITY BLOCKED: no Godot at $GODOT (set GODOT=/path/to/godot); Python half passed, Godot half not run"
  exit 3
fi
GODOT_LOG="$(xvfb-run -a -s "-screen 0 1280x720x24" "$GODOT" --path game --headless --scene res://scenes/tests/ReaderTest.tscn -- --frames=5 2>&1 || true)"
echo "$GODOT_LOG" | grep -E 'PASS|FAIL|sha256=|screenshot' || true

echo "[4/4] compare"
echo "$GODOT_LOG" | grep -q "sha256=$EXPECTED_SHA" || { echo "PARITY FAIL: Godot sha256 of body did not match Python ($EXPECTED_SHA)"; exit 2; }
echo "$GODOT_LOG" | grep -q "PASS roads=2 buildings=1" || { echo "PARITY FAIL: Godot scene did not print PASS roads=2 buildings=1"; exit 2; }
echo "PARITY OK"
