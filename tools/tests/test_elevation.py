#!/usr/bin/env python3
"""Tests for tools/data/elevation.py and tools/synthetic/elevation_grid.py
(step 5.1.3).

Pins: the TM conversions against the pilot centre (lon/lat -77.026,
38.892 <-> mm 324290590, 4306743096, the centre the PackIndexTest CI run
asserts); the synthetic relief values; and the minimal GeoTIFF reader
against hand-written TIFF fixtures (plain, big-endian, deflate/LZW +
predictor-3), ground-truth TIFFs produced by tifffile/imagecodecs
(libTIFF-compatible; embedded below), and bilinear sampling with
nodata fallback.

Honesty note: the hand-written fixtures prove self-consistency of the
test encoder and the reader; the embedded files are independent
ground truth for LZW (compression 5) and the TN3 floating-point
predictor (both directions cross-checked against imagecodecs during
development). The real 343 MB dc_dem tile is still first read on a
runner (LZW was found there by data-pilot run 52609544613); until a
runner run reads it successfully, treat real-mode output as
unverified (see elevation.py docstring).

Run: python3 -m unittest tools.tests.test_elevation
"""

import base64
import hashlib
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


def _predictor3_encode(row_be: bytes, bps_bytes: int, width: int) -> bytes:
    """TN3 encode: MSB-first byte planes concatenated, then the whole
    stream delta-coded with stride 1. Input must be big-endian bytes.
    (Cross-checked against imagecodecs during development.)"""
    planes = b"".join(row_be[b::bps_bytes] for b in range(bps_bytes))
    out = bytearray(len(planes))
    prev = 0
    for i, b in enumerate(planes):
        out[i] = (b - prev) & 0xFF
        prev = b
    return bytes(out)


def _lzw_encode(data: bytes) -> bytes:
    """TIFF LZW encoder (compression 5): MSB-first codes, ClearCode at
    the start and when the 4096-entry table fills, code length grows
    when the next free entry reaches (1 << bits). Mirrors the decoder
    in tools/data/elevation.py; cross-checked against imagecodecs."""
    CLEAR, EOI = 256, 257
    out = bytearray()
    acc = 0
    acc_bits = 0

    def emit(code, nbits):
        nonlocal acc, acc_bits
        acc = (acc << nbits) | code
        acc_bits += nbits
        while acc_bits >= 8:
            acc_bits -= 8
            out.append((acc >> acc_bits) & 0xFF)
        acc &= (1 << acc_bits) - 1

    table = {bytes((i,)): i for i in range(256)}
    nbits = 9
    next_code = 258
    emit(CLEAR, nbits)
    w = b""
    for byte in data:
        k = bytes((byte,))
        wk = w + k
        if wk in table:
            w = wk
            continue
        emit(table[w], nbits)
        if next_code < 4096:
            table[wk] = next_code
            next_code += 1
            if nbits < 12 and next_code == (1 << nbits):
                nbits += 1
        else:
            emit(CLEAR, nbits)
            table = {bytes((i,)): i for i in range(256)}
            nbits = 9
            next_code = 258
        w = k
    if w:
        emit(table[w], nbits)
    emit(EOI, nbits)
    if acc_bits:
        out.append((acc << (8 - acc_bits)) & 0xFF)
    return bytes(out)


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
            # Predictor 3 works on big-endian sample bytes (TN3), for
            # either file byte order.
            raw = struct.pack((">" if predictor == 3 else en) + f"{width}f", *row)
            if predictor == 3:
                raw = _predictor3_encode(raw, 4, width)
            blob += raw
        if compression == 5:
            blob = _lzw_encode(blob)
        elif compression == 8:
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

    def test_lzw_predictor3(self):
        # The real dc_dem tile is LZW + predictor 3 (data-report-48).
        rows = [[0.5, -1.25, 12345.678, 0.0], [9.75, 8.5, 7.25, -0.5], [100.0, 200.0, 300.0, 400.0]]
        self._roundtrip(rows, compression=5, predictor=3, rows_per_strip=2)
        self._roundtrip(rows, compression=5, predictor=3, endian=">")
        big = [[float((r * 31 + c * 17) % 500 - 250) + 0.25 * c for c in range(24)] for r in range(24)]
        self._roundtrip(big, compression=5, predictor=3)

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


