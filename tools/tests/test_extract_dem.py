#!/usr/bin/env python3
"""Tests for tools/terrain/extract_dem.py (backlog 5.2.2): the pilot-box
clip window math, the minimal GeoTIFF writer round-trip through the
tools/data/elevation.py reader, and the CLI evidence lines.

Run: python3 -m unittest tools.tests.test_extract_dem
"""

import hashlib
import struct
import sys
import tempfile
import unittest
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "data"))
sys.path.insert(0, str(ROOT / "tools" / "terrain"))

import elevation  # noqa: E402
import extract_dem  # noqa: E402


def _f32(v):
    return struct.unpack("f", struct.pack("f", v))[0]


def _dem():
    # 12x10 float32 grid, tie (-77.0, 39.0) NW corner, 0.001 deg/px.
    # Value at (r, c) = r*100 + c, with one nodata cell.
    rows = []
    for r in range(10):
        row = array("f", [float(r * 100 + c) for c in range(12)])
        rows.append(row)
    rows[4][6] = -32768.0
    return elevation.DemGrid(12, 10, rows, -77.0, 39.0, 0.001, 0.001, nodata=-32768.0)


class TestClip(unittest.TestCase):
    def test_window_and_values(self):
        dem = _dem()
        # Centres: lon(c) = -77 + (c+.5)*.001, lat(r) = 39 - (r+.5)*.001.
        # Box -> cols 5..8, rows 3..5 (derived from the centre formula).
        clipped = extract_dem.clip_grid(dem, -76.995, 38.994, -76.991, 38.997)
        self.assertEqual((clipped.width, clipped.height), (4, 3))
        self.assertAlmostEqual(clipped.tie_x, -76.995, places=9)
        self.assertAlmostEqual(clipped.tie_y, 38.997, places=9)
        for r in range(3):
            for c in range(4):
                self.assertEqual(float(clipped.rows[r][c]), float(dem.rows[r + 3][c + 5]))

    def test_nodata_preserved(self):
        dem = _dem()
        clipped = extract_dem.clip_grid(dem, -76.995, 38.994, -76.991, 38.997)
        self.assertEqual(clipped.nodata, -32768.0)
        # Source nodata cell (4, 6) is inside this window -> (1, 1).
        self.assertEqual(float(clipped.rows[1][1]), -32768.0)

    def test_empty_window_rejected(self):
        dem = _dem()
        with self.assertRaises(ValueError):
            extract_dem.clip_grid(dem, -76.0, 39.5, -75.999, 39.501)


class TestWriterRoundTrip(unittest.TestCase):
    def test_write_then_read(self):
        dem = _dem()
        clipped = extract_dem.clip_grid(dem, -76.995, 38.994, -76.991, 38.997)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "clip.tif"
            extract_dem.write_tiff_float(path, clipped, rows_per_strip=2)
            back = elevation.read_tiff_float(path)
        self.assertEqual((back.width, back.height), (4, 3))
        self.assertAlmostEqual(back.tie_x, clipped.tie_x, places=9)
        self.assertAlmostEqual(back.tie_y, clipped.tie_y, places=9)
        self.assertEqual(back.nodata, -32768.0)
        for r in range(3):
            for c in range(4):
                self.assertEqual(float(back.rows[r][c]), _f32(float(clipped.rows[r][c])))


class TestCli(unittest.TestCase):
    def test_end_to_end(self):
        dem = _dem()
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            src = td / "src.tif"
            extract_dem.write_tiff_float(src, dem)
            (td / "pilot.yaml").write_text(
                "name: t\nbounds_wgs84:\n  west: -76.9950\n  east: -76.9910\n"
                "  south: 38.9940\n  north: 38.9970\n"
            )
            out = td / "usgs_dem_pilot.tif"
            sha_file = td / "sha256.txt"
            sha_file.write_text("")
            rc = extract_dem.main(
                [
                    "--dem", str(src),
                    "--out", str(out),
                    "--pilot", str(td / "pilot.yaml"),
                    "--sha-file", str(sha_file),
                ]
            )
            self.assertEqual(rc, 0)
            clipped = elevation.read_tiff_float(out)
            self.assertEqual((clipped.width, clipped.height), (4, 3))
            lines = sha_file.read_text().splitlines()
            self.assertTrue(any("extract_dem samples 11 (4x3)" in l for l in lines), lines)
            digest = hashlib.sha256(out.read_bytes()).hexdigest()
            self.assertTrue(any(l.startswith(digest) for l in lines), lines)

    def test_missing_dem_is_error(self):
        with tempfile.TemporaryDirectory() as td:
            rc = extract_dem.main(
                ["--dem", str(Path(td) / "nope.tif"), "--sha-file", ""]
            )
            self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
