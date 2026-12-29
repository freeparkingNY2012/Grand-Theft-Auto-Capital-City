"""Tests for tools/data/project_water.py (step 5.4.3)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "data"))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import project_water  # noqa: E402
import utm  # noqa: E402


def _feature(gtype, coords, osm_id=9001):
    return {"type": "Feature",
            "properties": {"src": "OSM", "osm_id": osm_id, "osm_type": "way"},
            "geometry": {"type": gtype, "coordinates": coords}}


class ProjectWaterTests(unittest.TestCase):
    def test_polygon_ring_projects_to_mm_and_ints(self):
        ring = [[-77.026, 38.892], [-77.025, 38.892], [-77.0255, 38.893], [-77.026, 38.892]]
        out, stats = project_water.project_collection(
            {"type": "FeatureCollection", "features": [_feature("Polygon", [ring])]})
        self.assertEqual(stats["polygons"], 1)
        coords = out["features"][0]["geometry"]["coordinates"][0]
        self.assertEqual(len(coords), 4)
        for x, y in coords:
            self.assertIsInstance(x, int)
            self.assertIsInstance(y, int)
        # round trip back to WGS84 must land within a millimetre-ish band
        lon, lat = utm.to_wgs84(coords[0][0] / 1000.0, coords[0][1] / 1000.0)
        self.assertAlmostEqual(lon, -77.026, places=6)
        self.assertAlmostEqual(lat, 38.892, places=6)
        # closed ring stays closed
        self.assertEqual(coords[0], coords[-1])

    def test_multipolygon_is_flattened_per_part(self):
        ring = [[-77.026, 38.892], [-77.025, 38.892], [-77.0255, 38.893], [-77.026, 38.892]]
        feature = _feature("MultiPolygon", [[ring], [ring]])
        out, stats = project_water.project_collection(
            {"type": "FeatureCollection", "features": [feature]})
        self.assertEqual(stats["multipolygons"], 1)
        self.assertEqual(len(out["features"][0]["geometry"]["coordinates"]), 2)

    def test_unknown_geometry_is_skipped_and_counted(self):
        out, stats = project_water.project_collection(
            {"type": "FeatureCollection", "features": [_feature("LineString", [[0, 0], [1, 1]])]})
        self.assertEqual(out["features"], [])
        self.assertEqual(stats["skipped_geometry"], 1)

    def test_short_rings_are_dropped(self):
        sliver = [[-77.026, 38.892], [-77.025, 38.892], [-77.026, 38.892]]  # 3 pts: no area
        out, stats = project_water.project_collection(
            {"type": "FeatureCollection", "features": [_feature("Polygon", [sliver])]})
        self.assertEqual(out["features"], [])
        self.assertEqual(stats["skipped_geometry"], 1)

    def test_projection_matches_utm_module(self):
        ring = [[-77.030, 38.890], [-77.029, 38.891], [-77.0285, 38.8895], [-77.030, 38.890]]
        out, _ = project_water.project_collection(
            {"type": "FeatureCollection", "features": [_feature("Polygon", [ring])]})
        coords = out["features"][0]["geometry"]["coordinates"][0]
        for (plon, plat), (x_mm, y_mm) in zip(ring, coords):
            ex, ey = utm.to_utm18n_mm(plon, plat)
            self.assertAlmostEqual(x_mm, ex, delta=1)
            self.assertAlmostEqual(y_mm, ey, delta=1)

    def test_main_roundtrip(self):
        src = ROOT / "out" / "test_water_src.geojson"
        dst = ROOT / "out" / "test_water_mm.geojson"
        src.parent.mkdir(parents=True, exist_ok=True)
        ring = [[-77.026, 38.892], [-77.025, 38.892], [-77.0255, 38.893], [-77.026, 38.892]]
        src.write_text(json.dumps({"type": "FeatureCollection",
                                   "box": {"west": -77.053, "east": -76.999,
                                           "south": 38.883, "north": 38.901},
                                   "source": "fixture",
                                   "features": [_feature("Polygon", [ring])]}))
        rc = project_water.main.__wrapped__() if hasattr(project_water.main, "__wrapped__") else None
        # call main() through argparse by faking argv
        argv = sys.argv
        try:
            sys.argv = ["project_water.py", "--in", str(src), "--out", str(dst)]
            rc = project_water.main()
        finally:
            sys.argv = argv
        self.assertEqual(rc, 0)
        data = json.loads(dst.read_text())
        self.assertEqual(data["crs"], "EPSG:32618")
        self.assertEqual(data["unit"], "mm")
        self.assertEqual(len(data["features"]), 1)


if __name__ == "__main__":
    unittest.main()
