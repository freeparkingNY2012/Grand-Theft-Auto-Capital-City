#!/usr/bin/env python3
"""Elevation plot test (step 5.2.4) on a tiny synthetic DEMR1 fixture."""

import base64
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "terrain" / "plot_dem.py"


class PlotDemTest(unittest.TestCase):
    def test_draws_png_and_prints_stats(self):
        # 4x3 grid south->north: heights 0..30 m, one nodata cell.
        rows = [[0.0, 10.0, 20.0, 30.0],
                [5.0, -9999.0, 15.0, 25.0],
                [2.0, 4.0, 6.0, 8.0]]
        flat = [v for row in rows for v in row]
        doc = {"format": "DEMR1", "source": "synthetic-test", "unit": "m",
               "sample_type": "float32", "byte_order": "little",
               "row_order": "south_to_north", "nodata": -9999.0,
               "columns": 4, "rows": 3,
               "bounds_wgs84": {"west": 0.0, "south": 0.0, "east": 4.0, "north": 3.0},
               "samples_b64": base64.b64encode(
                   struct.pack(f"<{len(flat)}f", *flat)).decode()}
        with tempfile.TemporaryDirectory() as tmp:
            dem_path = Path(tmp) / "dem.json"
            dem_path.write_text(json.dumps(doc))
            out = Path(tmp) / "elev.png"
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), str(out), "--input", str(dem_path)],
                capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("min=0.00 m", proc.stdout)
            self.assertIn("max=30.00 m", proc.stdout)
            self.assertTrue(out.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))


if __name__ == "__main__":
    unittest.main()
