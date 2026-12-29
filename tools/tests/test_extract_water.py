#!/usr/bin/env python3
"""Tests for tools/data/extract_water.py, on a hand-written OSM fixture.

The DC extract cannot be downloaded in the Arena sandbox (issue #4), so the
extraction is tested here on tools/tests/fixtures/water_test.osm: a water way
inside the box, a water way outside it, a water multipolygon relation whose
member ways are open, and a road that must never appear as water.

Run: python3 -m unittest tools.tests.test_extract_water
Needs pyosmium (`python3 -m pip install osmium`); the tests skip if it is absent.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "data"))

FIXTURE_OSM = ROOT / "tools/tests/fixtures/water_test.osm"
FIXTURE_BOX = ROOT / "tools/tests/fixtures/pilot_test.yaml"


def setUpModule():
    try:
        import osmium  # noqa: F401
    except ImportError:  # pragma: no cover - depends on the machine
        raise unittest.SkipTest("pyosmium is not installed; pip install osmium")


class ExtractWaterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import extract_water
        from check_pilot import load_pilot

        pilot, _ = load_pilot(str(FIXTURE_BOX))
        box = extract_water.Box(pilot["bounds_wgs84"])
        cls.features, cls.stats = extract_water.build_features(str(FIXTURE_OSM), box)

    def test_closed_water_way_inside_the_box_is_kept_as_polygon(self):
        by_id = {f["properties"]["osm_id"]: f for f in self.features}
        self.assertIn(5001, by_id)
        feature = by_id[5001]
        props = feature["properties"]
        self.assertEqual(props["natural"], "water")
        self.assertEqual(props["water"], "river")
        self.assertEqual(props["name"], "Fixture Basin")
        self.assertEqual(feature["geometry"]["type"], "Polygon")
        ring = feature["geometry"]["coordinates"][0]
        self.assertEqual(ring[0], ring[-1])
        self.assertGreaterEqual(len(ring), 5)

    def test_water_way_outside_the_box_is_dropped(self):
        ids = [f["properties"]["osm_id"] for f in self.features]
        self.assertNotIn(5002, ids)
        self.assertEqual(self.stats["ways_outside"], 1)

    def test_open_member_ways_of_a_water_relation_are_chained_into_one_ring(self):
        relations = [f for f in self.features
                     if f["properties"].get("osm_type") == "relation"]
        self.assertEqual(len(relations), 1)
        feature = relations[0]
        self.assertEqual(feature["properties"]["osm_id"], 7001)
        self.assertEqual(feature["properties"]["name"], "Relation Water")
        self.assertEqual(feature["geometry"]["type"], "Polygon")
        ring = feature["geometry"]["coordinates"][0]
        self.assertEqual(len(ring), 5)
        self.assertEqual(ring[0], ring[-1])
        corners = {tuple(p) for p in ring[:-1]}
        self.assertEqual(corners, {(-77.03, 38.892), (-77.028, 38.892),
                                   (-77.028, 38.893), (-77.03, 38.893)})

    def test_relation_member_way_is_not_drawn_twice(self):
        way_ids = [f["properties"]["osm_id"] for f in self.features
                   if f["properties"].get("osm_type") == "way"]
        self.assertNotIn(6001, way_ids)
        self.assertEqual(way_ids, [5001])
        self.assertEqual(self.stats["ways_kept"], 1)
        self.assertEqual(self.stats["relations_kept"], 1)

    def test_road_is_never_water(self):
        ids = [f["properties"]["osm_id"] for f in self.features]
        self.assertNotIn(8001, ids)

    def test_every_feature_carries_provenance(self):
        self.assertEqual(len(self.features), 2)
        for feature in self.features:
            self.assertEqual(feature["properties"]["src"], "OSM")
            self.assertIn("osm_id", feature["properties"])
            self.assertIn("osm_type", feature["properties"])


if __name__ == "__main__":
    unittest.main()
