#!/usr/bin/env python3
"""Test the GeoTIFF directory reader in tools/terrain/extract_dem.py (5.2.2).

The network half of that tool can only run on a runner, but the half that
matters - reading a TIFF's directory and working out which window covers the
pilot box - is pure arithmetic and is tested here against a TIFF this test
builds byte by byte, so no fixture file and no download are needed.

Run: python3 -m unittest tools.tests.test_extract_dem
"""

import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("extract_dem", ROOT / "tools" / "terrain" / "extract_dem.py")
extract_dem = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(extract_dem)


def build_tiff(path: Path, width=4, length=4, scale=(0.0002777777777777778, 0.0002777777777777778),
               tiepoint=(0.0, 0.0, 0.0, -77.0, 39.0, 0.0), compression=1, nodata=b"0"):
    """A classic little-endian TIFF with the tags USGS 3DEP tiles carry."""
    pixels = bytes(width * length)  # 8-bit grey, uncompressed
    entries = []  # (tag, type, count, payload builder)

    def scalars(tag, kind, values):
        fmt = {3: "H", 4: "I"}[kind]
        return (tag, kind, len(values), struct.pack("<" + fmt * len(values), *values))

    doubles_scale = struct.pack("<3d", scale[0], scale[1], 0.0)
    doubles_tie = struct.pack("<6d", *tiepoint)
    entries.append(scalars(256, 4, [width]))          # ImageWidth
    entries.append(scalars(257, 4, [length]))         # ImageLength
    entries.append(scalars(258, 3, [8]))              # BitsPerSample
    entries.append(scalars(259, 3, [compression]))    # Compression
    entries.append(scalars(277, 3, [1]))              # SamplesPerPixel
    entries.append(scalars(278, 4, [length]))         # RowsPerStrip
    entries.append(("STRIP", 4, 1, None))             # StripOffsets, patched below
    entries.append(scalars(279, 4, [len(pixels)]))    # StripByteCounts
    entries.append(("TAG_SCALE", 12, 3, doubles_scale))
    entries.append(("TAG_TIE", 12, 6, doubles_tie))
    entries.append((42113, 2, len(nodata) + 1, None))  # GDAL_NODATA, patched below

    count = len(entries)
    ifd_offset = 8
    ifd_size = 2 + count * 12 + 4
    extra_offset = ifd_offset + ifd_size
    extra = b""
    resolved = []
    for tag, kind, n, payload in entries:
        if tag == "STRIP":
            resolved.append((273, 4, 1, ("offset", 0)))
        elif tag == "TAG_SCALE":
            resolved.append((33550, kind, n, ("extra", extra_offset + len(extra))))
            extra += payload
        elif tag == "TAG_TIE":
            resolved.append((33922, kind, n, ("extra", extra_offset + len(extra))))
            extra += payload
        elif tag == 42113:
            resolved.append((42113, 2, n, ("extra", extra_offset + len(extra))))
            extra += nodata + b"\x00"
        else:
            resolved.append((tag, kind, n, ("inline", payload)))
    pixel_offset = extra_offset + len(extra)
    resolved = [(tag, kind, n, ("offset", pixel_offset) if (tag == 273) else payload)
                for (tag, kind, n, payload) in resolved]

    out = bytearray(b"II" + struct.pack("<HI", 42, ifd_offset))
    out += struct.pack("<H", count)
    for tag, kind, n, (where, value) in resolved:
        out += struct.pack("<HHI", tag, kind, n)
        if where == "inline":
            out += value[:4].ljust(4, b"\x00")
        elif kind == 2 and n <= 4 and isinstance(value, bytes):
            out += value[:4].ljust(4, b"\x00")
        else:
            out += struct.pack("<I", value)
    out += struct.pack("<I", 0)
    out += extra
    out += pixels
    path.write_bytes(out)
    return path


