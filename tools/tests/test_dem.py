#!/usr/bin/env python3
"""DEM reader round trip (step 5.2.3).

Builds a small synthetic DEMR1 file (a known linear ramp plus one nodata
sample), reads it with tools/terrain/dem.py, resamples it onto a 33 x 33 DTM1
grid, and checks: header and sample parsing, bilinear values, decimetre
rounding, nodata propagation, and that the result is accepted by dtm.write_tile.
Synthetic data only (D-016); no real pilot data is used.

Run: python3 -m unittest tools/tests/test_dem.py
"""

import base64
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "terrain"))

import dem  # noqa: E402
import dtm  # noqa: E402

COLS = 5
ROWS = 4
BOUNDS = {"west": -77.0, "east": -76.9, "south": 38.9, "north": 39.0}


def ramp_value(row, col):
    # Height in metres: 10 m per column east, 2 m per row north, base 20 m.
    return 20.0 + 10.0 * col + 2.0 * row


def make_dem_file(path, nodata_at=None):
    values = []
    for r in range(ROWS):  # south to north
        for c in range(COLS):
            v = ramp_value(r, c)
            if nodata_at == (r, c):
                v = -9999.0
            values.append(v)
    body = struct.pack("<%df" % len(values), *values)
    header = {
        "format": "DEMR1",
        "sample_type": "float32",
        "byte_order": "little",
        "row_order": "south_to_north",
        "nodata": -9999.0,
        "columns": COLS,
        "rows": ROWS,
        "bounds_wgs84": BOUNDS,
        "post_m": 25.0,
        "valid_samples": len(values) - (1 if nodata_at else 0),
        "min_m": 20.0,
        "max_m": ramp_value(ROWS - 1, COLS - 1),
        "mean_m": 0.0,
        "source_sha256": "0" * 64,
        "samples_b64": base64.b64encode(body).decode("ascii"),
    }
    Path(path).write_text(json.dumps(header), encoding="utf-8")
    return header


class DemReaderTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_reads_samples_south_to_north(self):
        path = self.dir / "dem.json"
        make_dem_file(path)
        d = dem.read_dem(path)
        self.assertEqual(len(d["samples"]), ROWS)
        self.assertEqual(len(d["samples"][0]), COLS)
        for r in range(ROWS):
            for c in range(COLS):
                self.assertAlmostEqual(d["samples"][r][c], ramp_value(r, c), places=4)

    def test_rejects_wrong_format_and_size(self):
        path = self.dir / "bad.json"
        make_dem_file(path)
        raw = json.loads(path.read_text())
        raw["format"] = "DEMR0"
        path.write_text(json.dumps(raw))
        with self.assertRaises(ValueError):
            dem.read_dem(path)
        make_dem_file(path)
        raw = json.loads(path.read_text())
        raw["columns"] = COLS + 1
        path.write_text(json.dumps(raw))
        with self.assertRaises(ValueError):
            dem.read_dem(path)

    def test_resample_matches_ramp_in_decimetres(self):
        path = self.dir / "dem.json"
        make_dem_file(path)
        d = dem.read_dem(path)
        grid = dem.to_dtm_samples(d, BOUNDS, n=33)
        self.assertEqual(len(grid), 33)
        self.assertEqual(len(grid[0]), 33)
        # Ramp is linear in pixel coordinates, so bilinear is exact; edge posts
        # sit in the outer half pixel and clamp to the edge sample.
        self.assertEqual(grid[0][0], round(ramp_value(0, 0) * 10))
        self.assertEqual(grid[32][32], round(ramp_value(ROWS - 1, COLS - 1) * 10))
        # South-west to north-east: a ramp that rises east and north.
        self.assertLess(grid[0][0], grid[0][32])
        self.assertLess(grid[0][0], grid[32][0])
        for j in range(33):
            for i in range(33):
                lon = BOUNDS["west"] + (BOUNDS["east"] - BOUNDS["west"]) * i / 32
                lat = BOUNDS["south"] + (BOUNDS["north"] - BOUNDS["south"]) * j / 32
                # Sample centres are at half-pixel offsets; edge posts clamp to the edge sample.
                col = (lon - BOUNDS["west"]) / (BOUNDS["east"] - BOUNDS["west"]) * COLS - 0.5
                row = (lat - BOUNDS["south"]) / (BOUNDS["north"] - BOUNDS["south"]) * ROWS - 0.5
                col = min(max(col, 0.0), COLS - 1.0)
                row = min(max(row, 0.0), ROWS - 1.0)
                expect = 20.0 + 10.0 * col + 2.0 * row
                self.assertIsInstance(grid[j][i], int)
                self.assertLessEqual(abs(grid[j][i] - expect * 10), 1.0 + 1e-9)

    def test_nodata_propagates(self):
        path = self.dir / "dem.json"
        make_dem_file(path, nodata_at=(0, 0))
        d = dem.read_dem(path)
        grid = dem.to_dtm_samples(d, BOUNDS, n=33)
        # The SW corner post needs DEM sample (0, 0), so it must be nodata.
        self.assertEqual(grid[0][0], dem.NODATA_DTM)
        self.assertEqual(dem.NODATA_DTM, dtm.NODATA)
        # Far corner is well away from the bad sample and stays valid.
        self.assertNotEqual(grid[32][32], dem.NODATA_DTM)

    def test_grid_written_as_dtm_tile(self):
        path = self.dir / "dem.json"
        make_dem_file(path)
        d = dem.read_dem(path)
        grid = dem.to_dtm_samples(d, BOUNDS, n=33)
        out = self.dir / "tile.dtm"
        header = dtm.write_tile(out, "synthetic-5.2.3", grid, BOUNDS, None, 3.0, "SYNTH")
        self.assertEqual(header["rows"], 33)
        self.assertEqual(header["columns"], 33)


if __name__ == "__main__":
    unittest.main()
