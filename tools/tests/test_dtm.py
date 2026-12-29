#!/usr/bin/env python3
"""DTM1 height tile round trip (step 5.1.4).

Writes a 33 x 33 tile of a known ramp, reads it back, checks every sample and
the header keys docs/tech/TERRAIN.md requires, checks that two writes of the
same samples are byte-identical, and checks that a corrupted body is refused.

Run: python3 -m unittest tools/tests/test_dtm.py
"""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "terrain"))

import dtm  # noqa: E402

COLUMNS = 33
ROWS = 33
BOUNDS_WGS84 = {"west": -77.0098, "east": -77.0044, "south": 38.8965, "north": 38.9010}
BOUNDS_MM = {"west": 323456000, "east": 323924000, "south": 4306980000, "north": 4307470000}


def ramp():
    """A ramp in decimetres: 0 at the south-west corner, 1 per column, 33 per row."""
    return [[row * COLUMNS + col for col in range(COLUMNS)] for row in range(ROWS)]


class HeightTileTest(unittest.TestCase):
    def test_every_sample_survives(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "T_8_3.dtm"
            header = dtm.write_tile(path, "T_8_3", ramp(), BOUNDS_WGS84, BOUNDS_MM, 14.625, "usgs_dem")
            tile = dtm.read_tile(path)

        self.assertEqual(header["format"], "DTM1")
        self.assertEqual(tile["header"]["tile_id"], "T_8_3")
        self.assertEqual(tile["header"]["columns"], COLUMNS)
        self.assertEqual(tile["header"]["rows"], ROWS)
        self.assertEqual(tile["samples"], ramp())
        self.assertEqual(tile["samples"][0][0], 0)                       # south-west corner
        self.assertEqual(tile["samples"][ROWS - 1][COLUMNS - 1], 1088)   # north-east corner

    def test_header_keys_from_the_spec(self):
        required = {
            "format", "version", "schema", "tile_id", "bounds_wgs84", "bounds_mm",
            "crs_data", "crs_local", "columns", "rows", "post_m", "sample_type",
            "unit", "nodata", "source", "body_length", "body_plain_length", "body_sha256",
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "T_0_0.dtm"
            dtm.write_tile(path, "T_0_0", ramp(), BOUNDS_WGS84, BOUNDS_MM)
            header = dtm.read_tile(path)["header"]
        missing = required - set(header)
        self.assertFalse(missing, f"header is missing {sorted(missing)}")
        self.assertEqual(header["sample_type"], "int16")
        self.assertEqual(header["unit"], "dm")
        self.assertEqual(header["crs_local"], "EPSG:32618")
        self.assertEqual(header["nodata"], -32768)

    def test_two_writes_are_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "a.dtm"
            second = Path(tmp) / "b.dtm"
            dtm.write_tile(first, "T_8_3", ramp(), BOUNDS_WGS84, BOUNDS_MM, 14.625, "usgs_dem")
            dtm.write_tile(second, "T_8_3", ramp(), BOUNDS_WGS84, BOUNDS_MM, 14.625, "usgs_dem")
            self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_corrupted_body_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "T_8_3.dtm"
            dtm.write_tile(path, "T_8_3", ramp(), BOUNDS_WGS84, BOUNDS_MM)
            raw = bytearray(path.read_bytes())
            raw[-1] ^= 0xFF
            path.write_bytes(bytes(raw))
            with self.assertRaises(ValueError):
                dtm.read_tile(path)

    def test_negative_heights_and_nodata_round_trip(self):
        samples = [[-250, -1, 0], [1, 25, dtm.NODATA]]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "edge.dtm"
            dtm.write_tile(path, "edge", samples)
            self.assertEqual(dtm.read_tile(path)["samples"], samples)

    def test_row_of_a_different_length_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.dtm"
            with self.assertRaises(ValueError):
                dtm.write_tile(path, "bad", [[1, 2], [3]])


if __name__ == "__main__":
    unittest.main()
