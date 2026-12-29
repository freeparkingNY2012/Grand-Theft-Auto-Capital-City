#!/usr/bin/env python3
"""Tests for tools/fuse/run.py (steps 3.2.2 and 3.3.1).

The backlog's 3.2.2 asks for one test: a building with no height gets a height
from the fallback and src = PROC. The rest pin the behaviour the pipeline relies
on: levels x 3.2 m when only levels exist, the seeded fallback when neither
exists, determinism of that seed, and that a value taken from a tag carries the
dataset's provenance (OSM for a real extract, PROC for the synthetic set, D-016).

Run: python3 -m unittest tools.tests.test_fuse
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import run as fuse_run  # noqa: E402

RULES = fuse_run.load_rules(ROOT / "config" / "fusion.yaml")
CELLS = [("P_2_1", -77.026, 38.892, -77.0125, 38.901)]


def building(props, ring=None):
    ring = ring or [
        [-77.0200, 38.8950],
        [-77.0190, 38.8950],
        [-77.0190, 38.8958],
        [-77.0200, 38.8950],
    ]
    return {
        "type": "Feature",
        "properties": props,
        "geometry": {"type": "Polygon", "coordinates": [ring]},
    }


def road(props, coords=None):
    coords = coords or [[-77.0200, 38.8950], [-77.0150, 38.8960]]
    return {
        "type": "Feature",
        "properties": props,
        "geometry": {"type": "LineString", "coordinates": coords},
    }


class FallbackTest(unittest.TestCase):
    def test_building_without_height_gets_the_fallback_and_proc(self):
        feature = building({"building": "yes", "osm_id": 900103, "src": "PROC", "synthetic": True})
        record, why = fuse_run.fuse_building(feature, RULES, CELLS)
        self.assertIsNone(why)
        self.assertEqual(record["src_height"], "PROC")
        self.assertGreaterEqual(record["height_mm"], 6000)
        self.assertLessEqual(record["height_mm"], 40000)

    def test_levels_give_the_height(self):
        feature = building(
            {"building": "yes", "building:levels": "4", "osm_id": 900102, "src": "PROC", "synthetic": True}
        )
        record, why = fuse_run.fuse_building(feature, RULES, CELLS)
        self.assertIsNone(why)
        self.assertEqual(record["levels"], 4)
        self.assertEqual(record["height_mm"], 4 * 3200)
        self.assertEqual(record["src_height"], "PROC")

    def test_tag_wins_over_fallback_and_keeps_provenance(self):
        synthetic = building({"building": "yes", "height": "32", "osm_id": 1, "src": "PROC", "synthetic": True})
        record, _ = fuse_run.fuse_building(synthetic, RULES, CELLS)
        self.assertEqual(record["height_mm"], 32000)
        self.assertEqual(record["src_height"], "PROC", "synthetic data must not claim OSM provenance")

        real = building({"building": "yes", "height": "32", "osm_id": 1, "src": "OSM"})
        record, _ = fuse_run.fuse_building(real, RULES, CELLS)
        self.assertEqual(record["height_mm"], 32000)
        self.assertEqual(record["src_height"], "OSM", "real extract keeps OSM provenance")

    def test_seeded_height_is_deterministic(self):
        first = fuse_run.seeded_height_mm("P_2_1", 900103)
        second = fuse_run.seeded_height_mm("P_2_1", 900103)
        other = fuse_run.seeded_height_mm("P_2_1", 900104)
        another_pack = fuse_run.seeded_height_mm("P_3_1", 900103)
        self.assertEqual(first, second)
        self.assertNotEqual(first, other)
        self.assertNotEqual(first, another_pack)


class RoadTest(unittest.TestCase):
    def test_lanes_and_speed_fall_back_by_class(self):
        feature = road({"highway": "footway", "osm_id": 900002, "src": "PROC", "synthetic": True})
        record, why = fuse_run.fuse_road(feature, RULES, CELLS)
        self.assertIsNone(why)
        self.assertEqual(record["lanes"], 0)
        self.assertEqual(record["maxspeed_kmh"], 8)
        self.assertEqual(record["src_lanes"], "PROC")
        self.assertEqual(record["src_maxspeed"], "PROC")

    def test_mph_is_converted(self):
        feature = road(
            {"highway": "residential", "maxspeed": "25 mph", "lanes": "2", "osm_id": 900001,
             "src": "PROC", "synthetic": True}
        )
        record, _ = fuse_run.fuse_road(feature, RULES, CELLS)
        self.assertEqual(record["maxspeed_kmh"], 40)
        self.assertEqual(record["lanes"], 2)

    def test_oneway_values(self):
        self.assertEqual(fuse_run.parse_oneway("yes"), 1)
        self.assertEqual(fuse_run.parse_oneway("-1"), 1)
        self.assertEqual(fuse_run.parse_oneway("no"), 2)
        self.assertIsNone(fuse_run.parse_oneway("sometimes"))

    def test_points_are_utm_millimetres(self):
        feature = road({"highway": "residential", "osm_id": 5, "src": "OSM"})
        record, _ = fuse_run.fuse_road(feature, RULES, CELLS)
        for x, y in record["xy_mm"]:
            self.assertTrue(200_000_000 < x < 800_000_000, f"easting {x} mm is not in zone 18")
            self.assertTrue(4_200_000_000 < y < 4_400_000_000, f"northing {y} mm is not DC")


class Schema2RoadTest(unittest.TestCase):
    """Schema 2 road fields (step 6.1.3, DCP2 section 3): OSM values pass
    through with the dataset's provenance, missing ones fall back to class
    derivations tagged PROC, and untagged flags stay UNKNOWN."""

    def fuse(self, props):
        record, why = fuse_run.fuse_road(road(props), RULES, CELLS)
        self.assertIsNone(why)
        return record

    def test_osm_width_mm_and_bridge_present_flags(self):
        record = self.fuse({"highway": "residential", "width": "12.5",
                            "bridge": "yes", "tunnel": "culvert",
                            "src": "OSM", "osm_id": 9101})
        self.assertEqual(record["width_mm"], 12500)
        self.assertEqual(record["src_width"], "OSM")
        self.assertEqual((record["bridge"], record["src_bridge"]), (1, "OSM"))
        self.assertEqual((record["tunnel"], record["src_tunnel"]), (2, "OSM"))

    def test_class_width_surface_and_sidewalk_are_proc(self):
        record = self.fuse({"highway": "residential", "lanes": "2",
                            "src": "OSM", "osm_id": 9102})
        self.assertEqual((record["width_mm"], record["src_width"]), (6000, "PROC"))
        self.assertEqual((record["surface"], record["src_surface"]), ("asphalt", "PROC"))
        self.assertEqual((record["sidewalk"], record["src_sidewalk"]), (2, "PROC"))

    def test_no_proc_sidewalk_outside_the_named_classes(self):
        record = self.fuse({"highway": "motorway", "src": "OSM", "osm_id": 9103})
        self.assertEqual((record["sidewalk"], record["src_sidewalk"]), (0, "UNKNOWN"))
        self.assertEqual((record["layer"], record["src_layer"]), (0, "UNKNOWN"))
        self.assertEqual((record["bridge"], record["src_bridge"]), (0, "UNKNOWN"))

    def test_absurd_width_falls_through_to_proc(self):
        record = self.fuse({"highway": "secondary", "lanes": "2",
                            "width": "wide", "src": "OSM", "osm_id": 9104})
        self.assertEqual((record["width_mm"], record["src_width"]), (7000, "PROC"))

    def test_sidewalk_sides_collapse_to_one_code(self):
        record = self.fuse({"highway": "primary", "sidewalk:left": "yes",
                            "sidewalk:right": "no", "src": "OSM", "osm_id": 9105})
        self.assertEqual((record["sidewalk"], record["src_sidewalk"]), (3, "OSM"))
        record = self.fuse({"highway": "primary", "sidewalk": "no",
                            "src": "OSM", "osm_id": 9106})
        self.assertEqual((record["sidewalk"], record["src_sidewalk"]), (1, "OSM"))

    def test_explicit_no_bridge_keeps_osm_provenance(self):
        record = self.fuse({"highway": "primary", "bridge": "no",
                            "src": "OSM", "osm_id": 9107})
        self.assertEqual((record["bridge"], record["src_bridge"]), (0, "OSM"))

    def test_osm_surface_and_layer_pass_through(self):
        record = self.fuse({"highway": "residential", "surface": "gravel",
                            "layer": "-1", "src": "OSM", "osm_id": 9108})
        self.assertEqual((record["surface"], record["src_surface"]), ("gravel", "OSM"))
        self.assertEqual((record["layer"], record["src_layer"]), (-1, "OSM"))


if __name__ == "__main__":
    unittest.main()
