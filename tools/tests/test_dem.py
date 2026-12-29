"""Tests for tools/terrain/dem.py on a hand-written DEMR1 fixture.

The fixture is a 6x4 DEMR1 JSON (the format tools/terrain/extract_dem.py
writes on a runner, decision D-044 on main): 1-degree posts, snapped bounds
west -78, east -72, south 36, north 40, so sample centres sit at
lon -77.5..-72.5, lat 36.5..39.5. Values are stored south->north as
100 + col + 10 * (3 - row_s2n) so the northmost row reads 100..105; the
sample at (col 2, lat 38.5) is nodata -9999.0.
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

WIDTH = 6
HEIGHT = 4
NODATA_M = -9999.0


def fixture_values_s2n():
    rows = []
    for r in range(HEIGHT):  # r=0 is southernmost (lat 36.5)
        north_index = (HEIGHT - 1) - r
        rows.append([float(100 + c + 10 * north_index) for c in range(WIDTH)])
    rows[2][2] = NODATA_M  # lat 38.5, lon -75.5
    return rows


def build_demr1():
    values = fixture_values_s2n()
    flat = [v for row in values for v in row]
    body = struct.pack("<" + "f" * len(flat), *flat)
    header = {
        "format": "DEMR1",
        "source": "usgs_dem",
        "crs": "EPSG:4269",
        "unit": "m",
        "nodata": NODATA_M,
        "columns": WIDTH,
        "rows": HEIGHT,
        "bounds_wgs84": {"west": -78.0, "east": -72.0, "south": 36.0, "north": 40.0},
        "post_lon_deg": 1.0,
        "post_lat_deg": 1.0,
        "samples_b64": base64.b64encode(body).decode("ascii"),
    }
    return json.dumps(header)


class TestDemReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dem_path = Path(cls.tmp.name) / "fixture.json"
        cls.dem_path.write_text(build_demr1(), encoding="utf-8")
        cls.grid = dem.read_demr1(cls.dem_path)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_reads_dimensions_and_bounds(self):
        self.assertEqual((self.grid.columns, self.grid.rows), (WIDTH, HEIGHT))
        self.assertEqual((self.grid.west, self.grid.south), (-78.0, 36.0))
        self.assertEqual(self.grid.nodata_m, NODATA_M)
        self.assertEqual(self.grid.values[0][0], 130.0)  # southernmost row
        self.assertEqual(self.grid.values[3][5], 105.0)  # northernmost

    def test_elevation_at_sample_centre(self):
        # col 2 centre lon -75.5, northmost row centre lat 39.5 -> 102
        self.assertAlmostEqual(self.grid.elevation_at(-75.5, 39.5), 102.0)

    def test_bilinear_midpoint(self):
        # halfway between col0 (100) and col1 (101) on the northmost row
        self.assertAlmostEqual(self.grid.elevation_at(-77.0, 39.5), 100.5)

    def test_nodata_centre_is_none(self):
        self.assertIsNone(self.grid.elevation_at(-75.5, 38.5))

    def test_nodata_corner_renormalised(self):
        # midway between nodata (col2) and col3=113 on the lat 38.5 row
        self.assertAlmostEqual(self.grid.elevation_at(-75.0, 38.5), 113.0)

    def test_outside_is_none(self):
        self.assertIsNone(self.grid.elevation_at(-80.0, 39.5))
        self.assertIsNone(self.grid.elevation_at(-75.5, 45.0))

    def test_bad_format_refused(self):
        bad = Path(self.tmp.name) / "bad.json"
        bad.write_text(json.dumps({"format": "NOPE"}), encoding="utf-8")
        with self.assertRaises(dem.DemError):
            dem.read_demr1(bad)

    def test_tile_samples_decimetres_and_nodata(self):
        bounds = {"west": -77.5, "east": -72.5, "south": 36.5, "north": 39.5}
        samples = dem.dem_to_tile_samples(self.grid, bounds, columns=6, rows=4)
        self.assertEqual(len(samples), 4)
        # row 0 is south (lat 36.5), col 0 west (lon -77.5)
        self.assertEqual(samples[0][0], 130 * 10)
        self.assertEqual(samples[3][5], 105 * 10)
        # lat 38.5 is samples row 2; col 2 is nodata
        self.assertEqual(samples[2][2], dem.NODATA_DM)

    def test_write_dtm_tile_round_trip(self):
        bounds = {"west": -77.5, "east": -72.5, "south": 36.5, "north": 39.5}
        out = Path(self.tmp.name) / "sub" / "T_0_0.dtm"
        header = dem.write_dtm_tile(self.dem_path, out, "T_0_0", bounds, 16.0,
                                    columns=6, rows=4)
        self.assertEqual(header["tile_id"], "T_0_0")
        self.assertEqual(header["source"], "usgs_dem")
        self.assertEqual(header["unit"], "dm")
        self.assertEqual(header["nodata"], -32768)
        tile = dtm.read_tile(out)
        self.assertEqual(tile["samples"][0][0], 1300)
        self.assertEqual(tile["samples"][2][2], -32768)


if __name__ == "__main__":
    unittest.main()
