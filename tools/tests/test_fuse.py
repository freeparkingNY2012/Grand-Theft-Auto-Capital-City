#!/usr/bin/env python3
"""Fusion test for tools/fuse/run.py (step 3.2.2).

A building with no height gets a height from the fallback (levels x 3.2 m)
with src = PROC. A second assertion pins the OSM-wins path. Synthetic
features only; no data files needed. Run: python3 -m unittest tools/tests/test_fuse.py
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import run as fuse_run  # noqa: E402


def building_feature(props):
    return {
        "type": "Feature",
        "properties": props,
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[-77.05, 38.89], [-77.049, 38.89], [-77.049, 38.891], [-77.05, 38.891], [-77.05, 38.89]]],
        },
    }


class FuseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = fuse_run.load_rules(ROOT / "config" / "fusion.yaml")

    def test_no_height_gets_procedural_fallback(self):
        feature = building_feature({"building": "yes", "building:levels": "3", "osm_id": 9, "src": "OSM"})
        record = fuse_run.fuse_building(feature, self.rules, [], "P_0_0")
        self.assertEqual(record["height"], 9.6)
        self.assertEqual(record["height_src"], "PROC")

    def test_osm_height_wins_over_fallback(self):
        feature = building_feature(
            {"building": "yes", "building:levels": "3", "height": "20", "osm_id": 10, "src": "OSM"}
        )
        record = fuse_run.fuse_building(feature, self.rules, [], "P_0_0")
        self.assertEqual(record["height"], 20.0)
        self.assertEqual(record["height_src"], "OSM")


if __name__ == "__main__":
    unittest.main()
