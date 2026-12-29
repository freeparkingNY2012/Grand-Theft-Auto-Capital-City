"""Tests for tools/terrain/plot_dem.py (step 5.2.4).

The fixture is a small DEMR1 clip (same shape test_dem.py writes) with a
known ramp plus one nodata hole, so the printed min/max/mean and the PNG
signature are exact. The real clip arrives from the runner (step 5.2.2).

Run: python3 -m unittest tools/tests/test_plot_dem.py
"""

import base64
import contextlib
import io
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "terrain"))

import plot_dem  # noqa: E402

NODATA = -9999.0


def write_fixture(path: Path, samples):
    flat = [value for row in samples for value in row]
    header = {
        "format": "DEMR1",
        "source": "usgs_dem",
        "source_sha256": "0" * 64,
        "crs": "EPSG:4269",
        "unit": "m",
        "vertical_datum": "NAVD88",
        "sample_type": "float32",
        "byte_order": "little",
        "row_order": "south_to_north",
        "nodata": NODATA,
        "columns": len(samples[0]),
        "rows": len(samples),
        "bounds_wgs84": {"west": 0.0, "east": 4.0, "south": 0.0, "north": 4.0},
        "post_lon_deg": 1.0,
        "post_lat_deg": 1.0,
        "post_m": 9.13,
        "samples_b64": base64.b64encode(struct.pack(f"<{len(flat)}f", *flat)).decode("ascii"),
    }
    path.write_text(json.dumps(header), encoding="utf-8")
    return path


def ramp_with_hole():
    rows = [[float(col + 10 * row) for col in range(4)] for row in range(4)]
    rows[1][1] = NODATA  # was 11.0; valid count 15, total 264 - 11 = 253... see test
    return rows


class PlotDemTest(unittest.TestCase):
    def test_draws_png_and_prints_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            dem_path = write_fixture(Path(tmp) / "pilot_dem.json", ramp_with_hole())
            out = Path(tmp) / "pilot_elevation.png"
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                rc = plot_dem.main([str(out), "--dem", str(dem_path), "--width", "40"])
            self.assertEqual(rc, 0)
            # Ramp rows sum to 6 + 46 + 86 + 126 = 264; minus the 11.0 hole
            # leaves 253 over 15 valid samples: min 0, max 33, mean 16.87.
            self.assertIn("min 0.00 m max 33.00 m mean 16.87 m (15 samples)",
                          stdout.getvalue())
            self.assertTrue(out.is_file())
            data = out.read_bytes()
            self.assertGreater(len(data), 0)
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")

    def test_missing_dem_is_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                rc = plot_dem.main([str(Path(tmp) / "x.png"),
                                    "--dem", str(Path(tmp) / "absent.json")])
            self.assertEqual(rc, 2)
            self.assertIn("no clipped DEM at", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
