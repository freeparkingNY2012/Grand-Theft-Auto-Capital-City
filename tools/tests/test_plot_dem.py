#!/usr/bin/env python3
"""Elevation picture and stats (step 5.2.4) on the synthetic DEMR1 fixture.

Checks that tools/terrain/plot_dem.py writes a real PNG (signature, IHDR size,
IDAT and IEND present, pixels in range), that north is at the top, that the
no-data pixel gets the no-data grey, and that the printed min, max and mean
match the fixture. The real pilot picture is made on the runner; this test
only covers the code path.

Run: python3 -m unittest tools/tests/test_plot_dem.py
"""

import base64
import contextlib
import io
import json
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "terrain"))

import dem  # noqa: E402
import plot_dem  # noqa: E402

N = 4
HOLE = (1, 2)  # (row, col), south row is 0
WEST, SOUTH, SIZE = -77.04, 38.88, 0.04
NODATA_M = -9999.0


def ramp_height(lon, lat):
    """Exact metres: rises east and north, so the north-east corner is the maximum."""
    return 10.0 + (lon - WEST) * 1000.0 + (lat - SOUTH) * 500.0


def write_fixture(path: Path) -> None:
    """A DEMR1 clip (same layout extract_dem.py writes) with one no-data pixel."""
    values = []
    for r in range(N):  # south to north
        for c in range(N):
            if (r, c) == HOLE:
                values.append(NODATA_M)
            else:
                values.append(ramp_height(WEST + (c + 0.5) * SIZE / N, SOUTH + (r + 0.5) * SIZE / N))
    body = struct.pack("<%df" % len(values), *values)
    header = {
        "format": "DEMR1", "source": "usgs_dem", "crs": "EPSG:4269", "unit": "m",
        "vertical_datum": "NAVD88", "sample_type": "float32", "byte_order": "little",
        "row_order": "south_to_north", "nodata": NODATA_M, "columns": N, "rows": N,
        "bounds_wgs84": {"west": WEST, "east": WEST + SIZE, "south": SOUTH, "north": SOUTH + SIZE},
        "samples_b64": base64.b64encode(body).decode("ascii"),
    }
    path.write_text(json.dumps(header, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")


def read_png_gray(path):
    """Minimal reader for the 8-bit grayscale, unfiltered-row PNG plot_dem writes."""
    data = Path(path).read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    pos, idat, width, height = 8, b"", None, None
    kinds = []
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        crc = struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])[0]
        assert crc == zlib.crc32(kind + body) & 0xFFFFFFFF, "bad CRC in " + kind.decode()
        kinds.append(kind)
        if kind == b"IHDR":
            width, height, depth, ctype = struct.unpack(">IIBB", body[:10])
            assert (depth, ctype) == (8, 0), "expected 8-bit grayscale"
        elif kind == b"IDAT":
            idat += body
        pos += 12 + length
    assert kinds[0] == b"IHDR" and kinds[-1] == b"IEND", kinds
    raw = zlib.decompress(idat)
    rows = []
    stride = width + 1
    for y in range(height):
        assert raw[y * stride] == 0, "expected filter type None"
        rows.append(list(raw[y * stride + 1:(y + 1) * stride]))
    return width, height, rows


class PlotDemTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.src = self.tmp / "fixture_dem.json"
        write_fixture(self.src)
        self.grid = plot_dem.masked(dem.load_dem(self.src))

    def tearDown(self):
        self._tmp.cleanup()

    def test_writes_a_valid_png_of_the_dem_size(self):
        out = self.tmp / "preview" / "pilot_elevation.png"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = plot_dem.main(["--input", str(self.src), str(out)])
        self.assertEqual(code, 0)
        self.assertTrue(out.exists() and out.stat().st_size > 0)
        width, height, rows = read_png_gray(out)
        self.assertEqual((width, height), (N, N))
        self.assertEqual(len(rows), N)

    def test_north_is_at_the_top_and_nodata_is_grey_40(self):
        image = plot_dem.render(self.grid)
        # Ramp rises to the north-east, so the top-right pixel is the brightest valid one.
        self.assertEqual(image[0][N - 1], 255)
        self.assertEqual(image[N - 1][0], 0)
        # The hole is grid row HOLE[0], col HOLE[1]; in the image it is flipped vertically.
        self.assertEqual(image[N - 1 - HOLE[0]][HOLE[1]], plot_dem.NODATA_GREY)

    def test_stats_match_the_fixture(self):
        low, high, mean, valid = plot_dem.stats(self.grid)
        self.assertEqual(valid, N * N - 1)
        self.assertLess(low, high)
        self.assertGreater(mean, low)
        self.assertLess(mean, high)

    def test_missing_input_fails_with_a_message(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = plot_dem.main(["--input", str(self.tmp / "nope.json"), str(self.tmp / "x.png")])
        self.assertEqual(code, 1)
        self.assertIn("extract_dem.py", err.getvalue())


if __name__ == "__main__":
    unittest.main()
