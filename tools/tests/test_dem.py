#!/usr/bin/env python3
"""Tests for tools/data/dem.py (step 5.2.3).

Fixtures are generated 1201x1201 tiles in a temp dir (2.9 MB each, not
committed): a west tile whose height is (col + row) and an east neighbour
whose height is 100000 + col, so bilinear and cross-tile values are
checkable by hand. Nodata corners are poked in per-test.
"""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "data"))

import dem  # noqa: E402

SIZE = dem.SIZE


def write_tile(path, fn):
    heights = [fn(r, c) for r in range(SIZE) for c in range(SIZE)]
    Path(path).write_bytes(struct.pack(f">{SIZE * SIZE}h", *heights))
    return heights


class DemTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        cls.west_values = write_tile(d / "N38W078.hgt", lambda r, c: r + c)
        write_tile(d / "N38W077.hgt", lambda r, c: 20000 + c)
        cls.dem = dem_module_dem(d)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_tile_sw_parsing(self):
        self.assertEqual(dem.tile_sw("N38W078.hgt"), (38.0, -78.0))
        self.assertEqual(dem.tile_sw("S05E012.hgt"), (-5.0, 12.0))
        self.assertIsNone(dem.tile_sw("readme.txt"))

    def test_bilinear_centre(self):
        # lon -77.5 -> fx=600; lat 38.5 -> fy=600; height = 600+600.
        self.assertAlmostEqual(self.dem.elevation(-77.5, 38.5), 1200.0)

    def test_cross_tile_edge(self):
        # Exactly on the shared edge lon=-77 the eastern tile (floor key)
        # answers from its west column: 20000 + 0.
        self.assertAlmostEqual(self.dem.elevation(-77.0, 38.5), 20000.0)
        # Just west of the edge the western tile answers: fy=600, fx~1199.
        self.assertAlmostEqual(self.dem.elevation(-77.0001, 38.5), 1799.88, places=1)

    def test_outside_returns_none(self):
        self.assertIsNone(self.dem.elevation(-75.9, 38.5))
        self.assertIsNone(self.dem.elevation(-77.5, 40.5))

    def test_nodata_corner_fallback(self):
        heights = list(self.west_values)
        heights[600 * SIZE + 601] = dem.NODATA  # one bilinear corner at centre-ish point
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "N38W078.hgt"
            p.write_bytes(struct.pack(f">{SIZE * SIZE}h", *heights))
            d = dem.Dem.from_dir(td)
            # Point nearest the nodata corner falls back to a valid corner.
            h = d.elevation(-77.4995, 38.4995)
            self.assertIsNotNone(h)
            self.assertNotEqual(h, dem.NODATA)


def dem_module_dem(directory):
    return dem.Dem.from_dir(directory)


if __name__ == "__main__":
    unittest.main()
