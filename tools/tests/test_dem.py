#!/usr/bin/env python3
"""DEM reader checks (step 5.2.3): DEMR1 fixture -> DTM1 tile.

Uses a small in-memory DEMR1 fixture (no real DEM is needed, and the runner's
clip is not in the sandbox). Covers: bilinear values on a known linear surface,
nodata propagation, outside-extent posts, the int16 range refusal, the header
and tile round trip through tools/terrain/dtm.py, byte-identical writes, a
refused wrong format, and the real config/terrain_grid.csv cell count.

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

WEST, SOUTH = -77.10, 38.80
STEP = 0.01  # degrees per source pixel
COLS, ROWS = 6, 6


def fixture_header(values, columns=COLS, rows=ROWS, west=WEST, south=SOUTH, step=STEP):
    body = struct.pack("<%df" % len(values), *values)
    return {
        "format": "DEMR1",
        "source": "usgs_dem",
        "source_sha256": "0" * 64,
        "columns": columns,
        "rows": rows,
        "bounds_wgs84": {
            "west": west,
            "east": west + columns * step,
            "south": south,
            "north": south + rows * step,
        },
        "nodata": -9999.0,
        "samples_b64": base64.b64encode(body).decode("ascii"),
    }


def linear_values(columns=COLS, rows=ROWS):
    # sample (c, r) holds 10 m per column and 3 m per row, row 0 south
    return [10.0 * c + 3.0 * r for r in range(rows) for c in range(columns)]


def expected_m(lon, lat, west=WEST, south=SOUTH, step=STEP):
    fx = (lon - west) / step - 0.5
    fy = (lat - south) / step - 0.5
    return 10.0 * fx + 3.0 * fy


CELL = {"west": -77.08, "east": -77.06, "south": 38.82, "north": 38.84}


class DemReaderTest(unittest.TestCase):
    def test_bilinear_matches_linear_surface_inside_the_samples(self):
        d = dem.Dem(fixture_header(linear_values()))
        for lon, lat in [(-77.075, 38.825), (-77.0712, 38.8371), (-77.0605, 38.8201)]:
            got = d.height_m(lon, lat)
            self.assertIsNotNone(got)
            self.assertAlmostEqual(got, expected_m(lon, lat), places=6)

    def test_cell_posts_are_written_as_decimetres_within_one_unit(self):
        d = dem.Dem(fixture_header(linear_values()))
        samples = dem.resample_tile(d, CELL)
        self.assertEqual(len(samples), dem.POSTS)
        self.assertTrue(all(len(row) == dem.POSTS for row in samples))
        for j in range(dem.POSTS):
            lat = CELL["south"] + (CELL["north"] - CELL["south"]) * j / (dem.POSTS - 1)
            for i in range(dem.POSTS):
                lon = CELL["west"] + (CELL["east"] - CELL["west"]) * i / (dem.POSTS - 1)
                self.assertLessEqual(abs(samples[j][i] - 10.0 * expected_m(lon, lat)), 1.0)

    def test_nodata_neighbour_makes_the_post_nodata(self):
        values = linear_values()
        hole_c, hole_r = 3, 3
        values[hole_r * COLS + hole_c] = -9999.0
        d = dem.Dem(fixture_header(values))
        hole_lon = WEST + (hole_c + 0.5) * STEP
        hole_lat = SOUTH + (hole_r + 0.5) * STEP
        self.assertIsNone(d.height_m(hole_lon, hole_lat))
        samples = dem.resample_tile(d, CELL)
        flat = [v for row in samples for v in row]
        self.assertIn(dem.NODATA_DM, flat)
        self.assertGreater(sum(1 for v in flat if v != dem.NODATA_DM), 0)
        self.assertNotEqual(samples[0][0], dem.NODATA_DM)  # far from the hole stays valid

    def test_cell_outside_the_window_is_all_nodata(self):
        d = dem.Dem(fixture_header(linear_values()))
        far = {"west": -70.0, "east": -69.99, "south": 30.0, "north": 30.01}
        flat = [v for row in dem.resample_tile(d, far) for v in row]
        self.assertTrue(all(v == dem.NODATA_DM for v in flat))

    def test_a_height_that_does_not_fit_int16_is_refused(self):
        values = linear_values()
        values[2 * COLS + 2] = 4000.0  # 40000 dm
        d = dem.Dem(fixture_header(values))
        with self.assertRaises(ValueError):
            dem.resample_tile(d, {"west": -77.075, "east": -77.065, "south": 38.825, "north": 38.835})

    def test_wrong_format_and_wrong_byte_count_are_refused(self):
        header = fixture_header(linear_values())
        header["format"] = "DEMR2"
        with self.assertRaises(ValueError):
            dem.Dem(header)
        header = fixture_header(linear_values())
        header["columns"] = COLS + 1
        with self.assertRaises(ValueError):
            dem.Dem(header)

    def test_tile_file_round_trips_and_is_byte_identical_on_rewrite(self):
        d = dem.Dem(fixture_header(linear_values()))
        with tempfile.TemporaryDirectory() as tmp:
            a = Path(tmp) / "a.dtm"
            b = Path(tmp) / "b.dtm"
            header = dem.write_cell_tile(d, "T_TEST", CELL, a)
            dem.write_cell_tile(d, "T_TEST", CELL, b)
            self.assertEqual(a.read_bytes(), b.read_bytes())
            tile = dtm.read_tile(a)
        self.assertEqual(tile["header"]["tile_id"], "T_TEST")
        self.assertEqual(tile["header"]["source"], "usgs_dem")
        self.assertEqual(tile["header"]["dem_sha256"], "0" * 64)
        self.assertEqual(tile["header"]["columns"], dem.POSTS)
        self.assertEqual(tile["header"]["rows"], dem.POSTS)
        self.assertEqual(tile["samples"], dem.resample_tile(d, CELL))
        self.assertEqual(tile["header"]["post_m"], header["post_m"])
        self.assertGreater(header["post_m"], 0.0)
        mm = tile["header"]["bounds_mm"]
        self.assertLess(mm["west"], mm["east"])
        self.assertLess(mm["south"], mm["north"])

    def test_grid_file_lists_the_pilot_cells(self):
        cells = dem.read_grid()
        self.assertEqual(len(cells), 40)
        self.assertIn("T_0_0", cells)
        self.assertLess(cells["T_0_0"]["west"], cells["T_0_0"]["east"])

    def test_header_json_is_plain_and_has_the_window_bounds(self):
        header = fixture_header(linear_values())
        self.assertEqual(json.loads(json.dumps(header))["format"], "DEMR1")
        d = dem.Dem(header)
        self.assertAlmostEqual(d.east, WEST + COLS * STEP)


if __name__ == "__main__":
    unittest.main()
