#!/usr/bin/env python3
"""Clip a GeoTIFF DEM to the pilot box (step 5.2.2).

Usage: python3 tools/terrain/extract_dem.py <input.tif> <output.tif>
       [--pilot config/pilot.yaml]

Reads the DEM tile named in config/sources.yaml (usgs_dem, downloaded by the
data-pilot workflow on a runner; the sandbox cannot reach the USGS host),
decodes only the part inside config/pilot.yaml's bounds_wgs84 box, prints the
source file's sha256 and the in-box sample count the way the OSM steps print
theirs (the data-report body and the usgs_dem_sha256 annotation are how the
digest gets back to a session that cannot read job logs), and writes the
clip as an uncompressed float32 GeoTIFF that tools/terrain/dem.py (5.2.3)
reads back.

Standard library only: a small TIFF reader (strips or tiles, no/deflate/LZW
compression, predictors 1-3, one band, integer or float samples) and a
minimal TIFF writer. The first lines of output name the compression and
predictor found, so a layout this reader does not handle fails with the
facts in the report body instead of a bare traceback.
"""

from __future__ import annotations

import hashlib
import math
import struct
import sys
import zlib
from pathlib import Path

TYPE_INFO = {
    1: ("B", 1),
    2: ("c", 1),
    3: ("H", 2),
    4: ("I", 4),
    5: ("II", 8),
    6: ("b", 1),
    7: ("B", 1),
    8: ("h", 2),
    9: ("i", 4),
    10: ("ii", 8),
    11: ("f", 4),
    12: ("d", 8),
}

SAMPLE_FORMATS = {
    (32, 3): "f",
    (64, 3): "d",
    (16, 2): "h",
    (32, 2): "i",
    (16, 1): "H",
    (32, 1): "I",
}


class TiffError(Exception):
    """The tile uses a TIFF layout this clipper does not read."""


def pilot_bounds(path: str = "config/pilot.yaml") -> tuple[float, float, float, float]:
    """(west, east, south, north) from bounds_wgs84, pyyaml or tiny fallback."""
    text = Path(path).read_text(encoding="utf-8")
    bounds = None
    try:
        import yaml  # noqa: PLC0415 - optional, absent in the sandbox

        bounds = yaml.safe_load(text)["bounds_wgs84"]
    except ImportError:
        section = False
        bounds = {}
        for raw in text.splitlines():
            line = raw.split("#", 1)[0].rstrip()
            if not line.strip():
                continue
            if not line.startswith((" ", "\t")):
                section = line.strip().rstrip(":") == "bounds_wgs84"
                continue
            if section:
                key, _, value = line.strip().partition(":")
                bounds[key.strip()] = float(value)
    return (float(bounds["west"]), float(bounds["east"]),
            float(bounds["south"]), float(bounds["north"]))


def parse_ifd(data: bytes) -> tuple[str, dict]:
    """First IFD as {tag: [values]}; ASCII values come back as str."""
    if len(data) < 8 or data[:2] not in (b"II", b"MM"):
        raise TiffError("not a TIFF file (bad byte-order mark)")
    endian = "<" if data[:2] == b"II" else ">"
    magic, ifd_offset = struct.unpack_from(endian + "HI", data, 2)
    if magic != 42:
        raise TiffError(f"not a TIFF file (magic {magic}, expected 42)")
    (count,) = struct.unpack_from(endian + "H", data, ifd_offset)
    tags: dict = {}
    for i in range(count):
        at = ifd_offset + 2 + i * 12
        tag, type_code, n = struct.unpack_from(endian + "HHI", data, at)
        if type_code not in TYPE_INFO:
            raise TiffError(f"tag {tag}: unknown field type {type_code}")
        code, size = TYPE_INFO[type_code]
        total = size * n
        if total <= 4:
            raw = data[at + 8:at + 8 + total]
        else:
            (off,) = struct.unpack_from(endian + "I", data, at + 8)
            raw = data[off:off + total]
        if type_code == 2:
            tags[tag] = raw.split(b"\x00", 1)[0].decode("ascii", "replace")
        elif type_code in (5, 10):
            flat = struct.unpack(endian + code[0] * 2 * n, raw)
            tags[tag] = [flat[k] / flat[k + 1] if flat[k + 1] else 0.0
                         for k in range(0, 2 * n, 2)]
        else:
            tags[tag] = list(struct.unpack(endian + code * n, raw))
    return endian, tags


def _tag1(tags: dict, tag: int, default=None):
    values = tags.get(tag)
    if values is None:
        return default
    if isinstance(values, list):
        return values[0] if values else default
    return values


