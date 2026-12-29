#!/usr/bin/env python3
"""Round-trip test: write a pack, read it back, every value equal; deterministic."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "pack"))

import dcp1  # noqa: E402


ROAD_RECORDS = [
    {"way_id": 1, "highway": "primary", "name": "Constitution Ave", "lanes": 4,
     "oneway": False, "maxspeed": 50, "node_east": 100, "node_north": 200},
    {"way_id": 2, "highway": "secondary", "name": "Independence Ave", "lanes": 2,
     "oneway": True, "maxspeed": 40, "node_east": 150, "node_north": 250},
    {"way_id": 3, "highway": "residential", "name": "", "lanes": 1,
     "oneway": False, "maxspeed": 0, "node_east": 180, "node_north": 220},
]

BUILDING_RECORDS = [
    {"way_id": 10, "building": "yes", "height": 1200, "building_levels": 8,
     "name": "Federal", "ring_east": 300, "ring_north": 400},
    {"way_id": 11, "building": "residential", "height": 0, "building_levels": 3,
     "name": "", "ring_east": 320, "ring_north": 410},
]


class TestDcp1Roundtrip(unittest.TestCase):
    def _roundtrip(self, records, pack_id):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "rt.dcp1")
            dcp1.write_pack(path, pack_id, records)
            with open(path, "rb") as fh:
                first_bytes = fh.read()
            dcp1.write_pack(path, pack_id, records)
            with open(path, "rb") as fh:
                second_bytes = fh.read()
            # Determinism: same input -> identical bytes.
            self.assertEqual(first_bytes, second_bytes, "pack is not deterministic")
            back = dcp1.read_pack(path)
            return records, back

    def test_road_roundtrip(self):
        written, back = self._roundtrip(ROAD_RECORDS, "P_0_0")
        self.assertEqual(len(written), len(back))
        for w, b in zip(written, back):
            self.assertEqual(w, b)

    def test_building_roundtrip(self):
        written, back = self._roundtrip(BUILDING_RECORDS, "P_1_0")
        self.assertEqual(len(written), len(back))
        for w, b in zip(written, back):
            self.assertEqual(w, b)


if __name__ == "__main__":
    unittest.main()
