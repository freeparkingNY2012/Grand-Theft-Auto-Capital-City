#!/usr/bin/env python3
"""Tests for tools/data/elevation.py and tools/synthetic/elevation_grid.py
(step 5.1.3).

Pins: the TM conversions against the pilot centre (lon/lat -77.026,
38.892 <-> mm 324290590, 4306743096, the centre the PackIndexTest CI run
asserts); the synthetic relief values; and the minimal GeoTIFF reader
against hand-written TIFF fixtures (plain, big-endian, and
deflate+predictor-3), including bilinear sampling and nodata fallback.

Honesty note: the TIFF fixtures are written by a minimal encoder in this
test file implementing the same strip/predictor layout the reader
decodes, so the round-trips prove self-consistency, not yet compliance
against the real 343 MB dc_dem tile. That verification happens when a
runner first reads the downloaded file (see elevation.py docstring).

Run: python3 -m unittest tools.tests.test_elevation
"""

import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "data"))
sys.path.insert(0, str(ROOT / "tools" / "synthetic"))

import elevation  # noqa: E402
import elevation_grid  # noqa: E402

CENTRE_MM = (324290590, 4306743096)
CENTRE_LONLAT = (-77.026, 38.892)


def _predictor3_encode(row: bytes, bps_bytes: int, width: int) -> bytes:
    planes = []
    for b in range(bps_bytes):
        plane = row[b::bps_bytes]
        out = bytearray(plane)
        for i in range(len(plane) - 1, 0, -1):
            out[i] = (plane[i] - plane[i - 1]) & 0xFF
        planes.append(bytes(out))
    return b"".join(planes)


def _write_tiff(path, rows, endian="<", compression=1, predictor=1,
                rows_per_strip=None, nodata=None,
                tie=(-77.05, 38.91), scale=(0.001, 0.001)):
    """Write a minimal single-band float32 TIFF the reader can decode."""
    height = len(rows)
    width = len(rows[0])
    en = endian
    if rows_per_strip is None:
        rows_per_strip = height
    strips = []
    for s in range(0, height, rows_per_strip):
        chunk_rows = rows[s : s + rows_per_strip]
        blob = b""
        for row in chunk_rows:
            raw = struct.pack(en + f"{width}f", *row)
            if predictor == 3:
                raw = _predictor3_encode(raw, 4, width)
            blob += raw
        if compression == 8:
            blob = zlib.compress(blob)
        elif compression == 32946:
            co = zlib.compressobj(6, zlib.DEFLATED, -15)
            blob = co.compress(blob) + co.flush()
        strips.append(blob)

    # (tag, type, values) — type 3 SHORT, 4 LONG, 12 DOUBLE, 2 ASCII
    entries = [
        (256, 4, [width]),
        (257, 4, [height]),
        (258, 3, [32]),
        (259, 3, [compression]),
        (262, 3, [1]),
        (273, 4, [0] * len(strips)),  # filled below
        (277, 3, [1]),
        (278, 3, [rows_per_strip]),
        (279, 4, [len(b) for b in strips]),
        (284, 3, [1]),
        (317, 3, [predictor]),
        (33550, 12, [scale[0], scale[1], 0.0]),
        (33922, 12, [0.0, 0.0, 0.0, tie[0], tie[1], 0.0]),
        (339, 3, [3]),
    ]
    if nodata is not None:
        entries.append((42113, 2, (repr(nodata) + "\x00").encode("ascii")))
    entries.sort(key=lambda e: e[0])

    fmt = {2: "s", 3: "H", 4: "I", 12: "d"}
    ifd_size = 2 + 12 * len(entries) + 4
    ext_off = 8 + ifd_size
    ext = bytearray()
    encoded = []
    for tag, typ, vals in entries:
        if typ == 2:
            blob = vals
            count = len(blob)
        else:
            blob = struct.pack(en + fmt[typ] * len(vals), *vals)
            count = len(vals)
        encoded.append([tag, typ, count, blob])
    # Pass 1: assign external-blob positions (blob sizes are fixed; the
    # strip-offset blob's content is only known once strip positions are).
    ext_positions = []
    ext_size = 0
    for item in encoded:
        if len(item[3]) > 4:
            ext_positions.append(ext_size)
            ext_size += len(item[3]) + (len(item[3]) % 2)
        else:
            ext_positions.append(None)
    strip_start = ext_off + ext_size
    strip_offsets = []
    pos = strip_start
    for b in strips:
        strip_offsets.append(pos)
        pos += len(b)
    for item in encoded:
        if item[0] == 273:
            item[3] = struct.pack(en + "I" * len(strips), *strip_offsets)
    # Pass 2: build the external area with final blob contents.
    for item, p in zip(encoded, ext_positions):
        if p is not None:
            assert len(ext) == p
            ext += item[3]
            if len(ext) % 2:
                ext += b"\x00"
        item.append(ext_off + p if p is not None else None)

    bom = b"II" if en == "<" else b"MM"
    out = bytearray()
    out += bom + struct.pack(en + "HI", 42, 8)
    out += struct.pack(en + "H", len(encoded))
    for tag, typ, count, blob, off in encoded:
        out += struct.pack(en + "HHI", tag, typ, count)
        if off is None:
            out += blob.ljust(4, b"\x00")[:4]
        else:
            out += struct.pack(en + "I", off)
    out += struct.pack(en + "I", 0)
    assert len(out) == ext_off
    out += ext
    for b in strips:
        out += b
    Path(path).write_bytes(bytes(out))


