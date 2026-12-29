#!/usr/bin/env python3
"""Tests for tools/terrain/dem.py (step 5.2.3).

Small synthetic DEMR1 fixture only (labelled synthetic, D-016): a 5x5
metre grid with a known linear field and one nodata sample. The real
`data/clean/pilot_dem.json` comes from the runner (step 5.2.2).

Run: python3 -m unittest tools/tests/test_dem.py
"""

import base64
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "terrain"))

import dem  # noqa: E402
import dtm  # noqa: E402

WEST, SOUTH, EAST, NORTH = -77.05, 38.88, -77.03, 38.90
COLS = ROWS = 5
DX = DY = 0.004
NODATA = -9999.0


def fixture_dem():
    samples = [[r * 100.0 + c * 10.0 for c in range(COLS)] for r in range(ROWS)]
    samples[2][2] = NODATA
    flat = [samples[r][c] for r in range(ROWS) for c in range(COLS)]
    body = struct.pack(f"<{len(flat)}f", *flat)
    header = {
        "format": "DEMR1",
        "source": "usgs_dem",
        "columns": COLS,
        "rows": ROWS,
        "bounds_wgs84": {"west": WEST, "south": SOUTH, "east": EAST, "north": NORTH},
        "post_lon_deg": DX,
        "post_lat_deg": DY,
        "nodata": NODATA,
        "samples_b64": base64.b64encode(body).decode("ascii"),
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(header, fh)
        path = fh.name
    return path, header


class DemReaderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path, cls.header = fixture_dem()
        cls.dem = dem.load_dem(cls.path)

    def test_load_shape_and_values(self):
        self.assertEqual((self.dem["columns"], self.dem["rows"]), (5, 5))
        self.assertEqual(self.dem["samples"][0][0], 0.0)
        self.assertEqual(self.dem["samples"][1][1], 110.0)
        self.assertEqual(self.dem["samples"][4][4], 440.0)

    def test_sample_at_centres_and_nodata(self):
        lon = WEST + 1.5 * DX
        lat = SOUTH + 1.5 * DY
        self.assertAlmostEqual(dem._sample_at(self.dem, lon, lat), 110.0)
        # Centre of the nodata sample, and a point halfway to it: both nodata.
        self.assertIsNone(dem._sample_at(self.dem, WEST + 2.5 * DX, SOUTH + 2.5 * DY))
        self.assertIsNone(dem._sample_at(self.dem, WEST + 2.0 * DX, SOUTH + 2.5 * DY))

    def test_resample_tile_posts(self):
        bounds = {"west": WEST, "south": SOUTH, "east": EAST, "north": NORTH}
        samples = dem.resample_tile(self.dem, bounds)
        self.assertEqual(len(samples), 33)
        self.assertTrue(all(len(row) == 33 for row in samples))
        # Post (8,8): fx=fy=0.75 -> 82.5 m -> 825 dm. Post (24,24): 357.5 m.
        self.assertEqual(samples[8][8], 825)
        self.assertEqual(samples[24][24], 3575)
        # Post (16,16) lands exactly on the nodata sample centre (2,2).
        self.assertEqual(samples[16][16], dtm.NODATA)

    def test_write_tile_round_trip(self):
        bounds = {"west": WEST, "south": SOUTH, "east": EAST, "north": NORTH}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "T_0_0.dtm"
            header = dem.write_dem_tile(self.dem, "T_0_0", bounds, out)
            self.assertEqual(header["tile_id"], "T_0_0")
            self.assertEqual(header["source"], "usgs_dem")
            self.assertEqual(header["nodata"], -32768)
            tile = dtm.read_tile(out)
            self.assertEqual(tile["samples"][8][8], 825)
            self.assertEqual(tile["samples"][16][16], dtm.NODATA)

    def test_cli_needs_data_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "pilot_dem.json"
            result = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "terrain" / "dem.py"),
                 "--tile", "T_0_0", "--dem", str(missing),
                 "--out", str(Path(tmp) / "T_0_0.dtm")],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("build it first", result.stderr)


if __name__ == "__main__":
    unittest.main()
