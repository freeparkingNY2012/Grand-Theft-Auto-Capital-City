#!/usr/bin/env bash
# Checks that the Python and the Godot DCP1 readers agree on one pack (2.6.1).
# Prints PARITY OK when they do. Needs Godot 4.4 at $GODOT (default tools/bin/godot).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export GODOT="${GODOT:-tools/bin/godot}"

echo "[1/3] build the fixture pack with the Python writer"
python3 tools/make_test_pack.py

echo "[2/3] python reader"
python3 - <<'PY'
import json
import sys
from pathlib import Path

sys.path.insert(0, "tools/pack")
import dcp1

pack = Path("out/packs/test/P_2_1.dcp")
expected = json.loads(Path("out/packs/test/expected.json").read_text())
got = dcp1.read_pack(pack)
assert got["header"]["body_sha256"] == expected["body_sha256"], "python: body sha256 differs"
for rtype, want in expected["record_counts"].items():
    have = len(got.get(rtype, []))
    assert have == want, f"python: {rtype} {have} != {want}"
print("python reader agrees with expected.json")
PY

echo "[3/3] godot reader"
if ! "$GODOT" --version 2>/dev/null | grep -q '^4\.4'; then
  echo "PARITY FAILED: no Godot 4.4 at $GODOT (set GODOT=/path/to/godot)" >&2
  exit 1
fi
"$GODOT" --headless --path game --script res://tests/dcp1_parity.gd -- \
  --pack="$ROOT/out/packs/test/P_2_1.dcp" \
  --expected="$ROOT/out/packs/test/expected.json" | tee /tmp/dcp1_parity.log

grep -q "PARITY OK" /tmp/dcp1_parity.log || { echo "PARITY FAILED: godot reader disagreed" >&2; exit 1; }
echo "PARITY OK"
