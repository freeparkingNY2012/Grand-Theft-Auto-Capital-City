#!/usr/bin/env python3
"""DEM reader: DEMR1 clip -> DTM1 samples (step 5.2.3).

A small synthetic DEMR1 clip is written in the test (a 4 x 3 grid of a known
ramp, in metres) and read back through `tools/terrain/dem.py`. The tests cover:
every sample survives with the right grid shape; bilinear interpolation at a
post between two source columns/rows; decimetre rounding; nodata kept as
-32768 and never interpolated over; a post on a nodata corner is nodata; and
`write_tile_from_dem` writes a DTM1 file that `dtm.read_tile` reads back with
the same samples.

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
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "terrain"))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import dem  # noqa: E402
import dtm  # noqa: E402

# A 4 x 3 clip over a 0.04 x 0.03 degree box, so each pixel is 0.01 degree.
# Bounds are pixel edges; the samples are pixel centres.
BOX = {"west": -77.04, "east": -77.00, "south": 38.88, "north": 38.91}
COLUMNS = 4
ROWS = 3
NODATA_M = -9999.0


def write_demr1(path: Path, samples, columns=COLUMNS, rows=ROWS,
                bounds=BOX, nodata=NODATA_M, source="usgs_dem") -> None:
    """samples[row][col] in metres, row 0 south (the DEMR1 order)."""
    flat = [float(v) for row in samples for v in row]
    body = struct.pack(f"<{columns * rows}f", *flat)
    header = {
        "format": "DEMR1",
        "source": source,
        "source_sha256": "c" * 64,
        "crs": "EPSG:4269",
        "unit": "m",
        "sample_type": "float32",
        "byte_order": "little",
        "row_order": "south_to_north",
        "nodata": nodata,
        "columns": columns,
        "rows": rows,
        "bounds_wgs84": dict(bounds),
        "samples_b64": base64.b64encode(body).decode("ascii"),
    }
    path.write_text(json.dumps(header, sort_keys=True) + "\n", encoding="utf-8")


def ramp(columns=COLUMNS, rows=ROWS):
    """Metres: value = 10 + col + 2*row (so 10..18 over a 4 x 3 grid)."""
    return [[10.0 + col + 2.0 * row for col in range(columns)] for row in range(rows)]


def tile_bounds(lon0, lat0, lon1, lat1):
    return {"west": lon0, "east": lon1, "south": lat0, "north": lat1}


class LoadTest(unittest.TestCase):
    def test_load_reads_grid_and_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pilot_dem.json"
            write_demr1(path, ramp())
            loaded = dem.load_dem(path)
        self.assertEqual(loaded["columns"], COLUMNS)
        self.assertEqual(loaded["rows"], ROWS)
        self.assertEqual(loaded["header"]["format"], "DEMR1")
        self.assertEqual(loaded["header"]["source_sha256"], "c" * 64)
        self.assertEqual(len(loaded["samples"]), COLUMNS * ROWS)
        # row 0 south: the first sample is the south-west corner, 10 m
        self.assertEqual(loaded["samples"][0], 10.0)
        # row 1 south: starts at 12 m
        self.assertEqual(loaded["samples"][COLUMNS], 12.0)

    def test_wrong_format_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.json"
            write_demr1(path, ramp())
            text = path.read_text(encoding="utf-8").replace('"DEMR1"', '"DTM1"')
            path.write_text(text, encoding="utf-8")
            with self.assertRaises(ValueError):
                dem.load_dem(path)

    def test_truncated_body_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.json"
            write_demr1(path, ramp())
            data = json.loads(path.read_text(encoding="utf-8"))
            data["samples_b64"] = base64.b64encode(b"\0" * 4).decode("ascii")
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ValueError):
                dem.load_dem(path)


class ResampleTest(unittest.TestCase):
    def _load(self, samples, tmp):
        path = Path(tmp) / "pilot_dem.json"
        write_demr1(path, samples)
        return dem.load_dem(path)

    def test_post_on_a_source_centre_reads_that_sample_rounded_to_dm(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = self._load(ramp(), tmp)
        # One post per source pixel centre: the 4 x 3 grid itself.
        samples, valid = dem.resample_tile(loaded, BOX, columns=COLUMNS, rows=ROWS)
        self.assertEqual(valid, COLUMNS * ROWS)
        # source row 2 (north) col 3: 10 + 3 + 2*2 = 17 m -> 170 dm
        self.assertEqual(samples[2][3], 170)
        self.assertEqual(samples[0][0], 100)

    def test_bilinear_between_two_source_columns(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = self._load(ramp(), tmp)
        # A tile whose west edge is the 0.005 deg midpoint of pixel 0..1, one
        # post (33 columns across 0.01 deg would straddle 1 pixel: use a
        # 2-column tile so the single interior post sits on a midpoint).
        # 3 posts over the span from centre 0 (-77.035) to centre 1 (-77.025).
        bounds = tile_bounds(-77.035, 38.885, -77.025, 38.885)
        samples, valid = dem.resample_tile(loaded, bounds, columns=3, rows=1)
        # first post: source centre 0 -> 10 m = 100 dm
        self.assertEqual(samples[0][0], 100)
        # middle post: midpoint between 10 and 11 m -> 10.5 m = 105 dm
        self.assertEqual(samples[0][1], 105)
        # last post: source centre 1 -> 11 m = 110 dm
        self.assertEqual(samples[0][2], 110)
        self.assertEqual(valid, 3)

    def test_rounding_from_metres_to_decimetres(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Posts on the four source centres, values in 0.01 m so rounding is
            # exercised without sitting on a .5 midpoint (float32 storage makes
            # midpoints ambiguous): 10.04 -> 100, 10.06 -> 101, 10.02 -> 100,
            # 10.09 -> 101 decimetres.
            samples = [
                [10.04, 10.06, 10.02, 10.09],
                [12.0, 12.0, 12.0, 12.0],
                [14.0, 14.0, 14.0, 14.0],
            ]
            loaded = self._load(samples, tmp)
            out, _ = dem.resample_tile(
                loaded, tile_bounds(-77.035, 38.885, -77.005, 38.885), columns=4, rows=1)
        self.assertEqual(out[0], [100, 101, 100, 101])

    def test_nodata_corner_makes_the_post_nodata(self):
        with tempfile.TemporaryDirectory() as tmp:
            samples = ramp()
            samples[0][0] = NODATA_M  # south-west source pixel is nodata
            loaded = self._load(samples, tmp)
        # A 2x2 post grid on the pixel centres: the south-west post must be
        # nodata, the other three real.
        bounds = tile_bounds(-77.035, 38.885, -77.025, 38.895)
        out, valid = dem.resample_tile(loaded, bounds, columns=2, rows=2)
        self.assertEqual(out[0][0], dtm.NODATA)
        self.assertEqual(valid, 3)
        # a post that interpolates from the nodata corner is nodata too
        bounds_mid = tile_bounds(-77.035, 38.885, -77.025, 38.885)
        out2, _ = dem.resample_tile(loaded, bounds_mid, columns=3, rows=1)
        self.assertEqual(out2[0][0], dtm.NODATA)
        self.assertEqual(out2[0][1], dtm.NODATA)  # midpoint uses the nodata corner
        self.assertEqual(out2[0][2], 110)

    def test_post_outside_the_clip_is_nodata(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = self._load(ramp(), tmp)
        # A tile entirely east of the clip: every post is outside -> nodata.
        outside = tile_bounds(-76.90, 38.885, -76.88, 38.895)
        out, valid = dem.resample_tile(loaded, outside, columns=3, rows=3)
        self.assertEqual(valid, 0)
        self.assertTrue(all(v == dtm.NODATA for row in out for v in row))
        # A post half a pixel beyond the clip's outer edge (west of the first
        # sample centre, which is at -77.035) must not be invented by clamping.
        edge_post = tile_bounds(-77.045, 38.885, -77.045, 38.885)
        out_edge, valid_edge = dem.resample_tile(loaded, edge_post, columns=1, rows=1)
        self.assertEqual(valid_edge, 0)
        self.assertEqual(out_edge[0][0], dtm.NODATA)


class TileWriteTest(unittest.TestCase):
    def test_write_tile_from_dem_round_trips_through_dtm(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pilot_dem.json"
            write_demr1(path, ramp())
            loaded = dem.load_dem(path)
            bounds = tile_bounds(-77.035, 38.885, -77.025, 38.895)
            out = Path(tmp) / "T_0_0.dtm"
            result = dem.write_tile_from_dem(loaded, "T_0_0", bounds, out, columns=33, rows=33)
            tile = dtm.read_tile(out)
        header = tile["header"]
        self.assertEqual(header["format"], "DTM1")
        self.assertEqual(header["tile_id"], "T_0_0")
        self.assertEqual(header["source"], "usgs_dem")
        self.assertEqual(header["sample_type"], "int16")
        self.assertEqual(header["unit"], "dm")
        self.assertEqual(header["nodata"], -32768)
        self.assertEqual((header["columns"], header["rows"]), (33, 33))
        self.assertEqual(header["dem_source_sha256"], "c" * 64)
        self.assertEqual(len(tile["samples"]), 33)
        self.assertEqual(len(tile["samples"][0]), 33)
        self.assertGreater(result["valid"], 0)
        # the ramp rises north and east within the clip
        self.assertGreater(tile["samples"][32][32], tile["samples"][0][0])
        # bounds_mm is four projected corners, not SW/NE only
        self.assertLess(header["bounds_mm"]["west"], header["bounds_mm"]["east"])
        self.assertLess(header["bounds_mm"]["south"], header["bounds_mm"]["north"])

    def test_read_grid_parses_the_terrain_grid_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            grid_path = Path(tmp) / "terrain_grid.csv"
            grid_path.write_text(
                "tile_id,west,south,east,north\n"
                "T_0_0,-77.0530,38.8830,-77.0380,38.8925\n"
                "T_1_0,-77.0380,38.8830,-77.0230,38.8925\n",
                encoding="utf-8")
            grid = dem.read_grid(grid_path)
        self.assertEqual(sorted(grid), ["T_0_0", "T_1_0"])
        self.assertAlmostEqual(grid["T_1_0"]["west"], -77.0380)
        self.assertAlmostEqual(grid["T_0_0"]["north"], 38.8925)

    def test_post_spacing_of_a_512m_tile_is_about_sixteen_metres(self):
        bounds = tile_bounds(-77.0098, 38.8965, -77.0044, 38.9010)
        spacing = dem.post_spacing_m(bounds, 33, 33)
        self.assertGreater(spacing, 14.0)
        self.assertLess(spacing, 16.0)


if __name__ == "__main__":
    unittest.main()
