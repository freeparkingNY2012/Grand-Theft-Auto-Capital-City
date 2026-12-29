#!/usr/bin/env python3
"""Clip helpers for the DEM extractor (step 5.2.2).

The window maths and the summary are standard library only and always run.
The end-to-end GeoTIFF clip needs rasterio, which CI's stdlib-only test job
does not install, so that test skips when rasterio is missing (D-044).

Run: python3 -m unittest tools/tests/test_extract_dem.py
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
sys.path.insert(0, str(ROOT / "tools"))

import extract_dem  # noqa: E402

# A 1 degree wide, 0.5 degree tall north-up raster: 10 columns x 5 rows of
# 0.1 x 0.1 degree pixels, north-west corner at (-78.0, 39.5).
TRANSFORM = (0.1, 0.0, -78.0, 0.0, -0.1, 39.5)
WIDTH = 10
HEIGHT = 5
BOX = {"west": -77.93, "east": -77.72, "south": 39.03, "north": 39.12}

try:
    import numpy  # noqa: F401
    import rasterio  # noqa: F401
    HAVE_RASTERIO = True
except ImportError:  # pragma: no cover - depends on the environment
    HAVE_RASTERIO = False


class WindowTest(unittest.TestCase):
    def test_box_snaps_out_to_whole_pixels(self):
        col_off, row_off, columns, rows, snapped = extract_dem.window_for_box(
            BOX, TRANSFORM, WIDTH, HEIGHT)
        # west -77.93 is 0.7 px in from -78.0 -> col 0; east -77.72 -> 2.8 px -> col 3
        # north 39.12 is 3.8 px down from 39.5 -> row 3; south 39.03 -> 4.7 px -> row 5
        self.assertEqual((col_off, row_off, columns, rows), (0, 3, 3, 2))
        self.assertAlmostEqual(snapped["west"], -78.0)
        self.assertAlmostEqual(snapped["east"], -77.7)
        self.assertAlmostEqual(snapped["north"], 39.2)
        self.assertAlmostEqual(snapped["south"], 39.0)

    def test_box_outside_the_raster_is_refused(self):
        far = {"west": 10.0, "east": 11.0, "south": 10.0, "north": 11.0}
        with self.assertRaises(ValueError) as caught:
            extract_dem.window_for_box(far, TRANSFORM, WIDTH, HEIGHT)
        self.assertIn("does not overlap", str(caught.exception))

    def test_rotated_raster_is_refused(self):
        rotated = (0.1, 0.02, -78.0, 0.0, -0.1, 39.5)
        with self.assertRaises(ValueError) as caught:
            extract_dem.window_for_box(BOX, rotated, WIDTH, HEIGHT)
        self.assertIn("north-up", str(caught.exception))

    def test_clamped_to_the_raster_edges(self):
        edge = {"west": -78.05, "east": -77.95, "south": 39.45, "north": 39.55}
        col_off, row_off, columns, rows, snapped = extract_dem.window_for_box(
            edge, TRANSFORM, WIDTH, HEIGHT)
        self.assertEqual((col_off, row_off), (0, 0))
        self.assertEqual((columns, rows), (1, 1))
        self.assertAlmostEqual(snapped["west"], -78.0)
        self.assertAlmostEqual(snapped["north"], 39.5)


class SpacingAndSummaryTest(unittest.TestCase):
    def test_post_spacing_is_about_ten_metres_at_the_pilot_latitude(self):
        third_arcsecond = 0.0002777777777777778 / 3.0
        spacing = extract_dem.post_spacing_m(third_arcsecond, third_arcsecond, 38.89)
        # 1/3 arc second is about 9.3 m east-west and 9.2 m north-south at 38.89 N.
        self.assertAlmostEqual(spacing, 9.2, delta=0.5)

    def test_summary_skips_nodata_and_non_finite(self):
        values = [10.0, 20.0, extract_dem.NODATA_M, float("nan"), 30.0]
        count, low, high, mean = extract_dem.summarise(values)
        self.assertEqual(count, 3)
        self.assertEqual((low, high, mean), (10.0, 30.0, 20.0))

    def test_summary_of_nothing(self):
        self.assertEqual(extract_dem.summarise([extract_dem.NODATA_M]), (0, None, None, None))


@unittest.skipUnless(HAVE_RASTERIO, "rasterio is not installed (runner-only dependency, D-044)")
class GeoTiffClipTest(unittest.TestCase):
    def test_clip_writes_demr1_with_south_to_north_rows(self):
        import numpy
        import rasterio
        from rasterio.transform import from_origin

        with tempfile.TemporaryDirectory() as tmp:
            tif = Path(tmp) / "tile.tif"
            data = numpy.arange(WIDTH * HEIGHT, dtype="float32").reshape(HEIGHT, WIDTH)
            data[0, 0] = -9999.0  # a nodata pixel in the north-west corner
            with rasterio.open(
                tif, "w", driver="GTiff", width=WIDTH, height=HEIGHT, count=1,
                dtype="float32", crs="EPSG:4269", transform=from_origin(-78.0, 39.5, 0.1, 0.1),
                nodata=-9999.0,
            ) as dst:
                dst.write(data, 1)

            out = Path(tmp) / "pilot_dem.json"
            header = extract_dem.extract(tif, BOX, out)
            saved = json.loads(out.read_text(encoding="utf-8"))

        self.assertEqual(saved["format"], "DEMR1")
        self.assertEqual((saved["columns"], saved["rows"]), (3, 2))
        self.assertEqual(saved["row_order"], "south_to_north")
        self.assertEqual(saved["source_sha256"], header["source_sha256"])
        self.assertEqual(len(saved["source_sha256"]), 64)
        body = base64.b64decode(saved["samples_b64"])
        self.assertEqual(len(body), 3 * 2 * 4)
        values = struct.unpack("<6f", body)
        # the window is rows 3..5 (south half), flipped south to north:
        # source row 4 is [40..42], source row 3 is [30..32]
        self.assertEqual(values, (40.0, 41.0, 42.0, 30.0, 31.0, 32.0))
        self.assertEqual(saved["valid_samples"], 6)
        self.assertEqual(saved["min_m"], 30.0)
        self.assertEqual(saved["max_m"], 42.0)

    def test_nodata_survives_the_clip(self):
        import numpy
        import rasterio
        from rasterio.transform import from_origin

        box = {"west": -78.0, "east": -77.9, "south": 39.4, "north": 39.5}
        with tempfile.TemporaryDirectory() as tmp:
            tif = Path(tmp) / "tile.tif"
            data = numpy.full((HEIGHT, WIDTH), 5.0, dtype="float32")
            data[0, 0] = -9999.0
            with rasterio.open(
                tif, "w", driver="GTiff", width=WIDTH, height=HEIGHT, count=1,
                dtype="float32", crs="EPSG:4269", transform=from_origin(-78.0, 39.5, 0.1, 0.1),
                nodata=-9999.0,
            ) as dst:
                dst.write(data, 1)
            header = extract_dem.extract(tif, box, Path(tmp) / "out.json")

        self.assertEqual((header["columns"], header["rows"]), (1, 1))
        self.assertEqual(header["valid_samples"], 0)
        self.assertIsNone(header["min_m"])
        self.assertEqual(header["nodata"], extract_dem.NODATA_M)


if __name__ == "__main__":
    unittest.main()
