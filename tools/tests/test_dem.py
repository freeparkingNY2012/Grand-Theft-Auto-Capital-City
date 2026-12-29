#!/usr/bin/env python3
"""DEM reader (step 5.2.3) on a small synthetic DEMR1 fixture.

The fixture is a 4 x 4 source grid over a 0.04 x 0.04 degree box. Its height is
a linear ramp in metres (east and north), so bilinear sampling has an exact
answer to check against. One pixel is no-data to test the hole rule. The
fixture is written to a temp dir, so no data file enters git.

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

WEST, SOUTH = -77.04, 38.88
SIZE = 0.04
N = 4
NODATA_M = -9999.0
HOLE = (1, 2)  # (row, col) set to no-data


def ramp_height(lon, lat):
    """Exact height in metres: 10 m per degree of longitude east, 5 m per degree north."""
    return 10.0 + (lon - WEST) * 10.0 * 100 + (lat - SOUTH) * 5.0 * 100


def write_fixture(path: Path) -> None:
    """Write a DEMR1 file whose pixel centres follow ramp_height, with one hole."""
    dx = SIZE / N
    dy = SIZE / N
    values = []
    for r in range(N):  # south to north
        for c in range(N):
            if (r, c) == HOLE:
                values.append(NODATA_M)
                continue
            lon = WEST + (c + 0.5) * dx
            lat = SOUTH + (r + 0.5) * dy
            values.append(ramp_height(lon, lat))
    body = struct.pack("<%df" % len(values), *values)
    header = {
        "format": "DEMR1",
        "source": "usgs_dem",
        "crs": "EPSG:4269",
        "unit": "m",
        "vertical_datum": "NAVD88",
        "sample_type": "float32",
        "byte_order": "little",
        "row_order": "south_to_north",
        "nodata": NODATA_M,
        "columns": N,
        "rows": N,
        "bounds_wgs84": {"west": WEST, "east": WEST + SIZE, "south": SOUTH, "north": SOUTH + SIZE},
        "samples_b64": base64.b64encode(body).decode("ascii"),
    }
    path.write_text(json.dumps(header, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")


class DemReaderTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name) / "fixture_dem.json"
        write_fixture(self.path)
        self.dem = dem.load_dem(self.path)

    def tearDown(self):
        self._tmp.cleanup()

    def test_load_reads_grid_south_to_north(self):
        self.assertEqual(len(self.dem["rows"]), N)
        self.assertEqual(len(self.dem["rows"][0]), N)
        self.assertIsNone(self.dem["rows"][HOLE[0]][HOLE[1]])
        # South-west pixel centre is the first value written.
        self.assertAlmostEqual(self.dem["rows"][0][0], ramp_height(WEST + 0.005, SOUTH + 0.005), places=3)

    def test_bilinear_is_exact_on_a_linear_ramp(self):
        for lon, lat in [(WEST + 0.0123, SOUTH + 0.0271), (WEST + 0.0075, SOUTH + 0.0325), (WEST + 0.0325, SOUTH + 0.0325)]:
            got = dem.sample_bilinear(self.dem, lon, lat)
            self.assertIsNotNone(got)
            self.assertAlmostEqual(got, ramp_height(lon, lat), places=3)

    def test_hole_neighbourhood_is_nodata_not_invented(self):
        # Centre of the hole pixel: all four neighbours include the hole.
        lon = WEST + (HOLE[1] + 0.5) * SIZE / N
        lat = SOUTH + (HOLE[0] + 0.5) * SIZE / N
        self.assertIsNone(dem.sample_bilinear(self.dem, lon, lat))
        # A point far from the hole is still valid.
        self.assertIsNotNone(dem.sample_bilinear(self.dem, WEST + 0.005, SOUTH + 0.005))

    def test_outside_the_dem_is_nodata(self):
        self.assertIsNone(dem.sample_bilinear(self.dem, WEST - 0.01, SOUTH + 0.02))
        self.assertIsNone(dem.sample_bilinear(self.dem, WEST + 0.02, SOUTH + SIZE + 0.01))

    def test_metres_to_decimetres(self):
        self.assertEqual(dem.metres_to_decimetres(12.34), 123)
        self.assertEqual(dem.metres_to_decimetres(-5.64), -56)
        self.assertEqual(dem.metres_to_decimetres(None), -32768)
        self.assertEqual(dem.metres_to_decimetres(1e9), 32767)

    def test_resample_tile_is_33_by_33_with_edge_posts(self):
        bounds = {"west": WEST, "east": WEST + SIZE, "south": SOUTH, "north": SOUTH + SIZE}
        # Keep the post grid inside the no-data-free part of the fixture for the check.
        tile = {"west": WEST + 0.005, "east": WEST + 0.035, "south": SOUTH + 0.005, "north": SOUTH + 0.035}
        samples = dem.resample_tile(self.dem, tile)
        self.assertEqual(len(samples), 33)
        self.assertTrue(all(len(row) == 33 for row in samples))
        # South-west post (row 0, col 0) and north-east post (row 32, col 32).
        self.assertEqual(samples[0][0], round(ramp_height(tile["west"], tile["south"]) * 10))
        self.assertEqual(samples[32][32], round(ramp_height(tile["east"], tile["north"]) * 10))
        # Row 0 is the south edge: moving north increases height on this ramp.
        self.assertGreater(samples[32][0], samples[0][0])
        self.assertGreater(bounds["east"], tile["west"])

    def test_resample_tile_keeps_nodata_in_the_hole(self):
        # Tile that covers the hole: its no-data posts are exactly -32768, never a number.
        tile = {"west": WEST, "east": WEST + SIZE, "south": SOUTH, "north": SOUTH + SIZE}
        samples = dem.resample_tile(self.dem, tile)
        flat = [v for row in samples for v in row]
        self.assertIn(-32768, flat)
        self.assertTrue(all(v == -32768 or -32767 <= v <= 32767 for v in flat))

    def test_tile_round_trips_through_dtm1(self):
        tile = {"west": WEST + 0.005, "east": WEST + 0.035, "south": SOUTH + 0.005, "north": SOUTH + 0.035}
        samples = dem.resample_tile(self.dem, tile)
        out = Path(self._tmp.name) / "T_test.dtm"
        dtm.write_tile(out, "T_test", samples, bounds_wgs84=tile, bounds_mm=None, post_m=16.0, source="usgs_dem")
        back = dtm.read_tile(out)
        self.assertEqual(back["samples"], samples)

    def test_rejects_other_format(self):
        bad = Path(self._tmp.name) / "bad.json"
        header = json.loads(self.path.read_text(encoding="utf-8").splitlines()[0])
        header["format"] = "DEMR0"
        bad.write_text(json.dumps(header) + "\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            dem.load_dem(bad)


if __name__ == "__main__":
    unittest.main()
