#!/usr/bin/env python3
"""Write the shared DCP1 test fixture pack for steps 2.5.2 and 2.6.1.

Writes out/packs/test/P_0_0.dcp (3 roads, 2 buildings) with bounds null,
then reads it back with the Python reader and writes
out/packs/test/expected.json holding pack_id, record_counts and
body_sha256, which tools/parity.sh compares against the Godot reader.

Run: python3 tools/pack/write_test_pack.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402

RECORDS = {
    "road": [
        {"id": 101, "name": "Fixture Street A", "highway": "residential", "lanes": 2, "oneway": 0},
        {"id": 205, "name": "Fixture Street B", "highway": "primary", "lanes": 4, "oneway": 1},
        {"id": -12, "name": "Fixture Street C", "highway": "service", "width_m": 3.5},
    ],
    "building": [
        {"id": 55, "name": "Fixture Hall", "height": 12.25, "levels": 4},
        {"id": 56, "height": 3.2, "levels": 1},
    ],
}


def main():
    out_dir = ROOT / "out" / "packs" / "test"
    out_dir.mkdir(parents=True, exist_ok=True)
    pack_path = out_dir / "P_0_0.dcp"
    dcp1.write_pack(pack_path, "P_0_0", RECORDS, bounds=None)
    read_back = dcp1.read_pack(pack_path)
    if read_back["records"] != RECORDS:
        print("write_test_pack: written pack does not round-trip")
        return 1
    expected = {
        "pack_id": read_back["pack_id"],
        "record_counts": read_back["record_counts"],
        "body_sha256": read_back["body_sha256"],
    }
    (out_dir / "expected.json").write_text(json.dumps(expected, indent=2, sort_keys=True) + "\n")
    print(f"wrote {pack_path} counts={expected['record_counts']} body_sha256={expected['body_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
