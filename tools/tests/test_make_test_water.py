#!/usr/bin/env python3
"""Tests for tools/make_test_water.py, the fixture step 5.4.3's Check runs against.

The point of the fixture is that `game/scripts/pilot_streamed.gd` can read it:
`WaterMesh.load_water` wants a GeoJSON FeatureCollection whose Polygon and
MultiPolygon `coordinates` are lists of [lon, lat] pairs, closed rings of at
least three points. These tests check that shape, that the label says synthetic
(D-016), and that the polygons actually land inside the pilot box so the scene
has something to draw where the camera looks.

Run: python3 -m unittest tools/tests/test_make_test_water.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import make_test_water  # noqa: E402
from check_pilot import load_pilot  # noqa: E402

BOX = ROOT / "config/pilot.yaml"
SCRIPT = ROOT / "tools/make_test_water.py"


class ShapeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pilot, _ = load_pilot(str(BOX))
        cls.bounds = pilot["bounds_wgs84"]
        cls.features = make_test_water.build_features(cls.bounds)

    def test_four_features_three_inside_and_one_outside(self):
        self.assertEqual(len(self.features), 4)
        inside = [f for f in self.features if "outside" not in f["properties"]["name"]]
        self.assertEqual(len(inside), 3)

    def test_every_feature_is_labelled_synthetic(self):
        for feature in self.features:
            props = feature["properties"]
            self.assertEqual(props["src"], "SYNTHETIC")
            self.assertEqual(props["osm_type"], "synthetic")
            self.assertGreaterEqual(props["osm_id"], 900001)
            self.assertIn("synthetic", feature["properties"]["water"])

    def test_geometry_types_are_the_two_the_reader_handles(self):
        kinds = [f["geometry"]["type"] for f in self.features]
        self.assertIn("Polygon", kinds)
        self.assertIn("MultiPolygon", kinds)
        self.assertEqual(set(kinds), {"Polygon", "MultiPolygon"})

    def test_rings_are_closed_and_have_at_least_four_points(self):
        for feature in self.features:
            geometry = feature["geometry"]
            rings = ([geometry["coordinates"][0]] if geometry["type"] == "Polygon"
                     else [poly[0] for poly in geometry["coordinates"]])
            for ring in rings:
                self.assertGreaterEqual(len(ring), 4)
                self.assertEqual(ring[0], ring[-1])

    def test_coordinates_are_lon_lat_numbers_inside_the_box(self):
        west = float(self.bounds["west"])
        east = float(self.bounds["east"])
        south = float(self.bounds["south"])
        north = float(self.bounds["north"])
        for feature in self.features:
            geometry = feature["geometry"]
            rings = ([geometry["coordinates"][0]] if geometry["type"] == "Polygon"
                     else [poly[0] for poly in geometry["coordinates"]])
            for ring in rings:
                for lon, lat in ring:
                    self.assertIsInstance(lon, float)
                    self.assertIsInstance(lat, float)
                    if "outside" in feature["properties"]["name"]:
                        continue
                    self.assertGreaterEqual(lon, west - 1e-9)
                    self.assertLessEqual(lon, east + 1e-9)
                    self.assertGreaterEqual(lat, south - 1e-9)
                    self.assertLessEqual(lat, north + 1e-9)


class CliTest(unittest.TestCase):
    def test_the_script_writes_a_readable_collection(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "water.geojson"
            result = subprocess.run([sys.executable, str(SCRIPT), "--out", str(out), "--box", str(BOX)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("SYNTHETIC per D-016", result.stdout)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["type"], "FeatureCollection")
            self.assertTrue(data["synthetic"])
            self.assertEqual(data["mode"], "water")
            self.assertEqual(data["source"], "tools/make_test_water.py")
            self.assertEqual(len(data["features"]), 4)
            self.assertEqual(set(data["box"]), {"west", "east", "south", "north"})
            for key in ("west", "east", "south", "north"):
                self.assertIsInstance(data["box"][key], float)

    def test_two_runs_are_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "a.geojson"
            second = Path(tmp) / "b.geojson"
            for out in (first, second):
                subprocess.run([sys.executable, str(SCRIPT), "--out", str(out), "--box", str(BOX)],
                               check=True, capture_output=True, text=True)
            self.assertEqual(first.read_bytes(), second.read_bytes())


if __name__ == "__main__":
    unittest.main()
