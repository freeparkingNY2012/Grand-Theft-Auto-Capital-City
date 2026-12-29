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

    def test_width_from_tag_lanes_or_class(self):
        tag = road({"highway": "primary", "width": "12.5 m", "osm_id": 1, "src": "OSM"})
        record, _ = fuse_run.fuse_road(tag, RULES, CELLS)
        self.assertEqual(record["width_mm"], 12500)
        self.assertEqual(record["src_width"], "OSM")

        lanes = road({"highway": "secondary", "lanes": "4", "osm_id": 2, "src": "OSM"})
        record, _ = fuse_run.fuse_road(lanes, RULES, CELLS)
        self.assertEqual(record["width_mm"], 14000)
        self.assertEqual(record["src_width"], "PROC")

        footway = road({"highway": "footway", "osm_id": 3, "src": "PROC", "synthetic": True})
        record, _ = fuse_run.fuse_road(footway, RULES, CELLS)
        self.assertEqual(record["width_mm"], 2000)
        self.assertEqual(record["src_width"], "PROC")

    def test_width_parser_refuses_junk_and_clamps(self):
        self.assertEqual(fuse_run.parse_width_mm("12"), 12000)
        self.assertEqual(fuse_run.parse_width_mm("40'"), 12192)
        self.assertIsNone(fuse_run.parse_width_mm("wide"))
        self.assertIsNone(fuse_run.parse_width_mm("0"))
        self.assertIsNone(fuse_run.parse_width_mm("900"))  # wider than a motorway
        feature = road({"highway": "primary", "width": "900", "lanes": "2", "osm_id": 4, "src": "OSM"})
        record, _ = fuse_run.fuse_road(feature, RULES, CELLS)
        self.assertEqual(record["src_width"], "PROC", "a refused tag must fall through, not be written")

    def test_bridge_tunnel_layer(self):
        feature = road({"highway": "primary", "bridge": "yes", "layer": "2",
                        "osm_id": 5, "src": "OSM"})
        record, _ = fuse_run.fuse_road(feature, RULES, CELLS)
        self.assertEqual(record["bridge"], 1)
        self.assertEqual(record["layer"], 2)
        self.assertEqual(record["tunnel"], 0)
        self.assertEqual(record["src_bridge"], "OSM")
        self.assertEqual(record["src_tunnel"], "UNKNOWN", "an absent tag is not a no")

        viaduct = road({"highway": "primary", "bridge": "viaduct", "osm_id": 6, "src": "OSM"})
        record, _ = fuse_run.fuse_road(viaduct, RULES, CELLS)
        self.assertEqual(record["bridge"], 2)

        culvert = road({"highway": "primary", "tunnel": "culvert", "osm_id": 7, "src": "OSM"})
        record, _ = fuse_run.fuse_road(culvert, RULES, CELLS)
        self.assertEqual(record["tunnel"], 2)

        explicit_no = road({"highway": "primary", "bridge": "no", "osm_id": 8, "src": "OSM"})
        record, _ = fuse_run.fuse_road(explicit_no, RULES, CELLS)
        self.assertEqual(record["bridge"], 0)
        self.assertEqual(record["src_bridge"], "OSM", "a tagged 'no' is data, not silence")

    def test_surface_and_sidewalk(self):
        asphalt = road({"highway": "tertiary", "osm_id": 9, "src": "PROC", "synthetic": True})
        record, _ = fuse_run.fuse_road(asphalt, RULES, CELLS)
        self.assertEqual(record["surface"], "asphalt")
        self.assertEqual(record["src_surface"], "PROC")
        self.assertEqual(record["sidewalk"], 2)
        self.assertEqual(record["src_sidewalk"], "PROC")

        motorway = road({"highway": "motorway", "osm_id": 10, "src": "OSM"})
        record, _ = fuse_run.fuse_road(motorway, RULES, CELLS)
        self.assertEqual(record["sidewalk"], 0)
        self.assertEqual(record["src_sidewalk"], "UNKNOWN", "no footway is invented on a motorway")

        tagged = road({"highway": "primary", "surface": "Gravel", "sidewalk": "left",
                       "osm_id": 11, "src": "OSM"})
        record, _ = fuse_run.fuse_road(tagged, RULES, CELLS)
        self.assertEqual(record["surface"], "gravel")
        self.assertEqual(record["src_surface"], "OSM")
        self.assertEqual(record["sidewalk"], 3)

    def test_sidewalk_parser(self):
        self.assertEqual(fuse_run.parse_sidewalk({"sidewalk": "both"}), 2)
        self.assertEqual(fuse_run.parse_sidewalk({"sidewalk": "no"}), 1)
        self.assertEqual(fuse_run.parse_sidewalk({"sidewalk:left": "yes", "sidewalk:right": "no"}), 3)
        self.assertEqual(fuse_run.parse_sidewalk({"sidewalk:right": "yes"}), 4)
        self.assertEqual(fuse_run.parse_sidewalk({"sidewalk:left": "yes", "sidewalk:right": "yes"}), 2)
        self.assertIsNone(fuse_run.parse_sidewalk({}))

    def test_points_are_utm_millimetres(self):
        feature = road({"highway": "residential", "osm_id": 5, "src": "OSM"})
        record, _ = fuse_run.fuse_road(feature, RULES, CELLS)
        for x, y in record["xy_mm"]:
            self.assertTrue(200_000_000 < x < 800_000_000, f"easting {x} mm is not in zone 18")
            self.assertTrue(4_200_000_000 < y < 4_400_000_000, f"northing {y} mm is not DC")


if __name__ == "__main__":
    unittest.main()