def lzw_decode(data: bytes, expected: int) -> bytes:
    """TIFF-flavour LZW (MSB-first codes, early width change)."""
    out = bytearray()
    table = [bytes([i]) for i in range(256)] + [b"", b""]
    width = 9
    prev: bytes | None = None
    bitpos = 0
    total_bits = len(data) * 8

    def read_code() -> int | None:
        nonlocal bitpos
        if bitpos + width > total_bits:
            return None
        byte_at = bitpos // 8
        chunk = int.from_bytes(data[byte_at:byte_at + 4].ljust(4, b"\x00"), "big")
        remaining = byte_at * 8 + 32 - bitpos
        code = (chunk >> (remaining - width)) & ((1 << width) - 1)
        bitpos += width
        return code

    while len(out) < expected:
        code = read_code()
        if code is None:
            break
        if code == 256:
            table = [bytes([i]) for i in range(256)] + [b"", b""]
            width = 9
            prev = None
            continue
        if code == 257:
            break
        if prev is None:
            entry = table[code]
        elif code < len(table):
            entry = table[code]
        elif code == len(table):
            entry = prev + prev[:1]
        else:
            raise TiffError(f"LZW code {code} beyond table size {len(table)}")
        out += entry
        if prev is not None:
            table.append(prev + entry[:1])
            if len(table) == (1 << width) - 1 and width < 12:
                width += 1
        prev = entry
    return bytes(out[:expected])


def decode_block(raw: bytes, compression: int, expected: int) -> bytes:
    if compression == 1:
        block = raw
    elif compression in (8, 32946):
        block = zlib.decompress(raw)
    elif compression == 5:
        block = lzw_decode(raw, expected)
    else:
        raise TiffError(f"unsupported compression {compression} "
                        "(this clipper reads none, deflate and LZW)")
    if len(block) < expected:
        raise TiffError(f"decoded block too short: {len(block)} of {expected} bytes")
    return block[:expected]


def undo_predictor(block: bytes, predictor: int, samples: int, bps: int,
                     fmt_code: str, endian: str) -> list:
    """One row (or row slice) of samples with TIFF predictor undone."""
    if predictor == 1:
        return list(struct.unpack(endian + fmt_code * samples, block))
    if predictor == 3:
        # Byte planes: all first bytes, then all second bytes, ... each
        # plane holding differences from the previous sample. Ungroup
        # into interleaved sample bytes, then cumulative-add lane by lane.
        ungrouped = bytearray(len(block))
        for lane in range(bps):
            base = lane * samples
            for i in range(samples):
                ungrouped[i * bps + lane] = block[base + i]
        for i in range(1, samples):
            for lane in range(bps):
                ungrouped[i * bps + lane] = (ungrouped[i * bps + lane]
                                             + ungrouped[(i - 1) * bps + lane]) & 0xFF
        return list(struct.unpack(endian + fmt_code * samples, bytes(ungrouped)))
    if predictor == 2:
        values = list(struct.unpack(endian + fmt_code * samples, block))
        for i in range(1, samples):
            values[i] += values[i - 1]
        return values
    raise TiffError(f"unsupported predictor {predictor}")


