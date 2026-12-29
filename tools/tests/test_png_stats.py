#!/usr/bin/env python3
"""Test for tools/png_stats.py, using a PNG built here so nothing is downloaded.

Run: python3 -m unittest tools/tests/test_png_stats.py
"""
from __future__ import annotations

import os
import struct
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import png_stats  # noqa: E402


def write_png(path: str, rows: list[list[tuple[int, int, int]]]) -> None:
    """Write an 8-bit RGB, non-interlaced PNG. Every scanline uses filter 0."""
    height = len(rows)
    width = len(rows[0])
    raw = bytearray()
    for row in rows:
        raw.append(0)
        for r, g, b in row:
            raw += bytes((r, g, b))

    def chunk(kind: bytes, body: bytes) -> bytes:
        return (
            struct.pack(">I", len(body))
            + kind
            + body
            + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    data = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )
    with open(path, "wb") as fh:
        fh.write(data)


def test_image() -> list[list[tuple[int, int, int]]]:
    """8x4: left half black, right half white."""
    return [[(0, 0, 0)] * 4 + [(255, 255, 255)] * 4 for _ in range(4)]


class PngStatsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        self.tmp.close()
        write_png(self.tmp.name, test_image())

    def tearDown(self) -> None:
        os.unlink(self.tmp.name)

    def test_pixels_round_trip(self):
        width, height, rows = png_stats.pixels(self.tmp.name)
        self.assertEqual((width, height), (8, 4))
        self.assertEqual(rows[0][0], (0, 0, 0))
        self.assertEqual(rows[3][7], (255, 255, 255))

    def test_describe_reports_size_and_mean(self):
        text = png_stats.describe(self.tmp.name)
        self.assertIn("size: 8x4 px", text)
        # Half black, half white: luminance is 127.5 before rounding.
        self.assertRegex(text, r"avg luminance: 127\.\d / 255")
        self.assertIn("distinct colours (capped at 4096): 2", text)

    def test_ascii_map_is_dark_on_the_left(self):
        text = png_stats.describe(self.tmp.name, cols=8, rows=2)
        map_lines = text.splitlines()[-2:]
        self.assertEqual(len(map_lines), 2)
        for line in map_lines:
            self.assertGreaterEqual(
                png_stats.RAMP.index(line[0]), 0, "left block should be the darkest ramp entry"
            )
            self.assertEqual(line[0], png_stats.RAMP[0])
            self.assertGreater(
                png_stats.RAMP.index(line[-1]), png_stats.RAMP.index(line[0])
            )


if __name__ == "__main__":
    unittest.main()
