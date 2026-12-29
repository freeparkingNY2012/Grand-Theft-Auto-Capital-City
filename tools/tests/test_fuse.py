#!/usr/bin/env python3
"""Fusion tests (steps 3.2.2, 3.3.1), synthetic features only (D-016)."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

from run import fuse_building, fuse_road  # noqa: E402


def building(props):
    return {"type": "Feature", "properties": props, "geometry": None}


class FuseTest(unittest.TestCase):
    def test_building_no_height_gets_procedural_height(self):
        rec = fuse_building(building({"osm_id": "x1"}))
        self.assertEqual(rec["height_src"], "PROC")
        self.assertGreater(rec["height_m"], 0)

    def test_building_levels_height_is_levels_times_3_2(self):
        rec = fuse_building(building({"osm_id": "x2", "building:levels": "4"}))
        self.assertEqual(rec["height_src"], "PROC")
        self.assertAlmostEqual(rec["height_m"], 12.8)

    def test_building_height_from_osm_keeps_src(self):
        rec = fuse_building(building({"osm_id": "x3", "height": "21.5"}))
        self.assertEqual(rec["height_src"], "OSM")
        self.assertAlmostEqual(rec["height_m"], 21.5)

    def test_procedural_height_is_deterministic(self):
        a = fuse_building(building({"osm_id": "same"}))
        b = fuse_building(building({"osm_id": "same"}))
        self.assertEqual(a, b)

    def test_road_without_lanes_gets_procedural_lanes(self):
        rec = fuse_road({"type": "Feature", "properties": {"osm_id": "r1"},
                         "geometry": None})
        self.assertEqual(rec["lanes_src"], "PROC")
        self.assertEqual(rec["lanes"], 2)


if __name__ == "__main__":
    unittest.main()
