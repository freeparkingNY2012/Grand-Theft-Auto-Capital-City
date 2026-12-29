#!/usr/bin/env python3
"""DTM1 height tile writer and reader. Python standard library only.

The format is specified in docs/tech/TERRAIN.md. One tile holds a square piece
of ground: 33 x 33 int16 heights in decimetres, row-major, row 0 at the south
edge, col 0 at the west edge.

    header = write_tile(path, "T_3_1", samples, bounds_wgs84, bounds_mm, post_m, source)
    tile   = read_tile(path)          # {"header": dict, "samples": [[int, ...], ...]}

`samples[row][col]`, heights in decimetres, `-32768` means no data.
"""

from __future__ import annotations

import hashlib
import json
import struct
import zlib
from pathlib import Path

MAGIC = b"DTM1"
VERSION = 1
SCHEMA = 1
NODATA = -32768
SAMPLE_TYPE = "int16"
UNIT = "dm"


def _pack_samples(samples) -> bytes:
    rows = len(samples)
    columns = len(samples[0]) if rows else 0
    body = bytearray(rows * columns * 2)
    at = 0
    for row in samples:
        if len(row) != columns:
            raise ValueError("every row must have the same number of samples")
        for value in row:
            value = int(value)
            if not -32768 <= value <= 32767:
                raise ValueError(f"sample {value} does not fit in int16")
            struct.pack_into("<h", body, at, value)
            at += 2
    return bytes(body)


def _unpack_samples(body: bytes, columns: int, rows: int):
    expected = columns * rows * 2
    if len(body) != expected:
        raise ValueError(f"body is {len(body)} bytes, header says {expected}")
    samples = []
    at = 0
    for _row in range(rows):
        samples.append([struct.unpack_from("<h", body, at + 2 * i)[0] for i in range(columns)])
        at += columns * 2
    return samples


def write_tile(
    path,
    tile_id: str,
    samples,
    bounds_wgs84=None,
    bounds_mm=None,
    post_m: float = 16.0,
    source: str = "PROC",
    extra_header: dict = None,
) -> dict:
    """Write one DTM1 file. Returns the header that was written."""
    rows = len(samples)
    columns = len(samples[0]) if rows else 0
    if rows == 0 or columns == 0:
        raise ValueError("a tile needs at least one sample")

    body = _pack_samples(samples)
    compressed = zlib.compress(body, 9)

    if bounds_wgs84 is None:
        bounds_wgs84 = {"west": 0.0, "east": 0.0, "south": 0.0, "north": 0.0}
    if bounds_mm is None:
        bounds_mm = {"west": 0, "east": 0, "south": 0, "north": 0}

    header = {
        "format": "DTM1",
        "version": VERSION,
        "schema": SCHEMA,
        "tile_id": str(tile_id),
        "bounds_wgs84": {k: float(bounds_wgs84[k]) for k in ("west", "east", "south", "north")},
        "bounds_mm": {k: int(bounds_mm[k]) for k in ("west", "east", "south", "north")},
        "crs_data": "EPSG:4326",
        "crs_local": "EPSG:32618",
        "columns": columns,
        "rows": rows,
        "post_m": float(post_m),
        "sample_type": SAMPLE_TYPE,
        "unit": UNIT,
        "nodata": NODATA,
        "source": str(source),
        "body_length": len(compressed),
        "body_plain_length": len(body),
        "body_sha256": hashlib.sha256(compressed).hexdigest(),
    }
    if extra_header:
        for key, value in extra_header.items():
            if key in header:
                raise ValueError(f"extra_header may not replace the required key {key!r}")
            header[key] = value

    header_bytes = json.dumps(
        header, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")

    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("wb") as handle:
        handle.write(MAGIC)
        handle.write(struct.pack("<H", VERSION))
        handle.write(struct.pack("<I", len(header_bytes)))
        handle.write(header_bytes)
        handle.write(compressed)
    return header


def read_tile(path) -> dict:
    """Read one DTM1 file. Returns {"header": dict, "samples": [[int, ...], ...]}."""
    raw = Path(path).read_bytes()
    if len(raw) < 10 or raw[:4] != MAGIC:
        raise ValueError(f"{path}: not a DTM1 file (bad magic)")
    version, header_length = struct.unpack("<HI", raw[4:10])
    if version != VERSION:
        raise ValueError(f"{path}: DTM1 version {version} is not supported")
    header_end = 10 + header_length
    if header_end > len(raw):
        raise ValueError(f"{path}: header length {header_length} runs past the end of the file")
    header = json.loads(raw[10:header_end].decode("utf-8"))
    if header.get("schema") != SCHEMA:
        raise ValueError(f"{path}: schema {header.get('schema')} does not match this reader's {SCHEMA}")
    body = raw[header_end:]
    if header.get("body_length") != len(body):
        raise ValueError(
            f"{path}: body_length {header.get('body_length')} but {len(body)} bytes are present"
        )
    if header.get("body_sha256") != hashlib.sha256(body).hexdigest():
        raise ValueError(f"{path}: body sha256 does not match the header")

    columns = int(header.get("columns", 0))
    rows = int(header.get("rows", 0))
    plain = zlib.decompress(body)
    if header.get("body_plain_length") != len(plain):
        raise ValueError(
            f"{path}: body_plain_length {header.get('body_plain_length')} but {len(plain)} bytes inflated"
        )
    return {"header": header, "samples": _unpack_samples(plain, columns, rows)}