class TiffDirectory(unittest.TestCase):
    def test_reads_the_tags_a_3dep_tile_carries(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = build_tiff(Path(tmp) / "tile.tif")
            info = extract_dem.parse_tiff(path)
        self.assertEqual(info["width"], 4)
        self.assertEqual(info["length"], 4)
        self.assertEqual(info["bits"], (8,))
        self.assertEqual(info["compression"], 1)
        self.assertEqual(info["samples"], 1)
        self.assertAlmostEqual(info["pixel_scale"][0], 0.0002777777777777778)
        self.assertAlmostEqual(info["tiepoint"][3], -77.0)
        self.assertAlmostEqual(info["tiepoint"][4], 39.0)
        self.assertEqual(info["tile"], (0, 0))

    def test_a_file_that_is_not_a_tiff_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "not.tif"
            path.write_bytes(b"hello, this is not a tiff")
            with self.assertRaises(SystemExit):
                extract_dem.parse_tiff(path)

    def test_compression_names_say_what_the_standard_library_can_do(self):
        self.assertIn("zlib", extract_dem.COMPRESSION[8])
        self.assertIn("not in the standard library", extract_dem.COMPRESSION[5])


class Window(unittest.TestCase):
    def test_window_counts_the_posts_inside_a_box(self):
        # 4 x 4 posts at 1 arc-second, starting at lon -77, lat 39, going south
        scale = (1.0 / 3600.0, 1.0 / 3600.0)
        info = {"width": 4, "length": 4, "pixel_scale": (scale[0], scale[1], 0.0),
                "tiepoint": (0.0, 0.0, 0.0, -77.0, 39.0, 0.0)}
        # the tie point is the north-west corner: longitude grows east with the
        # column, latitude falls south with the row
        box = {"west": -77.0 + 0.5 / 3600.0, "east": -77.0 + 1.5 / 3600.0,
               "south": 39.0 - 2.5 / 3600.0, "north": 39.0 - 1.5 / 3600.0}
        window = extract_dem.window_for_box(info, box)
        self.assertTrue(window["ok"], window)
        self.assertEqual(window["samples"], 1)  # a box smaller than one post covers one post
        self.assertEqual(window["cols"], [0, 1])
        self.assertEqual(window["rows"], [1, 2])

    def test_a_box_that_crosses_the_edge_is_clipped_and_says_so(self):
        # 4 x 4 posts at 1 arc-second from lon -77 east; a box reaching 2 posts
        # past the east edge must be clipped and reported
        info = {"width": 4, "length": 4, "pixel_scale": (1.0 / 3600.0, 1.0 / 3600.0, 0.0),
                "tiepoint": (0.0, 0.0, 0.0, -77.0, 39.0, 0.0)}
        box = {"west": -77.0 + 1.5 / 3600.0, "east": -77.0 + 5.0 / 3600.0,
               "south": 39.0 - 2.5 / 3600.0, "north": 39.0 - 1.5 / 3600.0}
        window = extract_dem.window_for_box(info, box)
        self.assertTrue(window["ok"], window)
        self.assertEqual(window["cols"], [1, 4])
        self.assertTrue(window["clipped"])
        self.assertEqual(len(window["beyond"]), 1)
        self.assertIn("east by 1.0 arc-seconds", window["beyond"][0])

    def test_a_box_outside_the_tile_is_reported_not_counted(self):
        info = {"width": 4, "length": 4, "pixel_scale": (1.0 / 3600.0, 1.0 / 3600.0, 0.0),
                "tiepoint": (0.0, 0.0, 0.0, -77.0, 39.0, 0.0)}
        box = {"west": -70.0, "east": -69.9, "south": 20.0, "north": 20.1}
        window = extract_dem.window_for_box(info, box)
        self.assertFalse(window["ok"])
        self.assertIn("why", window)

    def test_without_a_geotransform_there_is_no_window(self):
        window = extract_dem.window_for_box({"width": 4, "length": 4}, {})
        self.assertFalse(window["ok"])


class Sources(unittest.TestCase):
    def test_the_pilot_sources_file_names_a_dem_tile(self):
        entry = extract_dem.read_sources(ROOT / "config" / "sources.yaml")
        self.assertIn("prd-tnm.s3.amazonaws.com", entry["url"])
        self.assertTrue(entry["file"].endswith(".tif"))


if __name__ == "__main__":
    unittest.main()