def _f32(v):
    return struct.unpack("f", struct.pack("f", v))[0]


class TestTransverseMercator(unittest.TestCase):
    def test_centre_vector(self):
        x, y = elevation.lonlat_to_mm(*CENTRE_LONLAT)
        self.assertAlmostEqual(x, CENTRE_MM[0], delta=2000)
        self.assertAlmostEqual(y, CENTRE_MM[1], delta=2000)

    def test_inverse_vector(self):
        lon, lat = elevation.mm_to_lonlat(*CENTRE_MM)
        self.assertAlmostEqual(lon, CENTRE_LONLAT[0], delta=1e-4)
        self.assertAlmostEqual(lat, CENTRE_LONLAT[1], delta=1e-4)


class TestSyntheticRelief(unittest.TestCase):
    def test_pins(self):
        self.assertEqual(elevation_grid.height_mm(324290590, 4306743096), 20537)
        self.assertEqual(elevation_grid.height_mm(323200000, 4306000000), 8355)
        self.assertEqual(elevation_grid.height_mm(325000000, 4307000000), 21600)

    def test_pack_grid(self):
        packs = dict(elevation.pack_bounds_mm(ROOT / "config" / "pack_grid.csv"))
        bounds = packs["P_2_1"]
        g1 = elevation.build_pack_grid(bounds, elevation_grid.height_mm)
        g2 = elevation.build_pack_grid(bounds, elevation_grid.height_mm)
        self.assertEqual(g1, g2)  # deterministic
        self.assertGreaterEqual(g1["nx"], 9)
        self.assertGreaterEqual(g1["ny"], 8)
        self.assertEqual(g1["heights_mm"][0][0], elevation_grid.height_mm(bounds[0], bounds[1]))
        flat = [h for row in g1["heights_mm"] for h in row]
        self.assertTrue(all(0 <= h <= 40_000 for h in flat))

    def test_axis(self):
        self.assertEqual(elevation._axis(0, 384_000), [0, 128_000, 256_000, 384_000])
        self.assertEqual(elevation._axis(0, 300_000), [0, 128_000, 256_000, 300_000])


