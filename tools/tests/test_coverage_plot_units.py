"""Unit tests for tools/data/coverage.py and tools/data/plot_pilot.py.

Each test writes a small synthetic GeoJSON to a temp directory (labelled
synthetic, D-028) and runs the real functions. No pilot data is needed.
Run: python3 -m unittest tools/tests/test_coverage_plot_units.py
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "data"))

import coverage  # noqa: E402
import plot_pilot  # noqa: E402


def feature(props, geometry):
    return {"type": "Feature", "properties": props, "geometry": geometry}


POINT = {"type": "Point", "coordinates": [0, 0]}
LINE = {"type": "LineString", "coordinates": [[0, 0], [1, 1]]}
SQUARE = {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]]}


def write_geojson(path, features):
    path.write_text(json.dumps({"type": "FeatureCollection", "features": features}), encoding="utf-8")
    return path


class CoveragePercent(unittest.TestCase):
    def test_share_is_one_decimal(self):
        self.assertEqual(coverage.percent(1, 3), "33.3%")
        self.assertEqual(coverage.percent(3, 3), "100.0%")

    def test_zero_whole_is_not_a_division(self):
        self.assertEqual(coverage.percent(0, 0), "n/a")


class CoverageLoad(unittest.TestCase):
    def test_missing_file_returns_none(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(coverage.load(Path(d) / "absent.geojson"))

    def test_features_are_returned(self):
        with tempfile.TemporaryDirectory() as d:
            p = write_geojson(Path(d) / "r.geojson", [feature({}, POINT)])
            self.assertEqual(len(coverage.load(p)), 1)


class CoverageMain(unittest.TestCase):
    def run_main(self, roads, buildings):
        with tempfile.TemporaryDirectory() as d:
            r = write_geojson(Path(d) / "roads.geojson", roads)
            b = write_geojson(Path(d) / "buildings.geojson", buildings)
            out = Path(d) / "out" / "coverage.md"
            argv = ["coverage.py", "--roads", str(r), "--buildings", str(b), "--out", str(out)]
            with mock.patch.object(sys, "argv", argv):
                code = coverage.main()
            return code, out.read_text(encoding="utf-8") if out.exists() else ""

    def test_counts_height_and_lanes(self):
        roads = [feature({"lanes": "2"}, LINE), feature({"lanes": ""}, LINE),
                 feature({"lanes": "None"}, LINE), feature({}, LINE)]
        buildings = [feature({"height": "10"}, SQUARE),
                     feature({"building:levels": "3"}, SQUARE),
                     feature({}, SQUARE), feature({"osm_type": "relation"}, SQUARE)]
        code, text = self.run_main(roads, buildings)
        self.assertEqual(code, 0)
        # 2 of 4 buildings have height or levels; 1 of 4 roads has real lanes.
        self.assertIn("| Buildings with `height` or `building:levels` | 2 of 4 | 50.0% |", text)
        self.assertIn("| Roads with `lanes` | 1 of 4 | 25.0% |", text)
        self.assertIn("buildings built from a multipolygon relation: 1", text)

    def test_empty_inputs_print_na_not_crash(self):
        code, text = self.run_main([], [])
        self.assertEqual(code, 0)
        self.assertIn("| 0 of 0 | n/a |", text)

    def test_missing_input_exits_2(self):
        with tempfile.TemporaryDirectory() as d:
            argv = ["coverage.py", "--roads", str(Path(d) / "x.geojson"),
                    "--buildings", str(Path(d) / "y.geojson"), "--out", str(Path(d) / "o.md")]
            with mock.patch.object(sys, "argv", argv):
                self.assertEqual(coverage.main(), 2)


class PlotHelpers(unittest.TestCase):
    def test_rings_of_polygon_and_multipolygon(self):
        poly = {"type": "Polygon", "coordinates": [[[0, 0]], [[1, 1]]]}
        multi = {"type": "MultiPolygon", "coordinates": [[[[0, 0]]], [[[2, 2]], [[3, 3]]]]}
        self.assertEqual(len(list(plot_pilot.rings_of(poly))), 2)
        self.assertEqual(len(list(plot_pilot.rings_of(multi))), 3)

    def test_rings_of_other_geometry_is_empty(self):
        self.assertEqual(list(plot_pilot.rings_of(POINT)), [])

    def test_read_features_missing_file_is_empty(self):
        self.assertEqual(plot_pilot.read_features(Path("/nonexistent/x.geojson")), [])


class PlotMain(unittest.TestCase):
    def box(self, d):
        p = Path(d) / "pilot.yaml"
        p.write_text(
            "bounds_wgs84:\n  west: -77.053\n  east: -76.999\n"
            "  south: 38.883\n  north: 38.901\n", encoding="utf-8")
        return p

    def test_no_features_exits_2(self):
        with tempfile.TemporaryDirectory() as d:
            argv = ["plot_pilot.py", str(Path(d) / "o.png"),
                    "--roads", str(Path(d) / "r.geojson"),
                    "--buildings", str(Path(d) / "b.geojson"), "--box", str(self.box(d))]
            with mock.patch.object(sys, "argv", argv):
                self.assertEqual(plot_pilot.main(), 2)

    def test_writes_png_with_box_aspect(self):
        with tempfile.TemporaryDirectory() as d:
            r = write_geojson(Path(d) / "r.geojson", [feature({}, LINE)])
            b = write_geojson(Path(d) / "b.geojson", [feature({}, SQUARE)])
            out = Path(d) / "map.png"
            argv = ["plot_pilot.py", str(out), "--roads", str(r), "--buildings", str(b),
                    "--box", str(self.box(d)), "--width", "200", "--scale", "1"]
            with mock.patch.object(sys, "argv", argv):
                self.assertEqual(plot_pilot.main(), 0)
            data = out.read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            # IHDR: width then height, big-endian, after the 8-byte signature and 8-byte chunk header.
            width = int.from_bytes(data[16:20], "big")
            height = int.from_bytes(data[20:24], "big")
            self.assertEqual(width, 200)
            # Height follows the box's span ratio: 0.018 deg N over 0.046 deg E, in km
            # (the script's own span formula; the box is about 4.68 km x 1.99 km, so ~0.425).
            import math
            mid = math.radians((38.883 + 38.901) / 2)
            span_x = (-76.999 - (-77.053)) * 111.320 * math.cos(mid)
            span_y = (38.901 - 38.883) * 110.574
            ratio = span_y / span_x
            self.assertAlmostEqual(height / width, ratio, delta=0.01)


if __name__ == "__main__":
    unittest.main()