class TiffImage:
    """Parsed header facts plus the data window reader."""

    def __init__(self, data: bytes):
        self.data = data
        self.endian, self.tags = parse_ifd(data)
        tags = self.tags
        self.width = int(_tag1(tags, 256))
        self.height = int(_tag1(tags, 257))
        self.bits = int(_tag1(tags, 258, 32))
        sample_format = int(_tag1(tags, 339, 1))
        self.fmt = SAMPLE_FORMATS.get((self.bits, sample_format))
        if self.fmt is None:
            raise TiffError(f"unsupported samples: {self.bits}-bit format {sample_format}")
        self.bps = self.bits // 8
        self.compression = int(_tag1(tags, 259, 1))
        self.predictor = int(_tag1(tags, 317, 1))
        self.samples_per_pixel = int(_tag1(tags, 277, 1))
        if self.samples_per_pixel != 1:
            raise TiffError(f"expected 1 band, found {self.samples_per_pixel}")
        self.planar = int(_tag1(tags, 284, 1))
        if self.planar != 1:
            raise TiffError(f"expected chunky planar configuration, found {self.planar}")
        scale = tags.get(33550)
        tie = tags.get(33922)
        if not scale or not tie:
            raise TiffError("missing geo tags 33550 (pixel scale) / 33922 (tiepoint)")
        self.sx, self.sy = float(scale[0]), float(scale[1])
        self.origin_x = float(tie[3]) - float(tie[0]) * self.sx
        self.origin_y = float(tie[4]) + float(tie[1]) * self.sy
        nodata_text = tags.get(42113)
        self.nodata = None
        if isinstance(nodata_text, str) and nodata_text.strip():
            try:
                self.nodata = float(nodata_text.strip())
            except ValueError:
                self.nodata = None

    def window(self, bounds: tuple[float, float, float, float]) -> tuple[int, int, int, int]:
        """(col0, row0, col1, row1) of pixel centres inside the lon/lat box."""
        west, east, south, north = bounds
        col0 = max(0, math.ceil((west - self.origin_x) / self.sx - 0.5))
        col1 = min(self.width, math.floor((east - self.origin_x) / self.sx - 0.5) + 1)
        row0 = max(0, math.ceil((self.origin_y - north) / self.sy - 0.5))
        row1 = min(self.height, math.floor((self.origin_y - south) / self.sy - 0.5) + 1)
        if col1 <= col0 or row1 <= row0:
            raise TiffError(f"pilot box does not overlap the {self.width}x{self.height} "
                            "tile (computed window is empty)")
        return col0, row0, col1, row1

    def _decode_samples(self, raw: bytes, samples: int) -> list:
        block = decode_block(raw, self.compression, samples * self.samples_per_pixel * self.bps)
        return undo_predictor(block, self.predictor, samples, self.bps,
                              self.fmt, self.endian)

    def read_window(self, win: tuple[int, int, int, int]) -> list[list[float]]:
        col0, row0, col1, row1 = win
        rows: list[list[float]] = []
        if 324 in self.tags:
            tw = int(_tag1(self.tags, 322))
            th = int(_tag1(self.tags, 323))
            offsets = self.tags[324]
            counts = self.tags[325]
            tiles_x = (self.width + tw - 1) // tw
            for r in range(row0, row1):
                tile_row = r // th
                line = [0.0] * (col1 - col0)
                cache: dict[int, list] = {}
                for c in range(col0, col1):
                    tc = c // tw
                    if tc not in cache:
                        idx = tile_row * tiles_x + tc
                        off = int(offsets[idx])
                        raw = self.data[off:off + int(counts[idx])]
                        cache[tc] = self._decode_samples(raw, tw * th)
                    line[c - col0] = float(cache[tc][(r - tile_row * th) * tw + (c - tc * tw)])
                rows.append(line)
            return rows
        offsets = self.tags[273]
        counts = self.tags[279]
        rps = int(_tag1(self.tags, 278, self.height))
        for r in range(row0, row1):
            strip = r // rps
            first_row = strip * rps
            want_rows = min(rps, self.height - first_row)
            if not hasattr(self, "_strip_cache") or self._strip_cache[0] != strip:
                off = int(offsets[strip])
                raw = self.data[off:off + int(counts[strip])]
                samples = self._decode_samples(raw, want_rows * self.width)
                self._strip_cache = (strip, samples)
            else:
                samples = self._strip_cache[1]
            base = (r - first_row) * self.width
            rows.append([float(v) for v in samples[base + col0:base + col1]])
        return rows


def count_stats(rows: list[list[float]], nodata) -> tuple[int, float, float, float]:
    count = 0
    total = 0.0
    lo = math.inf
    hi = -math.inf
    for row in rows:
        for value in row:
            if math.isnan(value):
                continue
            if nodata is not None and value == nodata:
                continue
            count += 1
            total += value
            lo = min(lo, value)
            hi = max(hi, value)
    if count == 0:
        return 0, 0.0, 0.0, 0.0
    return count, lo, hi, total / count


