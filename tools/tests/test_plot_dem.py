#!/usr/bin/env python3
"""Pilot elevation plotter (step 5.2.4): DEMR1 clip -> grey PNG + stats.

A small synthetic DEMR1 clip is written in the test (a 6 x 4 ramp in metres,
labelled synthetic, D-016) and `tools/terrain/plot_dem.py` is run on it:
the Check command prints `min=… max=… mean=… samples=…` in metres and writes
a non-empty PNG. The missing-input guard exits 2 with a stderr message, the
same shape the sibling tools/data scripts use.

Run: python3 -m unittest tools/tests/test_plot_dem.py
"""

import base64
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPT = ROOT / "tools" / "terrain" / "plot_dem.py"

COLUMNS = 6
ROWS = 4
BOUNDS = {"west": -77.04, "east": -77.00, "south": 38.88, "north": 38.91}
NODATA_M = -9999.0


def write_demr1(path: Path, samples, nodata=NODATA_M) -> None:
    flat = [float(v) for row in samples for v in row]
    body = struct.pack(f"<{COLUMNS * ROWS}f", *flat)
    header = {
        "format": "DEMR1",
        "source": "PROC",  # synthetic fixture, D-016
        "source_sha256": "d" * 64,
        "crs": "EPSG:4269",
        "unit": "m",
        "sample_type": "float32",
        "byte_order": "little",
        "row_order": "south_to_north",
        "nodata": nodata,
        "columns": COLUMNS,
        "rows": ROWS,
        "bounds_wgs84": dict(BOUNDS),
        "samples_b64": base64.b64encode(body).decode("ascii"),
    }
    path.write_text(json.dumps(header, sort_keys=True) + "\n", encoding="utf-8")


def ramp():
    """Metres: value = 100 + col + 10*row over a 6 x 4 grid (100..135)."""
    return [[100.0 + col + 10.0 * row for col in range(COLUMNS)] for row in range(ROWS)]


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          capture_output=True, text=True, cwd=ROOT)


class PlotDemTest(unittest.TestCase):
    def test_check_command_prints_stats_and_writes_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip = Path(tmp) / "pilot_dem.json"
            out = Path(tmp) / "pilot_elevation.png"
            write_demr1(clip, ramp())
            r = run(str(out), "--tif", str(clip))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("elevation: min=100.00 max=135.00 mean=117.50 m", r.stdout)
            self.assertIn("samples=24", r.stdout)
            self.assertTrue(out.is_file())
            data = out.read_bytes()
        self.assertGreater(len(data), 20)
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")

    def test_nodata_posts_are_not_counted_in_the_stats(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip = Path(tmp) / "pilot_dem.json"
            out = Path(tmp) / "pilot_elevation.png"
            samples = ramp()
            samples[0][0] = NODATA_M
            samples[3][5] = NODATA_M
            write_demr1(clip, samples)
            r = run(str(out), "--tif", str(clip))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        # 24 cells, 2 nodata -> 22 valid; min/max come from the remaining ramp
        self.assertIn("samples=22", r.stdout)
        self.assertIn("min=101.00 max=134.00", r.stdout)

    def test_missing_clip_exits_2_with_a_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "x.png"
            missing = Path(tmp) / "nope.json"
            r = run(str(out), "--tif", str(missing))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("no clipped DEM at", r.stderr)

    def test_missing_tile_directory_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "x.png"
            r = run(str(out), "--tiles", str(Path(tmp) / "nope"))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("no tile directory at", r.stderr)

    def test_help_exits_0(self):
        r = run("--help")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