GT_LZW_FP32_SMALL_B64 = (
    "SUkqAAgAAAASAAABBAABAAAACAAAAAEBBAABAAAABgAAAAIBAwABAAAAIAAAAAMBAwABAAAABQAAAAYBAwABAAAAAQAAAA4B"
    "AgASAAAA5gAAABEBBAABAAAAcAEAABUBAwABAAAAAQAAABYBBAABAAAABgAAABcBBAABAAAAdAAAABoBBQABAAAACAEAABsB"
    "BQABAAAAEAEAACgBAwABAAAAAQAAADEBAgAMAAAAGAEAAD0BAwABAAAAAwAAAFMBAwABAAAAAwAAAA6DDAADAAAAJAEAAIKE"
    "DAAGAAAAPAEAAAAAAAB7InNoYXBlIjogWzYsIDhdfQAAAAAAAAAAAAAAAAAAAAAAAQAAAAEAAAABAAAAAQAAAHRpZmZmaWxl"
    "LnB5AC1DHOviNho/LUMc6+I2Gj8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACAxhNBAAAAABRtUEEAAAAA"
    "AAAAAAAAAACAAAfoFBP4AQdgMAoLhEBCHICDxGJRMAEGIoE+QdxASOBxcIAgECKSODkSDvwAxEcgB/mcQQ4INAQKCRSSIr8A"
    "SmJEBgGAgDAQUEITaKTWJsCiUmDkdADkfoBEMYaq9nkCIAARIZ8MYNREhL4AICrgAwKCAg=="
)
GT_LZW_FP32_GROWTH_B64 = (
    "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"
)
GT_LZW_FP32_TILED_B64 = (
    "SUkqAAgAAAATAAABBAABAAAAFAAAAAEBBAABAAAAEgAAAAIBAwABAAAAIAAAAAMBAwABAAAABQAAAAYBAwABAAAAAQAAAA4B"
    "AgAUAAAA8gAAABUBAwABAAAAAQAAABoBBQABAAAAFgEAABsBBQABAAAAHgEAACgBAwABAAAAAQAAADEBAgAMAAAAJgEAAD0B"
    "AwABAAAAAwAAAEIBBAABAAAAEAAAAEMBBAABAAAAEAAAAEQBBAAEAAAAMgEAAEUBAwAEAAAAQgEAAFMBAwABAAAAAwAAAA6D"
    "DAADAAAASgEAAIKEDAAGAAAAYgEAAAAAAAB7InNoYXBlIjogWzE4LCAyMF19AAAAAAAAAAAAAAAAAAAAAAABAAAAAQAAAAEA"
    "AAABAAAAdGlmZmZpbGUucHkAoAEAAGQDAABLBAAAwgQAAMQB5wB3AE4ALUMc6+I2Gj8tQxzr4jYaPwAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAIDGE0EAAAAAFG1QQQAAAAAAAAAAAAAAAAAAAAAAAAAAAACAMIAP8AH8AgCDn+BoCDgF"
    "3NJTHB0Fg4EoXKxSEBoOQuD5xACQSGRSOSSWQsCGQhAQR/ykAysAB9YPAuEB/L5QAg4KguDRzLJELiTUOiSIgy+CP5BQgATA"
    "/AIAK8bOpaIw4GBGFgXNJUHRQJA6Dyi2OTMEAU+mQqWw2Cu88FhkHgnC5cKQsJB8GAhC5KCSyX+jSqWS6YP9Ai8yEQDMJSBw"
    "YMAuDh3LZIKgMOjAZlhSxA0ynVCDtJcJRgPBKFwXNpWHxoEA+FAXMbM5kg2mQQbbP8gDhAFIXMRSGgcCg0EYXKBSCgobO/kL"
    "C4TOSBpg5jKQaPBsFwePZdJhsMhMFwCcyyMHDSCkAClZ5/q94KBOFwZOJYIRgDBCFQXMpSFzyLGo6moI3CEoWAI3isFxnIii"
    "aKoujKNj4/6irMtbBQMlQXFIJiZpqm6cp2npzHlCaiCAhqYPWg6nFCWguKmqqrqyraulAIESqG5yCLRAsLIcaxVLeuK5rqu6"
    "8iEc0cLLAjnxQggfjACDEsWxrHsiybKyUkqjsKzsVx2qBTh0eTRtK07UtW1o+CJLSSLMH7awKgq2D+e5AGQ3jfOA4TiOMUAO"
    "TakaAoAQj+AH+QABB4RCQATEQnHgoIVEYlE4pE1+ggAAV9FQAgFQiCs+o5I5JEiEAIGP44EBcslIbJLMZKwX+gACv44gAgUF"
    "pMJlP4oQQDHR9HFQWhc1pFQKZCmDBz+wI4+FIZDBEKbWQAQKHGo4wGYXB03q1WSEgH+AJVFRY3lcgGRZaawT/Q5xFQgECAbB"
    "pcqZQpRa4o4B8LkQLL9QKe/kFd4owEQOFQ2MTPyDGQBG4qUDoTBcwsrMoFBINFSQlFIEDhoZiwEDGc1FQwkC0/tZJZPKY4DB"
    "cvqrt5JNJtjomiBQEGYdOBI4CIAQQAAUA/wA/0AAYHBYOgQ+bCQDmMpBo8GwXB49l0mGwyHwAJBIZFI5JJZCwoM/0DIIJBn8"
    "goGAGsvE48FAnC4MnEsEIwBghCoLmVJqJRaNR6RSaVS6ZTadT6hUalU6pVatV6xWa1W65Xa9X7BYbFY7JZbNRICAgBBAABQA"
    "+AEHhEJACgLgwbz2hURiUTikTYT/AB/YEVg6kNgQcEckUjkklk0nlEplUrlktl0vmExmUzmk1m03nE5nU7nk9n0/oFBoUJgI"
)
GT_LZW_FP64_B64 = (
    "SUkqAAgAAAASAAABBAABAAAACAAAAAEBBAABAAAABQAAAAIBAwABAAAAQAAAAAMBAwABAAAABQAAAAYBAwABAAAAAQAAAA4B"
    "AgASAAAA5gAAABEBBAABAAAAcAEAABUBAwABAAAAAQAAABYBBAABAAAABQAAABcBBAABAAAAXQAAABoBBQABAAAACAEAABsB"
    "BQABAAAAEAEAACgBAwABAAAAAQAAADEBAgAMAAAAGAEAAD0BAwABAAAAAwAAAFMBAwABAAAAAwAAAA6DDAADAAAAJAEAAIKE"
    "DAAGAAAAPAEAAAAAAAB7InNoYXBlIjogWzUsIDhdfQAAAAAAAAAAAAAAAAAAAAAAAQAAAAEAAAABAAAAAQAAAHRpZmZmaWxl"
    "LnB5AC1DHOviNho/LUMc6+I2Gj8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACAxhNBAAAAABRtUEEAAAAA"
    "AAAAAAAAAACAAAfoFAACDABgPgFFdYgKHPCDxGJROKRWLRIgQdAH+DOUAAEACQ7hAEChASeCxeVSuLRmJk+DI0CQ4BBoCPRk"
    "SydTuDL+PxIQBgGAgDASjOKeUmdS6JMClU+lQEA="
)


