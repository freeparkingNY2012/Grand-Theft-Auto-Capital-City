"""Tests for tools/terrain/extract_dem.py (step 5.2.2).

The fixture is a hand-sized float32 GeoTIFF written by the module's own
writer, read back through its reader: that covers the clip window maths,
the nodata counting and the writer layout. Compression and predictor
paths are exercised with small encoders written here, independently of
the decoder, so a decoder bug cannot agree with itself.
"""

import random
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "terrain"))

import extract_dem  # noqa: E402

SX = SY = 0.001
OX, OY = -77.050, 38.900
NODATA = -9999.0


def fixture_rows():
    rows = []
    for j in range(6):
        row = []
        for i in range(8):
            row.append(10.0 + i + 100.0 * j)
        rows.append(row)
    rows[2][3] = NODATA
    return rows


def write_fixture(tmp: Path) -> Path:
    path = tmp / "tile.tif"
    extract_dem.write_tiff(str(path), fixture_rows(), SX, SY, OX, OY, NODATA)
    return path


class TestClipRoundTrip(unittest.TestCase):
    def test_full_window_round_trip(self):
        with tempfile.TemporaryDirectory() as td:
            path = write_fixture(Path(td))
            img = extract_dem.TiffImage(path.read_bytes())
            win = img.window((OX, OX + 8 * SX, OY - 6 * SY, OY))
            self.assertEqual(win, (0, 0, 8, 6))
            self.assertEqual(img.read_window(win), fixture_rows())

    def test_interior_window(self):
        with tempfile.TemporaryDirectory() as td:
            path = write_fixture(Path(td))
            img = extract_dem.TiffImage(path.read_bytes())
            # Centres inside: cols 3,4,5 (-77.0465, -77.0455, -77.0445)
            # and rows 3,4,5 (38.8965, 38.8955, 38.8945).
            win = img.window((-77.0470, -77.0440, 38.8940, 38.8970))
            self.assertEqual(win, (3, 3, 6, 6))
            self.assertEqual(img.read_window(win),
                             [[313.0, 314.0, 315.0],
                              [413.0, 414.0, 415.0],
                              [513.0, 514.0, 515.0]])

    def test_nodata_counted_out(self):
        rows = fixture_rows()
        count, lo, hi, mean = extract_dem.count_stats(rows, NODATA)
        self.assertEqual(count, 47)
        self.assertEqual((lo, hi), (10.0, 517.0))
        total = sum(v for row in rows for v in row if v != NODATA)
        self.assertAlmostEqual(mean, total / 47, places=9)

    def test_main_clips_and_prints(self):
        with tempfile.TemporaryDirectory() as td:
            src = write_fixture(Path(td))
            dst = Path(td) / "clip.tif"
            pilot = Path(td) / "pilot.yaml"
            pilot.write_text(
                "bounds_wgs84:\n  west: -77.0470\n  east: -77.0440\n"
                "  south: 38.8940\n  north: 38.8970\n", encoding="utf-8")
            rc = extract_dem.main(["extract_dem.py", str(src), str(dst),
                                   "--pilot", str(pilot)])
            self.assertEqual(rc, 0)
            img = extract_dem.TiffImage(dst.read_bytes())
            self.assertEqual(img.read_window((0, 0, 3, 3)),
                             [[313.0, 314.0, 315.0],
                              [413.0, 414.0, 415.0],
                              [513.0, 514.0, 515.0]])
            self.assertAlmostEqual(img.origin_x, OX + 3 * SX, places=12)
            self.assertAlmostEqual(img.origin_y, OY - 3 * SY, places=12)


def encode_predictor3(values, endian="<"):
    raw = bytearray(struct.pack(endian + "f" * len(values), *values))
    bps = 4
    diffed = bytearray(raw)
    for i in range(len(values) - 1, 0, -1):
        for lane in range(bps):
            diffed[i * bps + lane] = (raw[i * bps + lane]
                                      - raw[(i - 1) * bps + lane]) & 0xFF
    grouped = bytearray(len(raw))
    for lane in range(bps):
        for i in range(len(values)):
            grouped[lane * len(values) + i] = diffed[i * bps + lane]
    return bytes(grouped)


class TestCompressionAndPredictor(unittest.TestCase):
    def test_deflate_block(self):
        payload = bytes(range(256)) * 4
        block = extract_dem.decode_block(zlib.compress(payload), 32946, len(payload))
        self.assertEqual(block, payload)

    def test_predictor3_row(self):
        values = [3.25, -1.5, 100.0, 0.0, 42.75, -9999.0, 7.0, 7.0]
        encoded = encode_predictor3(values)
        got = extract_dem.undo_predictor(encoded, 3, len(values), 4, "f", "<")
        self.assertEqual(got, values)

    def test_lzw_round_trip(self):
        rng = random.Random(20261229)
        data = bytes(rng.randrange(64) for _ in range(6000))
        encoded = _lzw_encode(data)
        self.assertEqual(extract_dem.lzw_decode(encoded, len(data)), data)


def _lzw_encode(data: bytes) -> bytes:
    """TIFF LZW encoder: MSB-first codes, clear=256, eoi=257, early change."""
    out = bytearray()
    bitbuf = 0
    bitcount = 0
    width = 9

    def emit(code: int) -> None:
        nonlocal bitbuf, bitcount
        bitbuf = (bitbuf << width) | code
        bitcount += width
        while bitcount >= 8:
            bitcount -= 8
            out.append((bitbuf >> bitcount) & 0xFF)
        bitbuf &= (1 << bitcount) - 1

    def reset() -> None:
        nonlocal width
        table.clear()
        for i in range(256):
            table[bytes([i])] = i
        width = 9

    table: dict = {}
    reset()
    next_code = 258
    emit(256)
    if not data:
        emit(257)
        return bytes(out)
    w = bytes([data[0]])
    for byte in data[1:]:
        k = bytes([byte])
        wk = w + k
        if wk in table:
            w = wk
            continue
        emit(table[w])
        if next_code < 4096:
            table[wk] = next_code
            next_code += 1
            if next_code == (1 << width) and width < 12:
                width += 1
        else:
            emit(256)
            reset()
            next_code = 258
        w = k
    emit(table[w])
    emit(257)
    if bitcount:
        out.append((bitbuf << (8 - bitcount)) & 0xFF)
    return bytes(out)


if __name__ == "__main__":
    unittest.main()
