#!/usr/bin/env python3
"""DEM reader (step 5.2.3).

Builds small DEMR1 fixtures (the format ``tools/terrain/extract_dem.py``
writes: JSON header + base64 little-endian float32 metres, south-to-north
rows, nodata -9999.0) and checks the stdlib reader in ``tools/terrain/dem.py``:

- decode_dem reads the grid, maps nodata / non-finite to None;
- resample_tile bilinearly interpolates a linear ramp exactly (corners and
  centre), converts metres to decimetres, and keeps nodata as -32768;
- a nodata hole and a target outside the DEM both become nodata;
- dem_to_tile writes a DTM1 tile that ``dtm.read_tile`` reads back with the
  same samples and the right header (nodata -32768, unit dm, 33 x 33).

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

import dtm  # noqa: E402
import dem  # noqa: E402

NODATA_M = -9999.0
POST_LON = 0.1
POST_LAT = 0.1
WEST = -77.0
SOUTH = 38.0


def ramp_values(columns, rows):
    """h(col, row) = row * 10 + col * 5 metres, a bilinear ramp."""
    return [[row * 10 + col * 5 for col in range(columns)] for row in range(rows)]


def make_header(columns, rows, values, nodata=NODATA_M):
    """Build a DEMR1 header dict from a 2D list of metres (None = nodata)."""
    flat = []
    for row in values:
        for value in row:
            flat.append(struct.pack("<f", nodata if value is None else float(value)))
    body = b"".join(flat)
    return {
        "format": "DEMR1",
        "source": "test",
        "crs": "EPSG:4326",
        "unit": "m",
        "sample_type": "float32",
        "byte_order": "little",
        "row_order": "south_to_north",
        "nodata": nodata,
        "columns": columns,
        "rows": rows,
        "bounds_wgs84": {
            "west": WEST,
            "east": WEST + columns * POST_LON,
            "south": SOUTH,
            "north": SOUTH + rows * POST_LAT,
        },
        "post_lon_deg": POST_LON,
        "post_lat_deg": POST_LAT,
        "post_m": 10.0,
        "samples_b64": base64.b64encode(body).decode("ascii"),
    }


def write_dem(path, header):
    Path(path).write_text(json.dumps(header, sort_keys=True, separators=(",", ":")) + "\n",
                          encoding="utf-8")


class DecodeDemTest(unittest.TestCase):
    def test_reads_grid_and_marks_nodata(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pilot_dem.json"
            values = ramp_values(4, 3)
            values[1][1] = None  # a hole
            write_dem(path, make_header(4, 3, values))
            decoded = dem.decode_dem(path)

        header, samples = decoded["header"], decoded["samples"]
        self.assertEqual(header["format"], "DEMR1")
        self.assertEqual((header["columns"], header["rows"]), (4, 3))
        self.assertEqual(len(samples), 3)
        self.assertEqual(len(samples[0]), 4)
        # metres, south-to-north rows
        self.assertEqual(samples[0][0], 0.0)
        self.assertEqual(samples[0][3], 15.0)
        self.assertEqual(samples[2][3], 35.0)
        # the hole is None, not a number
        self.assertIsNone(samples[1][1])

    def test_refuses_non_demr1(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text(json.dumps({"format": "OTHER", "columns": 1, "rows": 1,
                                        "nodata": NODATA_M, "samples_b64": "AAA="}),
                            encoding="utf-8")
            with self.assertRaises(ValueError) as caught:
                dem.decode_dem(path)
        self.assertIn("DEMR1", str(caught.exception))


class ResampleTest(unittest.TestCase):
    def test_ramp_is_exact_and_scaled_to_decimetres(self):
        # A bilinear ramp interpolated bilinearly is exact. Tile = DEM bounds,
        # 33 x 33 posts. Corner and centre posts are checked against the ramp.
        values = ramp_values(4, 3)
        dem_decoded = {"header": make_header(4, 3, values), "samples": values}
        bounds = {"west": WEST, "east": WEST + 4 * POST_LON,
                  "south": SOUTH, "north": SOUTH + 3 * POST_LAT}
        out = dem.resample_tile(dem_decoded, bounds, 33, 33)

        self.assertEqual((len(out), len(out[0])), (33, 33))
        # south-west corner -> pixel (0,0) = 0 m -> 0 dm
        self.assertEqual(out[0][0], 0)
        # north-east corner -> pixel (3,2) = 35 m -> 350 dm (edge clamped)
        self.assertEqual(out[32][32], 350)
        # centre post: fx_c = 0.125*16 - 0.5 = 1.5, fy_c = 0.09375*16 - 0.5 = 1.0
        # h = 1.0*10 + 1.5*5 = 17.5 m -> 175 dm
        self.assertEqual(out[16][16], 175)

    def test_constant_height_scales_to_decimetres(self):
        values = [[12.3 for _ in range(4)] for _ in range(3)]
        dem_decoded = {"header": make_header(4, 3, values), "samples": values}
        bounds = {"west": WEST, "east": WEST + 4 * POST_LON,
                  "south": SOUTH, "north": SOUTH + 3 * POST_LAT}
        out = dem.resample_tile(dem_decoded, bounds, 33, 33)
        self.assertEqual(out[0][0], 123)
        self.assertEqual(out[32][32], 123)

    def test_nodata_hole_becomes_nodata(self):
        # Pixel (1, 1) is nodata. Posts whose bilinear corners include it read
        # -32768. Post (col=16, row=21): fx_c = 1.5 (in [1,2]), fy_c ~ 1.5
        # (in [1,2]) -> corners (1,1),(2,1),(1,2),(2,2), one of which is None.
        values = ramp_values(4, 3)
        values[1][1] = None
        dem_decoded = {"header": make_header(4, 3, values), "samples": values}
        bounds = {"west": WEST, "east": WEST + 4 * POST_LON,
                  "south": SOUTH, "north": SOUTH + 3 * POST_LAT}
        out = dem.resample_tile(dem_decoded, bounds, 33, 33)
        self.assertEqual(out[21][16], dem.NODATA_DM)
        # a post far from the hole (the north-east corner) still reads a height
        self.assertEqual(out[32][32], 350)

    def test_target_outside_the_dem_is_nodata(self):
        # Tile shifted half a pixel west of the DEM: its west column is outside.
        values = ramp_values(4, 3)
        dem_decoded = {"header": make_header(4, 3, values), "samples": values}
        bounds = {"west": WEST - 0.1, "east": WEST + 4 * POST_LON - 0.1,
                  "south": SOUTH, "north": SOUTH + 3 * POST_LAT}
        out = dem.resample_tile(dem_decoded, bounds, 33, 33)
        self.assertEqual(out[0][0], dem.NODATA_DM)
        # the east edge of this shifted tile still lands inside the DEM
        self.assertNotEqual(out[0][32], dem.NODATA_DM)


class DemToTileTest(unittest.TestCase):
    def test_writes_dtm1_and_round_trips(self):
        with tempfile.TemporaryDirectory() as tmp:
            dem_path = Path(tmp) / "pilot_dem.json"
            values = ramp_values(4, 3)
            write_dem(dem_path, make_header(4, 3, values))
            tile_path = Path(tmp) / "T_0_0.dtm"
            bounds = {"west": WEST, "east": WEST + 4 * POST_LON,
                      "south": SOUTH, "north": SOUTH + 3 * POST_LAT}
            bounds_mm = {"west": 323456000, "east": 323924000,
                         "south": 4306980000, "north": 4307470000}
            header = dem.dem_to_tile(dem_path, "T_0_0", bounds, bounds_mm,
                                     dem.tile_post_m(bounds), "usgs_dem", tile_path)
            tile = dtm.read_tile(tile_path)
            decoded = dem.decode_dem(dem_path)
            expected = dem.resample_tile(decoded, bounds, 33, 33)

        # header contract
        self.assertEqual(header["format"], "DTM1")
        self.assertEqual(header["tile_id"], "T_0_0")
        self.assertEqual((header["columns"], header["rows"]), (33, 33))
        self.assertEqual(header["nodata"], -32768)
        self.assertEqual(header["unit"], "dm")
        # the written samples equal a direct resample
        self.assertEqual(tile["samples"], expected)
        # and the DTM1 reader's own nodata check is consistent
        self.assertEqual(tile["header"]["nodata"], dem.NODATA_DM)

    def test_post_m_is_the_cell_spacing(self):
        import math

        bounds = {"west": WEST, "east": WEST + 4 * POST_LON,
                  "south": SOUTH, "north": SOUTH + 3 * POST_LAT}
        # mean cell edge in metres / 32 intervals
        lat_mid = (SOUTH + (SOUTH + 3 * POST_LAT)) / 2.0
        width_m = 4 * POST_LON * 111320.0 * math.cos(math.radians(lat_mid))
        height_m = 3 * POST_LAT * 110574.0
        self.assertAlmostEqual(dem.tile_post_m(bounds), (width_m + height_m) / 2.0 / 32.0,
                               places=6)
        self.assertGreater(dem.tile_post_m(bounds), 0.0)


if __name__ == "__main__":
    unittest.main()
