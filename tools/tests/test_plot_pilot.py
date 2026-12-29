#!/usr/bin/env python3
"""Tests for tools/data/plot_pilot.py (step 1.4.2), added 2026-12-29 session.

Runs the real CLI on tiny synthetic GeoJSON inside the real pilot box and
checks a PNG comes out. Synthetic test input only, not pilot data.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "data" / "plot_pilot.py"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


class PlotPilotTest(unittest.TestCase):
    def test_draws_png(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        building = {
            "type": "Feature", "properties": {},
            "geometry": {"type": "Polygon", "coordinates": [[
                [-77.04, 38.89], [-77.03, 38.89], [-77.03, 38.895],
                [-77.04, 38.895], [-77.04, 38.89]]]},
        }
        road = {
            "type": "Feature", "properties": {},
            "geometry": {"type": "LineString",
                         "coordinates": [[-77.05, 38.89], [-77.01, 38.89]]},
        }
        (d / "buildings.geojson").write_text(json.dumps(
            {"type": "FeatureCollection", "features": [building]}))
        (d / "roads.geojson").write_text(json.dumps(
            {"type": "FeatureCollection", "features": [road]}))
        out = d / "pilot_map.png"
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), str(out),
             "--buildings", str(d / "buildings.geojson"),
             "--roads", str(d / "roads.geojson"),
             "--width", "200", "--scale", "1"],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = out.read_bytes()
        self.assertTrue(data.startswith(PNG_MAGIC))
        self.assertGreater(len(data), 100)


if __name__ == "__main__":
    unittest.main()
