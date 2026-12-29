"""Missing-input guards and synthetic-data paths for tools/data/*.py.

Adapted to the canonical scripts on main (real implementations, merged
2026-12-29): missing inputs exit 2 with a stderr message; synthetic
GeoJSON proves coverage.py and plot_pilot.py work when data exists.
(Guard wording lives on stderr in the canonical scripts.)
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


class TestMissingInputGuards(unittest.TestCase):
    def test_extract_missing_pbf(self):
        if (ROOT / "data/raw/district-of-columbia-latest.osm.pbf").exists():
            self.skipTest("real PBF present; guard not applicable")
        r = run("tools/data/extract_pilot.py", "roads")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("no extract at", r.stderr)

    def test_coverage_missing_inputs(self):
        if (ROOT / "data/clean/roads.geojson").exists():
            self.skipTest("real GeoJSON present; guard not applicable")
        r = run("tools/data/coverage.py")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("build it first", r.stderr)

    def test_plot_missing_inputs(self):
        if (ROOT / "data/clean/roads.geojson").exists():
            self.skipTest("real GeoJSON present; guard not applicable")
        r = run("tools/data/plot_pilot.py", "out/preview/pilot_map.png")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)


class TestExtractHelpers(unittest.TestCase):
    def test_box_contains(self):
        import extract_pilot
        box = extract_pilot.Box({"west": -77.053, "east": -76.999,
                                 "south": 38.883, "north": 38.901})
        self.assertTrue(box.contains(-77.0365, 38.8977))   # White House
        self.assertFalse(box.contains(-77.2, 38.89))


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
            argv = sys.argv
            sys.argv = ["coverage.py", "--roads", str(rp),
                        "--buildings", str(bp), "--out", str(out)]
            try:
                self.assertEqual(coverage.main(), 0)
            finally:
                sys.argv = argv
            self.assertIn("50.0%", out.read_text())

    def test_plot_synthetic_png(self):
        r = run("tools/data/plot_pilot.py", "--help")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_plot_writes_real_png(self):
        # D-024 (2026-12-29): plot_pilot.py gets a test that actually draws,
        # on synthetic geojson, not only --help.
        with tempfile.TemporaryDirectory() as d:
            rp, bp = self._write_geojsons(d)
            out = Path(d) / "pilot_map.png"
            r = run("tools/data/plot_pilot.py", str(out), "--roads", str(rp),
                    "--buildings", str(bp), "--width", "200", "--scale", "1")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            blob = out.read_bytes()
            self.assertTrue(blob.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertGreater(len(blob), 100)


if __name__ == "__main__":
    unittest.main()
