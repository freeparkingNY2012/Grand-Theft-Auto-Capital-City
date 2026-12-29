"""Needs-data guards and synthetic-data paths for tools/data/*.py.

The guards are the behaviour until step 1.2.2 provides the PBF; the
synthetic tests prove coverage.py and plot_pilot.py work when data exists.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "data"))
sys.path.insert(0, str(ROOT / "tools"))


def run(script, *args):
    return subprocess.run([sys.executable, str(ROOT / script), *args],
                          capture_output=True, text=True, cwd=ROOT)


class TestNeedsData(unittest.TestCase):
    def test_extract_needs_data(self):
        if (ROOT / "data/raw/district-of-columbia-latest.osm.pbf").exists():
            self.skipTest("real PBF present; guard not applicable")
        r = run("tools/data/extract_pilot.py", "roads")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("needs data", r.stdout)

    def test_coverage_needs_data(self):
        if (ROOT / "data/clean/roads.geojson").exists():
            self.skipTest("real GeoJSON present; guard not applicable")
        r = run("tools/data/coverage.py")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("needs data", r.stdout)

    def test_plot_needs_data(self):
        if (ROOT / "data/clean/roads.geojson").exists():
            self.skipTest("real GeoJSON present; guard not applicable")
        r = run("tools/data/plot_pilot.py", "out/preview/pilot_map.png")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("needs data", r.stdout)


class TestExtractHelpers(unittest.TestCase):
    def test_inside_box(self):
        import extract_pilot
        b = {"west": -77.053, "east": -76.999, "south": 38.883, "north": 38.901}
        self.assertTrue(extract_pilot.inside(-77.0365, 38.8977, b))   # White House
        self.assertFalse(extract_pilot.inside(-77.2, 38.89, b))


class TestSyntheticData(unittest.TestCase):
    def _write_geojsons(self, d):
        roads = {"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"highway": "primary", "lanes": "4"},
             "geometry": {"type": "LineString",
                          "coordinates": [[-77.05, 38.89], [-77.0, 38.89]]}},
            {"type": "Feature", "properties": {"highway": "residential"},
             "geometry": {"type": "LineString",
                          "coordinates": [[-77.05, 38.885], [-77.0, 38.885]]}},
        ]}
        buildings = {"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"building": "yes", "height": "20"},
             "geometry": {"type": "Polygon", "coordinates": [[
                 [-77.04, 38.895], [-77.03, 38.895], [-77.03, 38.898],
                 [-77.04, 38.898], [-77.04, 38.895]]]}},
            {"type": "Feature", "properties": {"building": "yes"},
             "geometry": {"type": "Polygon", "coordinates": [[
                 [-77.02, 38.885], [-77.01, 38.885], [-77.01, 38.888],
                 [-77.02, 38.888], [-77.02, 38.885]]]}},
        ]}
        rp, bp = Path(d) / "roads.geojson", Path(d) / "buildings.geojson"
        rp.write_text(json.dumps(roads))
        bp.write_text(json.dumps(buildings))
        return rp, bp

    def test_coverage_synthetic(self):
        import coverage
        with tempfile.TemporaryDirectory() as d:
            rp, bp = self._write_geojsons(d)
            out = Path(d) / "coverage.md"
            coverage.ROADS, coverage.BUILDINGS, coverage.OUT = rp, bp, out
            self.assertEqual(coverage.main(), 0)
            text = out.read_text()
            self.assertIn("50.0%", text)

    def test_plot_synthetic_png(self):
        import plot_pilot
        with tempfile.TemporaryDirectory() as d:
            rp, bp = self._write_geojsons(d)
            plot_pilot.ROOT = Path(d)  # redirect data lookup happens via p.is_file on ROOT-built paths
            # plot_pilot builds paths from ROOT at call time; patch by writing into a fake tree
            fake = Path(d) / "tree"
            (fake / "data/clean").mkdir(parents=True)
            (fake / "config").mkdir(parents=True)
            (fake / "data/clean/roads.geojson").write_text(rp.read_text())
            (fake / "data/clean/buildings.geojson").write_text(bp.read_text())
            (fake / "config/pilot.yaml").write_text(
                (ROOT / "config/pilot.yaml").read_text())
            plot_pilot.ROOT = fake
            # parse_pilot in check_pilot uses repo ROOT; pilot.yaml content identical, fine
            png = Path(d) / "map.png"
            argv, plot_pilot.sys.argv = plot_pilot.sys.argv, ["plot_pilot.py", str(png)]
            try:
                self.assertEqual(plot_pilot.main(), 0)
            finally:
                plot_pilot.sys.argv = argv
            self.assertTrue(png.read_bytes().startswith(b"\x89PNG"))


if __name__ == "__main__":
    unittest.main()
