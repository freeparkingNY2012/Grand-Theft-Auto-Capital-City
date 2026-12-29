#!/usr/bin/env python3
"""DCP1 round-trip + determinism test (step 2.4.2), synthetic records (D-016)."""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import dcp1  # noqa: E402

sys.path.insert(0, str(ROOT / "tools" / "tests"))
from test_dcp1_writer import fake_roads  # noqa: E402


def fake_building():
    return {"kind": "building", "id": "b1", "height_m": 12.8,
            "height_src": "PROC", "levels": 4, "levels_src": "OSM",
            "name": "", "name_src": "PROC",
            "ring": [[-77.04, 38.89], [-77.039, 38.89], [-77.039, 38.891],
                     [-77.04, 38.891], [-77.04, 38.89]]}


class Dcp1RoundTripTest(unittest.TestCase):
    def test_round_trip_equal(self):
        records = fake_roads() + [fake_building()]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "P_0_0.dcp1"
            dcp1.write_pack(path, "P_0_0", records)
            back = dcp1.read_pack(path)
        self.assertEqual(back["header"]["counts"], {"road": 2, "building": 1})
        # Reader returns roads first, then buildings (writer's column order).
        self.assertEqual(back["records"], records)

    def test_writing_twice_identical_bytes(self):
        records = fake_roads() + [fake_building()]
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.dcp1", Path(tmp) / "b.dcp1"
            dcp1.write_pack(a, "P_0_0", records)
            dcp1.write_pack(b, "P_0_0", records)
            self.assertEqual(a.read_bytes(), b.read_bytes())


if __name__ == "__main__":
    unittest.main()