def write_tiff(path: str, rows: list[list[float]], sx: float, sy: float,
               origin_x: float, origin_y: float, nodata) -> None:
    """Uncompressed little-endian float32 GeoTIFF, one strip, one band."""
    height = len(rows)
    width = len(rows[0]) if height else 0
    pixels = bytearray()
    for row in rows:
        pixels += struct.pack("<" + "f" * width, *row)
    nodata_bytes = (f"{nodata:.17g}\x00".encode("ascii")
                    if nodata is not None else b"")
    entries = [
        (256, 4, struct.pack("<I", width)),
        (257, 4, struct.pack("<I", height)),
        (258, 3, struct.pack("<H", 32)),
        (259, 3, struct.pack("<H", 1)),
        (262, 3, struct.pack("<H", 1)),
        (277, 3, struct.pack("<H", 1)),
        (278, 4, struct.pack("<I", height)),
        (284, 3, struct.pack("<H", 1)),
        (339, 3, struct.pack("<H", 3)),
        (33550, 12, struct.pack("<3d", sx, sy, 0.0)),
        (33922, 12, struct.pack("<6d", 0.0, 0.0, 0.0, origin_x, origin_y, 0.0)),
    ]
    if nodata_bytes:
        entries.append((42113, 2, nodata_bytes))
    entries.sort(key=lambda e: e[0])
    n = len(entries) + 2
    ifd_at = 8
    extra_at = ifd_at + 2 + n * 12 + 4
    extra = bytearray()
    packed_entries = []
    for tag, type_code, raw in entries:
        count = len(raw) // TYPE_INFO[type_code][1]
        if len(raw) <= 4:
            field = raw.ljust(4, b"\x00")
        else:
            field = struct.pack("<I", extra_at + len(extra))
            extra += raw
            if len(extra) % 2:
                extra += b"\x00"
        packed_entries.append((tag, type_code, count, field))
    image_at = extra_at + len(extra)
    packed_entries.append((273, 4, 1, struct.pack("<I", image_at)))
    packed_entries.append((279, 4, 1, struct.pack("<I", len(pixels))))
    packed_entries.sort(key=lambda e: e[0])
    out = bytearray(b"II*\x00" + struct.pack("<I", ifd_at))
    out += struct.pack("<H", n)
    for tag, type_code, count, field in packed_entries:
        out += struct.pack("<HHI", tag, type_code, count) + field
    out += struct.pack("<I", 0)
    out += extra
    out += pixels
    Path(path).write_bytes(bytes(out))


def parse_args(argv: list[str]) -> tuple[list[str], str]:
    """Split positional args from --pilot <path> (value consumed, not kept)."""
    positional: list[str] = []
    pilot_path = "config/pilot.yaml"
    i = 1
    while i < len(argv):
        arg = argv[i]
        if arg == "--pilot":
            if i + 1 >= len(argv):
                raise ValueError("--pilot needs a path")
            pilot_path = argv[i + 1]
            i += 2
        elif arg.startswith("--pilot="):
            pilot_path = arg.split("=", 1)[1]
            i += 1
        else:
            positional.append(arg)
            i += 1
    return positional, pilot_path


def main(argv: list[str]) -> int:
    try:
        args, pilot_path = parse_args(argv)
    except ValueError as exc:
        print(f"extract_dem: {exc}", file=sys.stderr)
        return 2
    if len(args) != 2:
        print("usage: extract_dem.py <input.tif> <output.tif> [--pilot config/pilot.yaml]",
              file=sys.stderr)
        return 2
    src, dst = args
    try:
        data = Path(src).read_bytes()
    except OSError as exc:
        print(f"extract_dem: cannot read {src}: {exc}", file=sys.stderr)
        return 1
    digest = hashlib.sha256(data).hexdigest()
    try:
        img = TiffImage(data)
    except (TiffError, struct.error, IndexError, KeyError) as exc:
        print(f"extract_dem: {src}: {exc}", file=sys.stderr)
        return 1
    print(f"dem_tiff: {img.width}x{img.height} compression={img.compression} "
          f"predictor={img.predictor} bits={img.bits} nodata={img.nodata}")
    print(f"extract_dem: source {src} bytes={len(data)} sha256={digest}")
    bounds = pilot_bounds(pilot_path)
    try:
        win = img.window(bounds)
        rows = img.read_window(win)
    except (TiffError, struct.error, IndexError, KeyError) as exc:
        print(f"extract_dem: clip failed: {exc}", file=sys.stderr)
        return 1
    col0, row0, col1, row1 = win
    count, lo, hi, mean = count_stats(rows, img.nodata)
    print(f"extract_dem: window cols {col0}..{col1 - 1} rows {row0}..{row1 - 1} "
          f"({col1 - col0}x{row1 - row0} samples)")
    print(f"extract_dem: samples={count} height_min_m={lo:.2f} "
          f"height_max_m={hi:.2f} mean_m={mean:.2f}")
    if count == 0:
        print("extract_dem: FAIL no valid samples inside the pilot box", file=sys.stderr)
        return 1
    win_origin_x = img.origin_x + col0 * img.sx
    win_origin_y = img.origin_y - row0 * img.sy
    write_tiff(dst, rows, img.sx, img.sy, win_origin_x, win_origin_y, img.nodata)
    print(f"extract_dem: wrote {dst} ({col1 - col0}x{row1 - row0} float32)")
    print(f"extract_dem: sha256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
