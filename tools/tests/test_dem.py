#!/usr/bin/env python3
"""DEM reader tests (step 5.2.3) on a small synthetic DEMR1 fixture.

The fixture is a 5x4 grid: height = 10 + col + 10*row metres (rows stored
south->north), with one nodata cell. Expectations are computed by hand:
bilinear at pixel centres/deep inside, edge clamping, dm conversion and
nodata propagation. Synthetic test data only (D-016 pattern).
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

COLS, ROWS = 5, 4
BOUNDS = {"west": 0.0, "south": 0.0, "east": 5.0, "north": 4.0}
NODATA_M = -9999.0


def fixture_dem() -> dict:
    rows = []
    for r in range(ROWS):
        row = []
        for c in range(COLS):
            row.append(NODATA_M if (r, c) == (1, 1) else 10.0 + c + 10.0 * r)
        rows.append(row)
    flat = [v for row in rows for v in row]
    doc = {
        "format": "DEMR1", "source": "usgs_dem", "unit": "m",
        "sample_type": "float32", "byte_order": "little",
        "row_order": "south_to_north", "nodata": NODATA_M,
        "columns": COLS, "rows": ROWS, "bounds_wgs84": BOUNDS,
        "samples_b64": base64.b64encode(struct.pack(f"<{len(flat)}f", *flat)).decode(),
    }
    return {"header": doc, "samples_m": rows}


class DemTest(unittest.TestCase):
    def test_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dem.json"
            fixt = fixture_dem()
            path.write_text(json.dumps(fixt["header"]))
            loaded = dem.load_dem(path)
        self.assertEqual(loaded["samples_m"], fixt["samples_m"])

    def test_resample_dims_and_dm_conversion(self):
        samples = dem.resample_tile(fixture_dem(), BOUNDS)
        self.assertEqual(len(samples), 33)
        self.assertTrue(all(len(row) == 33 for row in samples))
        # SW corner post clamps to pixel (0,0) centre value 10 m -> 100 dm.
        self.assertEqual(samples[0][0], 100)
        # NE corner post -> pixel (4,3): 10 + 4 + 30 = 44 m -> 440 dm.
        self.assertEqual(samples[-1][-1], 440)

    def test_nodata_propagates_to_neighbours(self):
        samples = dem.resample_tile(fixture_dem(), BOUNDS)
        self.assertTrue(any(v == dtm.NODATA for row in samples for v in row))
        # Far corner away from the nodata cell stays valid.
        self.assertNotEqual(samples[-1][-1], dtm.NODATA)

    def test_write_and_read_tile(self):
        with tempfile.TemporaryDirectory() as tmp:
            dem_path = Path(tmp) / "dem.json"
            dem_path.write_text(json.dumps(fixture_dem()["header"]))
            out = Path(tmp) / "T_0_0.dtm"
            header = dem.dem_to_tile(dem_path, "T_0_0", BOUNDS, out)
            tile = dtm.read_tile(out)
        self.assertEqual((header["columns"], header["rows"]), (33, 33))
        self.assertEqual(header["unit"], "dm")
        self.assertEqual(header["nodata"], -32768)
        self.assertEqual(tile["samples"][0][0], 100)
        self.assertEqual(tile["samples"][-1][-1], 440)

    def test_bad_format_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text(json.dumps({"format": "NOPE"}))
            with self.assertRaises(ValueError):
                dem.load_dem(path)


if __name__ == "__main__":
    unittest.main()
