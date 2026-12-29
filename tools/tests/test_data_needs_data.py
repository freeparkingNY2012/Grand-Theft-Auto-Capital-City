#!/usr/bin/env python3
"""Needs-data tests for the tools/data/ pipeline scripts.

The DC extract and its GeoJSON outputs are git-ignored and cannot be
downloaded in the Arena sandbox (issue #4), so on a fresh checkout each
script must fail cleanly with a "needs data" message instead of a raw
traceback. The full pipeline runs on a GitHub runner (D-012); these tests
pin the missing-data behaviour only. They skip when the data files exist.

Run: python3 -m unittest tools/tests/test_data_needs_data.py
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PBF = ROOT / "data/raw/district-of-columbia-latest.osm.pbf"
ROADS = ROOT / "data/clean/roads.geojson"
BUILDINGS = ROOT / "data/clean/buildings.geojson"


def run_script(*args):
    return subprocess.run(
        [sys.executable, *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )


class NeedsDataTest(unittest.TestCase):
    def test_extract_pilot_needs_data(self):
        if PBF.exists():
            self.skipTest("extract present; missing-data path not exercised")
        result = run_script("tools/data/extract_pilot.py", "roads")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("no extract at", result.stderr)
        self.assertIn("run the download first (step 1.2.2)", result.stderr)

    def test_coverage_needs_data(self):
        if ROADS.exists() and BUILDINGS.exists():
            self.skipTest("geojson present; missing-data path not exercised")
        result = run_script("tools/data/coverage.py")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("build it first (steps 1.3.2/1.3.3)", result.stderr)

    def test_plot_pilot_needs_data(self):
        if ROADS.exists() or BUILDINGS.exists():
            self.skipTest("geojson present; missing-data path not exercised")
        with tempfile.TemporaryDirectory() as tmp:
            result = run_script("tools/data/plot_pilot.py", str(Path(tmp) / "pilot_map.png"))
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("no features in", result.stderr)
        self.assertIn("build them first (steps 1.3.2 and 1.3.3)", result.stderr)


if __name__ == "__main__":
    unittest.main()
