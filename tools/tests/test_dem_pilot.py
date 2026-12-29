#!/usr/bin/env python3
"""Tests for tools/data/dem_pilot.py (step 5.2.3).

Synthetic terrarium tiles only (labelled synthetic, D-016): small PNGs
written with tools/data/raster.py encoding known elevations, covering the
pilot box at zoom 15. Asserts the clipped grid shape and heights in
data/clean/dem.json, plus the exit-2 needs-data path. The real tiles come
from the runner (step 5.2.1); nothing here is map data.

Run: python3 -m unittest tools/tests/test_dem_pilot.py
"""

import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "data"))

import dem_pilot  # noqa: E402
from raster import Canvas, write_png  # noqa: E402

ZOOM = 15
PX = 256


def encode_terrarium(elev_m):
    v = elev_m + 32768.0
    r = int(v // 256)
    g = int(v % 256)
    b = int(round((v - int(v)) * 256))
    return (r, g, max(0, min(255, b)))


def write_tile(path, elev_m, overrides=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas = Canvas(PX, PX, background=encode_terrarium(elev_m), scale=1)
    for (x, y), e in (overrides or {}).items():
        canvas.set(x, y, encode_terrarium(e))
    write_png(path, canvas)


def expected_kept_pixels(box):
    """Independent copy of the pixel-centre clip, from the tile formulas."""
    n = PX * 2 ** ZOOM

    def lon_of(gx):
        return (gx + 0.5) / n * 360.0 - 180.0

    def lat_of(gy):
        return math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * (gy + 0.5) / n))))

    gx_from = int(math.floor((box["west"] + 180.0) / 360.0 * n))
    gx_to = int(math.floor((box["east"] + 180.0) / 360.0 * n))
    gy_from = int(math.floor((1.0 - math.log(math.tan(math.radians(box["north"])) + 1.0 / math.cos(math.radians(box["north"]))) / math.pi) / 2.0 * n))
    gy_to = int(math.floor((1.0 - math.log(math.tan(math.radians(box["south"])) + 1.0 / math.cos(math.radians(box["south"]))) / math.pi) / 2.0 * n))
    cols = [gx for gx in range(gx_from, gx_to + 1) if box["west"] <= lon_of(gx) <= box["east"]]
    rows = [gy for gy in range(gy_from, gy_to + 1) if box["south"] <= lat_of(gy) <= box["north"]]
    return cols, rows, lon_of, lat_of


class DemPilotTest(unittest.TestCase):
    def setUp(self):
        self.box = dem_pilot.load_box(ROOT / "config" / "pilot.yaml")
        self.tmp = tempfile.TemporaryDirectory()
        self.raw = Path(self.tmp.name) / "raw"
        self.out = Path(self.tmp.name) / "dem.json"

    def tearDown(self):
        self.tmpcleanup()

    def tmpcleanup(self):
        self.tmp.cleanup()

    def run_tool(self, raw_dir):
        return subprocess.run(
            [sys.executable, str(ROOT / "tools" / "data" / "dem_pilot.py"),
             "--pilot", "--raw-dir", str(raw_dir), "--out", str(self.out),
             "--zoom", str(ZOOM)],
            capture_output=True, text=True, timeout=120)

    def test_needs_data_exit_2(self):
        empty = Path(self.tmp.name) / "empty"
        empty.mkdir()
        result = self.run_tool(empty)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("no elevation tile", result.stderr)

    def test_clip_shape_and_heights(self):
        tiles = dem_pilot.tiles_for_box(self.box, ZOOM)
        self.assertTrue(tiles)
        elev_of = {}
        for tx, ty in tiles:
            elev = 120.0 + (tx % 5) * 3.0 + (ty % 3) * 10.0
            elev_of[(tx, ty)] = elev
            write_tile(self.raw / str(ZOOM) / str(tx) / f"{ty}.png", elev)
        # One known low pixel in the middle tile.
        mid_tx, mid_ty = tiles[len(tiles) // 2]
        write_tile(self.raw / str(ZOOM) / str(mid_tx) / f"{mid_ty}.png",
                   elev_of[(mid_tx, mid_ty)], overrides={(128, 128): -5.0})

        result = self.run_tool(self.raw)
        self.assertEqual(result.returncode, 0, result.stderr)
        grid = json.loads(self.out.read_text(encoding="utf-8"))

        cols, rows, _lon_of, _lat_of = expected_kept_pixels(self.box)
        self.assertEqual(grid["cols"], len(cols))
        self.assertEqual(grid["rows"], len(rows))
        self.assertEqual(len(grid["heights"]), len(cols) * len(rows))
        self.assertEqual(grid["src"], "DEM")

        for i, h in enumerate(grid["heights"]):
            gx = cols[i % len(cols)]
            gy = rows[i // len(cols)]
            tx, px = divmod(gx, PX)
            ty, py = divmod(gy, PX)
            if (tx, ty) == (mid_tx, mid_ty) and (px, py) == (128, 128):
                self.assertEqual(h, -5.0, f"index {i}")
            else:
                self.assertAlmostEqual(h, elev_of[(tx, ty)], places=2, msg=f"index {i}")


if __name__ == "__main__":
    unittest.main()
