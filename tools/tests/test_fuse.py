"""Tests for tools/fuse/run.py (step 3.2.2). Run: python3 -m unittest tools/tests/test_fuse.py

Uses only hand-made features (no pilot data, no synthetic files on disk).
"""
import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "fuse"))

import run  # noqa: E402


def square(lon, lat, d=0.0001):
    return [[lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d], [lon - d, lat + d], [lon - d, lat - d]]


def building(props, lon=-77.0365, lat=38.8977):
    return {"type": "Feature", "properties": props,
            "geometry": {"type": "Polygon", "coordinates": [square(lon, lat)]}}


class FuseTest(unittest.TestCase):
    def setUp(self):
        self.rules = run.load_rules()
        self.grid = run.load_grid()

    def test_building_without_height_gets_fallback_with_src_PROC(self):
        rec = run.fuse_building(building({"building": "yes"}), 0, self.grid, self.rules)
        h = rec["fields"]["height_m"]
        self.assertEqual(h["src"], "PROC")
        lo = self.rules["fields"]["height_m"]["fallback"]["min"]
        hi = self.rules["fields"]["height_m"]["fallback"]["max"]
        self.assertTrue(lo <= h["v"] <= hi, h)

    def test_height_tag_wins_with_src_OSM(self):
        rec = run.fuse_building(building({"building": "yes", "height": "42.5"}), 0, self.grid, self.rules)
        self.assertEqual(rec["fields"]["height_m"], {"v": 42.5, "src": "OSM"})

    def test_levels_give_height_levels_times_3_2(self):
        rec = run.fuse_building(building({"building": "yes", "building:levels": "5"}), 0, self.grid, self.rules)
        self.assertEqual(rec["fields"]["height_m"], {"v": 16.0, "src": "OSM"})
        self.assertEqual(rec["fields"]["levels"], {"v": 5, "src": "OSM"})

    def test_same_pack_same_procedural_height(self):
        a = run.fuse_building(building({"building": "yes"}), 3, self.grid, self.rules)
        b = run.fuse_building(building({"building": "yes"}), 3, self.grid, self.rules)
        self.assertEqual(a["fields"]["height_m"], b["fields"]["height_m"])

    def test_pack_assignment_uses_grid(self):
        rec = run.fuse_building(building({"building": "yes"}, lon=-77.0365, lat=38.8977), 0, self.grid, self.rules)
        self.assertTrue(rec["pack_id"].startswith("P_"), rec["pack_id"])
        self.assertIn(rec["pack_id"], {c["pack_id"] for c in self.grid})


if __name__ == "__main__":
    unittest.main()