class TestGroundTruthTiff(unittest.TestCase):
    """Embedded libTIFF-compatible files (written by tifffile/
    imagecodecs during development, LZW + TN3 predictor 3). These pin
    the reader against an independent implementation, not the test
    file's own encoder."""

    def _decode(self, b64):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "gt.tif"
            path.write_bytes(base64.b64decode(b64))
            return elevation.read_tiff_float(path)

    def _rows_bytes(self, dem):
        fmt = dem.rows[0].typecode
        return b"".join(struct.pack("<" + fmt * len(r), *r) for r in dem.rows)

    def test_lzw_fp32_small(self):
        expected = [
            [0.0, 1.5, -2.25, 100.0, 3.25, 3.5, 3.75, 4.0],
            [10.0, 10.25, 10.5, 10.75, -50.0, 0.125, 0.25, 0.375],
            [1000.0, 1000.5, 999.0, 7.0, 8.0, 9.0, 10.0, 11.0],
            [-0.5, -1.5, -2.5, -3.5, -4.5, -5.5, -6.5, -7.5],
            [2.0] * 8,
            [123456.0, -98765.0, 0.0, 1.0, -1.0, 65536.0, 1e-30, 42.0],
        ]
        dem = self._decode(GT_LZW_FP32_SMALL_B64)
        info = dem.tiff_info
        self.assertEqual((info["compression"], info["predictor"], info["bits"]), (5, 3, 32))
        want = b"".join(struct.pack("<8f", *row) for row in expected)
        self.assertEqual(self._rows_bytes(dem), want)

    def test_lzw_fp32_code_growth(self):
        # 40x40 pseudo-random terrain: the LZW stream crosses the
        # 9->10 and 10->11 bit growth boundaries.
        dem = self._decode(GT_LZW_FP32_GROWTH_B64)
        self.assertEqual((dem.width, dem.height), (40, 40))
        self.assertEqual(
            hashlib.sha256(self._rows_bytes(dem)).hexdigest(),
            "9b08e4da8a828e11ec0e3afc03acaba78bd68df44cedc03a7daba12c5704ae0a",
        )

    def test_lzw_fp3_tiled(self):
        # 20x18 px, 16x16 tiles: edge tiles padded, predictor rows are
        # tile-width. The real usgs_dem tile is tiled (data-report-99).
        dem = self._decode(GT_LZW_FP32_TILED_B64)
        self.assertEqual((dem.width, dem.height), (20, 18))
        info = dem.tiff_info
        self.assertEqual((info["layout"], info["tile_w"], info["tile_h"]), ("tiled", 16, 16))
        self.assertEqual(
            hashlib.sha256(self._rows_bytes(dem)).hexdigest(),
            "f43bd68307e948ed46964bbf307b4a9b00f9b8f6ad892e006a07e8ae093df1f5",
        )

    def test_lzw_fp64(self):
        expected = [
            [0.0, 1.5, -2.25, 100.0, 3.25, 3.5, 3.75, 4.0],
            [10.0, 10.25, 10.5, 10.75, -50.0, 0.125, 0.25, 0.375],
            [1000.0, 1000.5, 999.0, 7.0, 8.0, 9.0, 10.0, 11.0],
            [-0.5, -1.5, -2.5, -3.5, -4.5, -5.5, -6.5, -7.5],
            [2.0] * 8,
        ]
        dem = self._decode(GT_LZW_FP64_B64)
        self.assertEqual(dem.tiff_info["bits"], 64)
        self.assertEqual([list(r) for r in dem.rows], expected)

if __name__ == "__main__":
    unittest.main()
