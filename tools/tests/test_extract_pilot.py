#!/usr/bin/env python3
"""Tests for tools/data/extract_pilot.py, on a hand-written OSM fixture.

The DC extract cannot be downloaded in the Arena sandbox (issue #4), so the
extraction is tested here on tools/tests/fixtures/pilot_test.osm: a tiny file
that has a road inside the box, a road outside it, a building with `height`, a
building with `building:levels`, and a building drawn as a multipolygon
relation whose member ways are open (the normal OSM case).

Run: python3 -m unittest tools.tests.test_extract_pilot
Needs pyosmium (`python3 -m pip install osmium`); the tests skip if it is absent.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "data"))

FIXTURE_OSM = ROOT / "tools/tests/fixtures/pilot_test.osm"
FIXTURE_BOX = ROOT / "tools/tests/fixtures/pilot_test.yaml"


def setUpModule():
    try:
        import osmium  # noqa: F401
    except ImportError:  # pragma: no cover - depends on the machine
        raise unittest.SkipTest("pyosmium is not installed; pip install osmium")


class ExtractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import extract_pilot
        from check_pilot import load_pilot

        pilot, _ = load_pilot(str(FIXTURE_BOX))
        box = extract_pilot.Box(pilot["bounds_wgs84"])
        cls.roads, cls.road_stats = extract_pilot.build_features(str(FIXTURE_OSM), box, "roads")
        cls.buildings, cls.building_stats = extract_pilot.build_features(
            str(FIXTURE_OSM), box, "buildings")

    def test_road_inside_the_box_is_kept_and_road_outside_is_dropped(self):
        self.assertEqual(len(self.roads), 1)
        props = self.roads[0]["properties"]
        self.assertEqual(props["name"], "Pilot Street")
        self.assertEqual(props["src"], "OSM")
        self.assertEqual(props["lanes"], "2")
        self.assertEqual(self.roads[0]["geometry"]["type"], "LineString")
        self.assertEqual(self.road_stats["ways_outside"], 1)

    def test_way_buildings_keep_their_height_tags(self):
        by_id = {f["properties"]["osm_id"]: f for f in self.buildings}
        self.assertEqual(by_id[2001]["properties"]["height"], "12")
        self.assertEqual(by_id[2002]["properties"]["building:levels"], "4")
        self.assertEqual(by_id[2001]["geometry"]["type"], "Polygon")
        # A polygon ring is closed: first point repeated at the end.
        ring = by_id[2001]["geometry"]["coordinates"][0]
        self.assertEqual(ring[0], ring[-1])
        self.assertGreaterEqual(len(ring), 4)

    def test_open_member_ways_of_a_building_relation_are_chained_into_one_ring(self):
        relations = [f for f in self.buildings
                     if f["properties"].get("osm_type") == "relation"]
        self.assertEqual(len(relations), 1)
        feature = relations[0]
        self.assertEqual(feature["properties"]["osm_id"], 4001)
        self.assertEqual(feature["properties"]["name"], "Relation Building")
        ring = feature["geometry"]["coordinates"][0]
        self.assertEqual(len(ring), 5)
        self.assertEqual(ring[0], ring[-1])
        corners = {tuple(p) for p in ring[:-1]}
        self.assertEqual(corners, {(-77.02, 38.895), (-77.01, 38.895),
                                   (-77.01, 38.896), (-77.02, 38.896)})

    def test_relation_member_ways_are_not_drawn_twice(self):
        # The fixture's member ways carry no building tag, so they must never
        # appear as features on their own.
        for feature in self.buildings:
            self.assertNotIn(feature["properties"]["osm_id"], (3001, 3002))

    def test_every_feature_carries_provenance(self):
        for feature in self.roads + self.buildings:
            self.assertEqual(feature["properties"]["src"], "OSM")
            self.assertIn("osm_id", feature["properties"])
            self.assertIn("osm_type", feature["properties"])


class RasterTest(unittest.TestCase):
    def test_png_is_written_with_the_expected_size(self):
        from raster import Canvas

        canvas = Canvas(20, 10, (255, 255, 255), scale=2)
        canvas.polygon([(0, 0), (19, 0), (19, 9)], (0, 0, 0))
        canvas.line(0, 0, 19, 9, (255, 0, 0))
        data = canvas.downscaled_png()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width = int.from_bytes(data[16:20], "big")
        height = int.from_bytes(data[20:24], "big")
        self.assertEqual((width, height), (20, 10))


class RoadKeysTest(unittest.TestCase):
    """Step 6.1.3: the tags Phase 6 draws from must survive an edit here."""

    def test_road_keys_carry_the_schema_2_tags(self):
        from extract_pilot import ROAD_KEYS

        self.assertEqual(ROAD_KEYS[0], "highway", "first_pass() uses ROAD_KEYS[0] to find roads")
        for key in ("bridge", "tunnel", "layer", "surface", "width",
                    "sidewalk", "sidewalk:left", "sidewalk:right"):
            self.assertIn(key, ROAD_KEYS)

    def test_building_keys_are_unchanged(self):
        from extract_pilot import BUILDING_KEYS

        self.assertEqual(BUILDING_KEYS, ("building", "height", "building:levels", "name"))


if __name__ == "__main__":
    unittest.main()
