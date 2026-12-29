"""Tests for tools/terrain/dem.py on a hand-written tiny GeoTIFF fixture.

The fixture is a 6x4 int16 GeoTIFF (little-endian, one strip, uncompressed)
with 1-degree pixels, west corner -78, north corner 40, sample centres at
lon -77.5..-72.5 and lat 39.5..36.5. Values are 100 + col + 10*row (row 0 =
northernmost), except pixel (col 2, row 1) which is the nodata value -32768
declared by the GDAL_NODATA tag.
"""

import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "terrain"))

import dem  # noqa: E402
import dtm  # noqa: E402

WIDTH = 6
HEIGHT = 4
NODATA = -32768


def fixture_values():
    rows = []
    for r in range(HEIGHT):
        row = [100 + c + 10 * r for c in range(WIDTH)]
        rows.append(row)
    rows[1][2] = NODATA
    return rows


def build_tiff(compression=1):
    """Pack the fixture as a minimal classic TIFF, little-endian."""
    values = fixture_values()
    pixels = struct.pack("<" + "h" * (WIDTH * HEIGHT),
                         *[v for row in values for v in row])
    scale = struct.pack("<3d", 1.0, 1.0, 0.0)
    tie = struct.pack("<6d", 0.0, 0.0, 0.0, -78.0, 40.0, 0.0)
    nodata_text = b"-32768\x00"

    # tag -> (type, count, inline-or-bytes) ; types: 3 SHORT, 4 LONG, 12 DOUBLE, 2 ASCII
    n_tags = 14
    ifd_size = 2 + n_tags * 12 + 4
    data_offset = 8 + ifd_size
    scale_offset = data_offset
    tie_offset = scale_offset + len(scale)
    nodata_offset = tie_offset + len(tie)
    pixels_offset = nodata_offset + len(nodata_text)

    def entry(tag, typ, count, value_bytes):
        if len(value_bytes) <= 4:
            field = value_bytes.ljust(4, b"\x00")
        else:
            field = struct.pack("<I", value_bytes[0])
        return struct.pack("<HHI", tag, typ, count) + field

    def offset_entry(tag, typ, count, offset):
        return struct.pack("<HHI", tag, typ, count) + struct.pack("<I", offset)

    entries = b"".join([
        entry(256, 4, 1, struct.pack("<I", WIDTH)),
        entry(257, 4, 1, struct.pack("<I", HEIGHT)),
        entry(258, 3, 1, struct.pack("<H", 16)),
        entry(259, 3, 1, struct.pack("<H", compression)),
        entry(262, 3, 1, struct.pack("<H", 1)),
        offset_entry(273, 4, 1, pixels_offset),          # StripOffsets
        entry(277, 3, 1, struct.pack("<H", 1)),          # SamplesPerPixel
        entry(278, 4, 1, struct.pack("<I", HEIGHT)),     # RowsPerStrip
        entry(279, 4, 1, struct.pack("<I", len(pixels))),  # StripByteCounts
        entry(284, 3, 1, struct.pack("<H", 1)),          # PlanarConfig chunky
        entry(339, 3, 1, struct.pack("<H", 2)),          # SampleFormat signed int
        offset_entry(33550, 12, 3, scale_offset),        # ModelPixelScale
        offset_entry(33922, 12, 6, tie_offset),          # ModelTiepoint
        offset_entry(42113, 2, len(nodata_text), nodata_offset),  # GDAL_NODATA
    ])
    header = b"II" + struct.pack("<HI", 42, 8)
    ifd = struct.pack("<H", n_tags) + entries + struct.pack("<I", 0)
    return header + ifd + scale + tie + nodata_text + pixels


class TestDemReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.tif = Path(cls.tmp.name) / "fixture.tif"
        cls.tif.write_bytes(build_tiff())
        cls.grid = dem.read_geotiff(cls.tif)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_reads_dimensions_and_georeferencing(self):
        self.assertEqual((self.grid.width, self.grid.height), (WIDTH, HEIGHT))
        self.assertEqual(self.grid.west_corner, -78.0)
        self.assertEqual(self.grid.north_corner, 40.0)
        self.assertEqual(self.grid.nodata, -32768.0)
        self.assertEqual(self.grid.values[0][0], 100)
        self.assertEqual(self.grid.values[3][5], 135)

    def test_elevation_at_sample_centre(self):
        # col 2 centre lon -75.5, row 0 centre lat 39.5 -> value 102
        self.assertAlmostEqual(self.grid.elevation_at(-75.5, 39.5), 102.0)

    def test_bilinear_midpoint(self):
        # halfway between col0 (100) and col1 (101) on row 0
        self.assertAlmostEqual(self.grid.elevation_at(-77.0, 39.5), 100.5)

    def test_nodata_centre_is_none(self):
        self.assertIsNone(self.grid.elevation_at(-75.5, 38.5))

    def test_nodata_corner_renormalised(self):
        # midway between nodata pixel (2,1) and valid (3,1)=113... row1 col3 = 100+3+10=113
        self.assertAlmostEqual(self.grid.elevation_at(-75.0, 38.5), 113.0)

    def test_outside_is_none(self):
        self.assertIsNone(self.grid.elevation_at(-80.0, 39.5))
        self.assertIsNone(self.grid.elevation_at(-75.5, 45.0))

    def test_compressed_tiff_refused(self):
        bad = Path(self.tmp.name) / "compressed.tif"
        bad.write_bytes(build_tiff(compression=5))
        with self.assertRaises(dem.DemError):
            dem.read_geotiff(bad)

    def test_tile_samples_decimetres_and_nodata(self):
        bounds = {"west": -77.5, "east": -72.5, "south": 36.5, "north": 39.5}
        samples = dem.dem_to_tile_samples(self.grid, bounds, columns=6, rows=4)
        self.assertEqual(len(samples), 4)
        # row 0 is south (lat 36.5 = tif row 3), col 0 west (lon -77.5 = tif col 0)
        self.assertEqual(samples[0][0], 130 * 10)
        self.assertEqual(samples[3][5], 105 * 10)
        # tif row 1 (lat 38.5) is samples row 2; col 2 is nodata
        self.assertEqual(samples[2][2], dem.NODATA_DM)

    def test_write_dtm_tile_round_trip(self):
        bounds = {"west": -77.5, "east": -72.5, "south": 36.5, "north": 39.5}
        out = Path(self.tmp.name) / "sub" / "T_0_0.dtm"
        header = dem.write_dtm_tile(self.tif, out, "T_0_0", bounds, 16.0,
                                    columns=6, rows=4)
        self.assertEqual(header["tile_id"], "T_0_0")
        self.assertEqual(header["source"], "usgs_dem")
        self.assertEqual(header["unit"], "dm")
        self.assertEqual(header["nodata"], -32768)
        tile = dtm.read_tile(out)
        self.assertEqual(tile["samples"][0][0], 1300)
        self.assertEqual(tile["samples"][2][2], -32768)


if __name__ == "__main__":
    unittest.main()
