#!/usr/bin/env python3
"""Tests for tools/data/coverage.py (step 1.4.1), added 2026-12-29 session.

Runs the real CLI on tiny synthetic GeoJSON in a temp dir (this file's data
is synthetic test input for the test only, not pilot data).
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "data" / "coverage.py"


def feature(props):
    return {"type": "Feature", "properties": props, "geometry": None}


class CoverageTest(unittest.TestCase):
    def run_coverage(self, buildings, roads):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        (d / "buildings.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": buildings}))
        (d / "roads.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": roads}))
        out = d / "coverage.md"
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--buildings", str(d / "buildings.geojson"),
             "--roads", str(d / "roads.geojson"), "--out", str(out)],
            capture_output=True, text=True)
        return proc, out

    def test_percentages(self):
        buildings = [feature({"height": "12"}), feature({"building:levels": "3"}),
                     feature({})]
        roads = [feature({"lanes": "2"}), feature({})]
        proc, out = self.run_coverage(buildings, roads)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = out.read_text()
        self.assertIn("66.7%", text)   # 2 of 3 buildings have height/levels
        self.assertIn("50.0%", text)   # 1 of 2 roads has lanes

    def test_missing_input_is_clear_error(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--buildings", "/nonexistent/b.geojson",
             "--roads", "/nonexistent/r.geojson", "--out", "/tmp/never.md"],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("build it first", proc.stderr)


if __name__ == "__main__":
    unittest.main()
