"""Tests for tools/water/project.py and the fixture tools/make_test_water.py writes.

Step 5.4.3 draws water from the polygons step 5.4.2 extracts. The extract is in
WGS84 lon/lat; the scene needs EPSG:32618 millimetres, projected with the same
`tools/fuse/utm.py` the packs use, so the two land on the same metres. These
tests pin: the ring walk (a MultiPolygon's second polygon is not a hole), the
closed-ring duplicate point, the millimetres, the labels that keep synthetic
data labelled (D-016), determinism, and the missing-input guard.
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "water"))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import project as water_project  # noqa: E402
import utm  # noqa: E402


def run(script, *args):
    return subprocess.run([sys.executable, str(ROOT / script), *args],
                          capture_output=True, text=True, cwd=ROOT)


def square(lon: float, lat: float, size: float = 0.004):
    """A closed GeoJSON ring: five points, first == last."""
    return [[lon, lat], [lon + size, lat], [lon + size, lat + size],
            [lon, lat + size], [lon, lat]]


class RingsTest(unittest.TestCase):
    def test_polygon_rings_carry_the_ring_index(self):
        geometry = {"type": "Polygon", "coordinates": [square(-77.04, 38.885), square(-77.03, 38.89)]}
        rings = water_project.rings_of(geometry)
        self.assertEqual([(polygon, index) for _, polygon, index in rings], [(0, 0), (0, 1)])

    def test_multipolygon_second_polygon_is_not_a_hole(self):
        geometry = {"type": "MultiPolygon", "coordinates": [
            [square(-77.04, 38.885)],
            [square(-77.02, 38.890)],
        ]}
        rings = water_project.rings_of(geometry)
        self.assertEqual([(polygon, index) for _, polygon, index in rings], [(0, 0), (1, 0)])

    def test_other_geometry_is_ignored(self):
        self.assertEqual(water_project.rings_of({"type": "LineString", "coordinates": [[0, 0]]}), [])
        self.assertEqual(water_project.rings_of({}), [])


class ProjectTest(unittest.TestCase):
    def doc(self):
        return {
            "type": "FeatureCollection", "synthetic": True,
            "features": [
                {"type": "Feature",
                 "properties": {"natural": "water", "water": "basin", "name": "Test Basin",
                                "osm_id": 9001, "osm_type": "way", "synthetic": True},
                 "geometry": {"type": "Polygon", "coordinates": [square(-77.04, 38.885)]}},
                {"type": "Feature",
                 "properties": {"natural": "water", "name": "Test Channel",
                                "osm_id": 9002, "osm_type": "relation", "synthetic": True},
                 "geometry": {"type": "MultiPolygon", "coordinates": [
                     [square(-77.02, 38.890)], [square(-77.01, 38.892, size=0.002)]]}},
            ],
        }

    def test_every_ring_becomes_a_record_and_the_closing_point_is_dropped(self):
        out, stats = water_project.project_document(self.doc())
        self.assertEqual(stats["features"], 2)
        self.assertEqual(stats["rings"], 3)
        self.assertEqual(stats["holes"], 0)
        self.assertEqual(stats["points"], 12)       # 3 rings x 4 points
        self.assertEqual(out["count"], 3)
        for record in out["records"]:
            self.assertEqual(len(record["xy_mm"]), 4)
            self.assertEqual(record["level_mm"], 0)
            self.assertEqual(record["osm_type"] in ("way", "relation"), True)

    def test_millimetres_come_from_the_pack_projection(self):
        out, _ = water_project.project_document(self.doc())
        first = out["records"][0]
        expected = utm.to_utm18n_mm(-77.04, 38.885)
        self.assertEqual(first["xy_mm"][0], list(expected))
        self.assertEqual(out["crs"], "EPSG:32618")
        self.assertEqual(out["unit"], "millimetre")

    def test_a_hole_ring_is_kept_as_water_and_counted(self):
        doc = {"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"osm_id": 1, "natural": "water"},
             "geometry": {"type": "Polygon", "coordinates": [square(-77.04, 38.885), square(-77.03, 38.887, 0.001)]}},
        ]}
        out, stats = water_project.project_document(doc)
        self.assertEqual(stats["holes"], 1)
        self.assertEqual([r["ring_index"] for r in out["records"]], [0, 1])

    def test_synthetic_flag_and_labels_survive(self):
        out, _ = water_project.project_document(self.doc())
        self.assertTrue(out["synthetic"])
        self.assertIn("0 m", out["note"])
        self.assertEqual(out["generated_by"], "tools/water/project.py")

    def test_short_rings_are_dropped_and_counted(self):
        doc = {"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"osm_id": 5},
             "geometry": {"type": "Polygon", "coordinates": [[[-77.04, 38.885], [-77.03, 38.885]]]}},
            {"type": "Feature", "properties": {"osm_id": 6}, "geometry": {"type": "Point", "coordinates": [0, 0]}},
        ]}
        out, stats = water_project.project_document(doc)
        self.assertEqual(stats["rings"], 0)
        self.assertEqual(stats["rings_dropped"], 2)
        self.assertEqual(out["count"], 0)

    def test_two_projects_of_the_same_input_are_byte_identical(self):
        one, _ = water_project.project_document(self.doc())
        two, _ = water_project.project_document(self.doc())
        self.assertEqual(json.dumps(one, sort_keys=True, indent=1), json.dumps(two, sort_keys=True, indent=1))


class SceneContractTest(unittest.TestCase):
    """The projected JSON must carry the keys game/world/water/water_mesh.gd reads.

    Neither half can catch this alone: a renamed field in the projection only
    fails on a runner, where the scene reads a file with no such key and prints
    "nothing drawn". Reading the GDScript's own text here keeps the two in step
    without a Godot install.
    """

    def test_the_scene_reads_the_keys_the_projection_writes(self):
        source = (ROOT / "game" / "world" / "water" / "water_mesh.gd").read_text(encoding="utf-8")
        out, _ = water_project.project_document(ProjectTest().doc())
        record = out["records"][0]
        for key in ("xy_mm", "level_mm"):
            self.assertIn(f'"{key}"', source, f"water_mesh.gd does not read {key}")
            self.assertIn(key, record, f"project.py does not write {key}")

    def test_the_scene_looks_for_the_paths_the_project_writes(self):
        source = (ROOT / "game" / "world" / "water" / "water_mesh.gd").read_text(encoding="utf-8")
        self.assertIn("../out/water/pilot.json", source)
        self.assertIn("../out/water/test.json", source)
        self.assertIn("out/water/pilot.json", str(water_project.DEFAULT_OUT))


class CommandLineTest(unittest.TestCase):
    def test_fixture_then_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            geojson = pathlib.Path(tmp) / "water.geojson"
            out = pathlib.Path(tmp) / "water.json"
            made = run("tools/make_test_water.py", "--out", str(geojson))
            self.assertEqual(made.returncode, 0, made.stderr)
            self.assertIn("synthetic", made.stdout)
            projected = run("tools/water/project.py", "--input", str(geojson), "--out", str(out))
            self.assertEqual(projected.returncode, 0, projected.stderr)
            self.assertIn("3 rings", projected.stdout)
            doc = json.loads(out.read_text())
            self.assertTrue(doc["synthetic"])
            self.assertEqual(doc["count"], 3)

    def test_missing_input_exits_2(self):
        result = run("tools/water/project.py", "--input", "/nonexistent/water.geojson",
                     "--out", "/tmp/never_written.json")
        self.assertEqual(result.returncode, 2)
        self.assertIn("no water polygons at", result.stderr)

    def test_broken_json_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = pathlib.Path(tmp) / "bad.geojson"
            bad.write_text("{not json")
            result = run("tools/water/project.py", "--input", str(bad), "--out", str(pathlib.Path(tmp) / "o.json"))
            self.assertEqual(result.returncode, 2)
            self.assertIn("not readable JSON", result.stderr)


if __name__ == "__main__":
    unittest.main()
