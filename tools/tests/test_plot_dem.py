#!/usr/bin/env python3
"""Pilot elevation picture and statistics (step 5.2.4), on a synthetic DEMR1 fixture (D-016).

Checks: the PNG signature and size; north at the top; nodata drawn black and
kept out of min/max/mean; the printed min, max and mean match the samples.

Run: python3 -m unittest tools/tests/test_plot_dem.py
"""

import base64
import io
import contextlib
import json
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "terrain"))

import dem  # noqa: E402
import plot_dem  # noqa: E402

COLS = 4
ROWS = 3
BOUNDS = {"west": -77.04, "east": -77.0, "south": 38.89, "north": 38.91}
# Rows south to north; row 0 is the south edge. Row 2 (north) is the highest.
VALUES = [
    [0.0, 5.0, 10.0, 15.0],
    [20.0, -9999.0, 30.0, 40.0],
    [50.0, 55.0, 60.0, 65.0],
]


def write_fixture(path):
    flat = [v for row in VALUES for v in row]
    header = {
        "format": "DEMR1",
        "sample_type": "float32",
        "byte_order": "little",
        "row_order": "south_to_north",
        "nodata": -9999.0,
        "columns": COLS,
        "rows": ROWS,
        "bounds_wgs84": BOUNDS,
        "samples_b64": base64.b64encode(struct.pack("<%df" % len(flat), *flat)).decode("ascii"),
    }
    Path(path).write_text(json.dumps(header), encoding="utf-8")


def read_png_gray(path):
    data = Path(path).read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos = 8
    idat = b""
    width = height = None
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            width, height, depth, ctype = struct.unpack(">IIBB", body[:10])
            assert depth == 8 and ctype == 0, "expected 8-bit grey"
        elif kind == b"IDAT":
            idat += body
        pos += 12 + length
    raw = zlib.decompress(idat)
    stride = 1 + width
    rows = []
    for r in range(height):
        line = raw[r * stride:(r + 1) * stride]
        assert line[0] == 0, "expected filter type 0"
        rows.append(list(line[1:]))
    return width, height, rows


class PlotDemTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.dem_path = self.dir / "pilot_dem.json"
        write_fixture(self.dem_path)

    def tearDown(self):
        self._tmp.cleanup()

    def test_stats_skip_nodata(self):
        valid = [v for row in VALUES for v in row if v != -9999.0]
        low, high, mean, count = plot_dem.elevation_stats(VALUES)
        self.assertEqual(low, min(valid))
        self.assertEqual(high, max(valid))
        self.assertAlmostEqual(mean, sum(valid) / len(valid))
        self.assertEqual(count, len(valid))

    def test_png_size_north_up_and_nodata_black(self):
        out = self.dir / "pilot_elevation.png"
        clip = dem.load_dem(self.dem_path)
        plot_dem.plot(clip["samples"], out, -9999.0)
        width, height, rows = read_png_gray(out)
        self.assertEqual((width, height), (COLS, ROWS))
        # Top row is the north edge: highest value (65 m) is the brightest.
        self.assertEqual(rows[0][3], 255)
        # Bottom row is the south edge: 0 m is the darkest valid value (0).
        self.assertEqual(rows[2][0], 0)
        # The nodata sample (row 1 of the file, column 1) is drawn black.
        self.assertEqual(rows[1][1], 0)

    def test_main_prints_stats_and_writes_png(self):
        out = self.dir / "pilot_elevation.png"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = plot_dem.main([str(out), str(self.dem_path)])
        self.assertEqual(code, 0)
        self.assertTrue(out.exists() and out.stat().st_size > 0)
        text = buf.getvalue()
        self.assertIn("min 0.00 m", text)
        self.assertIn("max 65.00 m", text)
        valid = [v for row in VALUES for v in row if v != -9999.0]
        self.assertIn("mean %.2f m" % (sum(valid) / len(valid)), text)


if __name__ == "__main__":
    unittest.main()
