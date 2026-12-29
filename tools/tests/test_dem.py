#!/usr/bin/env python3
"""DEM reader (step 5.2.3): DEMR1 JSON -> DTM1 tile samples, standard library.

The fixture is a 4x4 DEMR1 clip with a known ramp (height = col + 10*row
metres, row 0 south), so the bilinear resample onto tile posts has exact
expected decimetres. The real clipped DEM arrives from the runner
(step 5.2.2); nothing here needs rasterio or the network.

Run: python3 -m unittest tools/tests/test_dem.py
"""

import base64
import json
import math
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "terrain"))

import dem  # noqa: E402
import dtm  # noqa: E402

NODATA = -9999.0
# 4x4 cells of 1 degree over 0..4 degrees; centres at 0.5, 1.5, 2.5, 3.5.
BOUNDS = {"west": 0.0, "east": 4.0, "south": 0.0, "north": 4.0}
CENTRE_BOUNDS = {"west": 0.5, "east": 3.5, "south": 0.5, "north": 3.5}


def ramp():
    """Heights in metres, row 0 south: h = col + 10 * row."""
    return [[float(col + 10 * row) for col in range(4)] for row in range(4)]


def write_fixture(path: Path, samples, **overrides):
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
        "bounds_wgs84": BOUNDS,
        "post_lon_deg": 1.0,
        "post_lat_deg": 1.0,
        "post_m": 9.13,
        "samples_b64": base64.b64encode(struct.pack(f"<{len(flat)}f", *flat)).decode("ascii"),
    }
    header.update(overrides)
    path.write_text(json.dumps(header), encoding="utf-8")
    return path


def load_fixture(tmp: str, samples=None, **overrides):
    path = write_fixture(Path(tmp) / "pilot_dem.json", ramp() if samples is None else samples, **overrides)
    return dem.load_dem(path)


class LoadDemTest(unittest.TestCase):
    def test_decodes_south_to_north_float32(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = load_fixture(tmp)
        self.assertEqual(loaded["samples"][0], [0.0, 1.0, 2.0, 3.0])     # south edge
        self.assertEqual(loaded["samples"][3], [30.0, 31.0, 32.0, 33.0])  # north edge

    def test_bad_format_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                load_fixture(tmp, format="NOPE")

    def test_wrong_byte_order_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                load_fixture(tmp, byte_order="big")

    def test_truncated_samples_are_refused(self):
        samples = ramp()
        flat = [value for row in samples for value in row][:-1]  # one float short
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "short.json"
            write_fixture(path, samples,
                          samples_b64=base64.b64encode(struct.pack(f"<{len(flat)}f", *flat)).decode("ascii"))
            with self.assertRaises(ValueError):
                dem.load_dem(path)


class BilinearTest(unittest.TestCase):
    def test_exact_at_centres_and_midpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = load_fixture(tmp)
        self.assertEqual(dem.bilinear_at(loaded, 1.5, 0.5), 1.0)
        self.assertEqual(dem.bilinear_at(loaded, 2.5, 2.5), 22.0)
        self.assertEqual(dem.bilinear_at(loaded, 1.0, 1.0), 5.5)  # mean of 0, 1, 10, 11

    def test_outside_the_centres_is_no_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = load_fixture(tmp)
        self.assertIsNone(dem.bilinear_at(loaded, 0.0, 0.5))
        self.assertIsNone(dem.bilinear_at(loaded, 0.5, 4.0))

    def test_nodata_in_the_stencil_is_no_data(self):
        samples = ramp()
        samples[1][1] = NODATA
        with tempfile.TemporaryDirectory() as tmp:
            loaded = load_fixture(tmp, samples)
        self.assertIsNone(dem.bilinear_at(loaded, 1.0, 1.0))
        self.assertEqual(dem.bilinear_at(loaded, 3.5, 3.5), 33.0)  # far stencil untouched


class TileSamplesTest(unittest.TestCase):
    def test_33x33_resample_of_a_ramp_is_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = load_fixture(tmp)
        tile = dem.tile_samples(loaded, CENTRE_BOUNDS)
        self.assertEqual((len(tile), len(tile[0])), (33, 33))
        for r in range(33):
            lat = 0.5 + 3.0 * r / 32
            for c in range(33):
                lon = 0.5 + 3.0 * c / 32
                # Sample (col, row) sits at lon=0.5+col, lat=0.5+row with
                # h=col+10*row, so h(lon, lat) = lon + 10*lat - 5.5.
                expected = int(math.floor((lon + 10.0 * lat - 5.5) * 10.0 + 0.5))  # m -> dm, half up
                self.assertEqual(tile[r][c], expected, f"post col={c} row={r}")
        self.assertEqual(tile[0][0], 0)       # 0 m at the south-west centre
        self.assertEqual(tile[32][32], 330)   # 33 m at the north-east centre

    def test_posts_at_centres_reproduce_the_dem(self):
        samples = ramp()
        samples[1][1] = NODATA
        with tempfile.TemporaryDirectory() as tmp:
            loaded = load_fixture(tmp, samples)
        tile = dem.tile_samples(loaded, CENTRE_BOUNDS, columns=4, rows=4)
        expected = [[int(v * 10) if v != NODATA else dtm.NODATA for v in row] for row in samples]
        self.assertEqual(tile, expected)

    def test_tile_outside_the_dem_is_all_nodata(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = load_fixture(tmp)
        far = {"west": 10.0, "east": 11.0, "south": 10.0, "north": 11.0}
        tile = dem.tile_samples(loaded, far, columns=3, rows=3)
        self.assertEqual(tile, [[dtm.NODATA] * 3 for _ in range(3)])

    def test_rounding_and_clamp(self):
        # A 1x1 DEM whose only centre is (0.5, 0.5); a 1x1 tile there samples it exactly.
        centre = {"west": 0.5, "east": 0.6, "south": 0.5, "north": 0.6}
        with tempfile.TemporaryDirectory() as tmp:
            loaded = dem.load_dem(write_fixture(Path(tmp) / "one.json", [[-12.34]],
                                                columns=1, rows=1))
        self.assertEqual(dem.tile_samples(loaded, centre, columns=1, rows=1), [[-123]])

        with tempfile.TemporaryDirectory() as tmp:
            loaded = dem.load_dem(write_fixture(Path(tmp) / "high.json", [[10000.0]],
                                                columns=1, rows=1))
        tile = dem.tile_samples(loaded, centre, columns=1, rows=1)
        self.assertEqual(tile[0][0], 32767)  # clamped, never the nodata value


class WriteDemTileTest(unittest.TestCase):
    def test_writes_a_readable_dtm1_tile(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = load_fixture(tmp)
            path = Path(tmp) / "T_0_0.dtm"
            header = dem.write_dem_tile(path, loaded, "T_0_0", CENTRE_BOUNDS, post_m=16.0)
            tile = dtm.read_tile(path)
        self.assertEqual(header["source"], "usgs_dem")
        self.assertEqual(tile["header"]["tile_id"], "T_0_0")
        self.assertEqual(tile["header"]["post_m"], 16.0)
        self.assertEqual(tile["samples"], dem.tile_samples(loaded, CENTRE_BOUNDS))


if __name__ == "__main__":
    unittest.main()