class TestTiffReader(unittest.TestCase):
    def _roundtrip(self, rows, **kw):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "t.tif"
            _write_tiff(path, rows, **kw)
            dem = elevation.read_tiff_float(path)
        self.assertEqual(dem.height, len(rows))
        self.assertEqual(dem.width, len(rows[0]))
        for r, row in enumerate(rows):
            for c, v in enumerate(row):
                self.assertEqual(float(dem.rows[r][c]), _f32(v))

    def test_plain_le_two_strips(self):
        rows = [[0.0, 1.5, -2.25, 100.125], [3.0, 4.5, 5.25, -6.75], [7.0, 8.0, 9.0, 10.0]]
        self._roundtrip(rows, rows_per_strip=2)

    def test_plain_be(self):
        self._roundtrip([[1.0, 2.0], [3.0, 4.0]], endian=">")

    def test_deflate_predictor3(self):
        rows = [[0.5, -1.25, 12345.678, 0.0], [9.75, 8.5, 7.25, -0.5], [100.0, 200.0, 300.0, 400.0]]
        self._roundtrip(rows, compression=8, predictor=3, rows_per_strip=2)
        self._roundtrip(rows, compression=32946, predictor=3)

    def test_garbage_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "x.tif"
            path.write_bytes(b"not a tiff at all")
            with self.assertRaises(ValueError):
                elevation.read_tiff_float(path)


class TestDemSample(unittest.TestCase):
    def setUp(self):
        rows = [[0.0, 10.0, 20.0], [30.0, 40.0, 50.0], [60.0, 70.0, 80.0]]
        from array import array

        self.dem = elevation.DemGrid(
            3, 3, [array("f", r) for r in rows], -77.05, 38.91, 0.001, 0.001
        )

    def test_pixel_centre(self):
        # centre of pixel (1,1)
        self.assertAlmostEqual(self.dem.sample(-77.05 + 1.5 * 0.001, 38.91 - 1.5 * 0.001), 40.0)

    def test_bilinear_midpoint(self):
        # halfway between centres (0,0)=0 and (1,0)=10
        self.assertAlmostEqual(self.dem.sample(-77.05 + 1.0 * 0.001, 38.91 - 0.5 * 0.001), 5.0)

    def test_nodata_fallback(self):
        from array import array

        dem = elevation.DemGrid(
            2, 1, [array("f", [-32768.0, 10.0])], -77.05, 38.91, 0.001, 0.001, nodata=-32768.0
        )
        # sampling closer to the nodata pixel still returns the valid neighbour
        self.assertEqual(dem.sample(-77.05 + 0.75 * 0.001, 38.91 - 0.5 * 0.001), 10.0)



class TestElevationRecords(unittest.TestCase):
    def _doc(self, source):
        bounds = [324290888, 4306716825, 325483847, 4307741600]
        grid = elevation.build_pack_grid(bounds, elevation_grid.height_mm)
        grid["pack_id"] = "P_2_1"
        grid["source"] = source
        return grid

    def test_synthetic_records(self):
        doc = self._doc("synthetic")
        records, header_grid = elevation.elevation_records(doc)
        self.assertEqual(len(records), doc["nx"] * doc["ny"])
        self.assertEqual(records[0]["osm_id"], 0)
        self.assertEqual(records[0]["xy"], [(doc["bounds_mm"][0], doc["bounds_mm"][1])])
        self.assertEqual(records[0]["elev_mm"], doc["heights_mm"][0][0])
        self.assertTrue(all(r["src_elev"] == "PROC" for r in records))
        self.assertEqual(header_grid, {"spacing_mm": 128000, "nx": doc["nx"], "ny": doc["ny"]})

    def test_dem_records(self):
        records, _ = elevation.elevation_records(self._doc("dem"))
        self.assertTrue(all(r["src_elev"] == "DEM" for r in records))

    def test_unknown_source_rejected(self):
        with self.assertRaises(ValueError):
            elevation.elevation_records(self._doc("mystery"))


if __name__ == "__main__":
    unittest.main()
