#!/usr/bin/env python3
"""Round-trip test for tools/pack/dcp1.py (step 2.4.2).

Writes a pack, reads it back, checks every value is equal; checks writing
the same pack twice gives identical bytes; checks a corrupted pack is
rejected. Run: python3 -m unittest tools/tests/test_dcp1_roundtrip.py
"""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402

RECORDS = {
    "road": [
        {"id": 101, "name": "Fake Street A", "lanes": 2, "oneway": 1},
        {"id": 98, "name": "Fake Street B", "lanes": 4},
        {"id": -7, "name": "Ünïcode Avenue", "width_m": 9.5},
    ],
    "building": [
        {"id": 55, "height": 12.25, "levels": 4},
        {"id": 56, "height": 3.2},
    ],
}
BOUNDS = {"west": -77.053, "south": 38.883, "east": -76.999, "north": 38.901}


class RoundTripTest(unittest.TestCase):
    def test_values_equal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pack.dcp"
            dcp1.write_pack(path, "P_2_1", RECORDS, bounds=BOUNDS)
            out = dcp1.read_pack(path)
            self.assertEqual(out["records"], RECORDS)
            self.assertEqual(out["pack_id"], "P_2_1")
            self.assertEqual(out["bounds"], BOUNDS)
            self.assertEqual(out["record_counts"], {"building": 2, "road": 3})
            self.assertEqual(out["version"], 1)

    def test_deterministic_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = Path(tmp) / "a.dcp"
            b = Path(tmp) / "b.dcp"
            dcp1.write_pack(a, "P_2_1", RECORDS, bounds=BOUNDS)
            dcp1.write_pack(b, "P_2_1", RECORDS, bounds=BOUNDS)
            self.assertEqual(a.read_bytes(), b.read_bytes())

    def test_corrupt_pack_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pack.dcp"
            dcp1.write_pack(path, "P_2_1", RECORDS, bounds=BOUNDS)
            data = bytearray(path.read_bytes())
            data[-1] ^= 0xFF
            path.write_bytes(bytes(data))
            with self.assertRaises(ValueError):
                dcp1.read_pack(path)

    def test_bad_magic_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.dcp"
            path.write_bytes(b"NOPE" + b"\x00" * 16)
            with self.assertRaises(ValueError):
                dcp1.read_pack(path)


if __name__ == "__main__":
    unittest.main()
