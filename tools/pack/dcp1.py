#!/usr/bin/env python3
"""DCP1 pack format: writer and reader. See docs/tech/DCP1.md (authority).

Standard library only (struct, json, zlib, hashlib).

File layout:
  magic     4 bytes  ASCII "DCP1"
  version   1 byte   uint8, currently 1
  header_len 4 bytes uint32 little-endian
  header    header_len bytes  UTF-8 JSON, sorted keys, no whitespace
  body      remaining bytes   zlib-compressed columnar record data

Body (pre-compression) is a flat byte stream built with this fixed type
and field order — roads then buildings, fields in the order given by
ROAD_FIELDS / BUILDING_FIELDS:
  uint32 little-endian record count for the type
  one column per field, in field order, values in id-sorted record order

Column encodings:
  i32  delta-coded then zig-zag base-128 varints (little-endian 7-bit
       groups, high bit = continuation). First value is the delta from 0.
  str  uint32 little-endian byte length, then the UTF-8 bytes.
  geom uint32 vertex count, then interleaved zig-zag varints of the
       fixed-point coordinates (lon*1e7, lat*1e7), delta-coded with the
       first vertex absolute.
"""

from __future__ import annotations

import hashlib
import json
import struct
import zlib
from pathlib import Path
from typing import Optional

MAGIC = b"DCP1"
VERSION = 1
SCHEMA_VERSION = 1
ZLIB_LEVEL = 9

ROAD_FIELDS = [
    ("id", "i32"),
    ("src", "str"),
    ("highway", "str"),
    ("name", "str"),
    ("lanes", "i32"),
    ("oneway", "str"),
    ("maxspeed", "i32"),
    ("geom", "geom"),
]
BUILDING_FIELDS = [
    ("id", "i32"),
    ("src", "str"),
    ("building", "str"),
    ("name", "str"),
    ("height", "i32"),
    ("levels", "i32"),
    ("geom", "geom"),
]
TYPE_ORDER = ("roads", "buildings")
TYPE_FIELDS = {"roads": ROAD_FIELDS, "buildings": BUILDING_FIELDS}


# ---------- varints ----------

def _zigzag_encode(n: int) -> int:
    if n >= 0:
        return n << 1
    return ((-n) << 1) - 1


def _zigzag_decode(zz: int) -> int:
    return (zz >> 1) ^ -(zz & 1)


def _write_varint(value: int, out: bytearray) -> None:
    zz = _zigzag_encode(value)
    while True:
        byte = zz & 0x7F
        zz >>= 7
        if zz:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return


def _read_varint(raw: memoryview, pos: int) -> tuple[int, int]:
    result = 0
    shift = 0
    while True:
        if pos >= len(raw):
            raise ValueError("varint truncated")
        byte = raw[pos]
        pos += 1
        result |= (byte & 0x7F) << shift
        if not (byte & 0x80):
            return _zigzag_decode(result), pos
        shift += 7
        if shift > 70:
            raise ValueError("varint too long")


# ---------- columns ----------

def _write_i32_column(values: list[int], out: bytearray) -> None:
    prev = 0
    for value in values:
        _write_varint(value - prev, out)
        prev = value


def _read_i32_column(raw: memoryview, pos: int, count: int) -> tuple[list[int], int]:
    values = []
    prev = 0
    for _ in range(count):
        delta, pos = _read_varint(raw, pos)
        prev += delta
        values.append(prev)
    return values, pos


def _write_str_column(values: list[str], out: bytearray) -> None:
    for value in values:
        encoded = value.encode("utf-8")
        out += struct.pack("<I", len(encoded))
        out += encoded


def _read_str_column(raw: memoryview, pos: int, count: int) -> tuple[list[str], int]:
    values = []
    for _ in range(count):
        if pos + 4 > len(raw):
            raise ValueError("str length truncated")
        (length,) = struct.unpack_from("<I", raw, pos)
        pos += 4
        if pos + length > len(raw):
            raise ValueError("str bytes truncated")
        values.append(bytes(raw[pos:pos + length]).decode("utf-8"))
        pos += length
    return values, pos


def _to_fixed(value: float) -> int:
    return round(value * 10000000)


def _write_geom_column(values: list[list], out: bytearray) -> None:
    for vertices in values:
        vertices = vertices or []
        out += struct.pack("<I", len(vertices))
        prev_lon = 0
        prev_lat = 0
        for lon, lat in vertices:
            ix = _to_fixed(float(lon))
            iy = _to_fixed(float(lat))
            _write_varint(ix - prev_lon, out)
            _write_varint(iy - prev_lat, out)
            prev_lon = ix
            prev_lat = iy


def _read_geom_column(raw: memoryview, pos: int, count: int) -> tuple[list[list], int]:
    values = []
    for _ in range(count):
        if pos + 4 > len(raw):
            raise ValueError("geom vertex count truncated")
        (nverts,) = struct.unpack_from("<I", raw, pos)
        pos += 4
        vertices = []
        prev_lon = 0
        prev_lat = 0
        for _ in range(nverts):
            d_lon, pos = _read_varint(raw, pos)
            d_lat, pos = _read_varint(raw, pos)
            prev_lon += d_lon
            prev_lat += d_lat
            vertices.append((prev_lon / 10000000.0, prev_lat / 10000000.0))
        values.append(vertices)
    return values, pos


def _column_writer(kind: str):
    return {"i32": _write_i32_column, "str": _write_str_column, "geom": _write_geom_column}[kind]


def _column_reader(kind: str):
    return {"i32": _read_i32_column, "str": _read_str_column, "geom": _read_geom_column}[kind]


def _build_body(records: dict) -> bytes:
    out = bytearray()
    for type_name in TYPE_ORDER:
        rows = sorted(records.get(type_name, []), key=lambda r: int(r["id"]))
        out += struct.pack("<I", len(rows))
        for field, kind in TYPE_FIELDS[type_name]:
            if kind == "i32":
                values = [int(r.get(field, 0)) for r in rows]
            elif kind == "str":
                values = [str(r.get(field, "")) for r in rows]
            else:  # geom
                values = [r.get(field, []) for r in rows]
            _column_writer(kind)(values, out)
    return bytes(out)


def _fixed_point_bounds(records: dict) -> Optional[dict]:
    min_lon = min_lat = None
    max_lon = max_lat = None
    for type_name in TYPE_ORDER:
        for record in records.get(type_name, []):
            for lon, lat in record.get("geom", []) or []:
                ix = _to_fixed(float(lon))
                iy = _to_fixed(float(lat))
                if min_lon is None or ix < min_lon:
                    min_lon = ix
                if max_lon is None or ix > max_lon:
                    max_lon = ix
                if min_lat is None or iy < min_lat:
                    min_lat = iy
                if max_lat is None or iy > max_lat:
                    max_lat = iy
    if min_lon is None:
        return None
    return {
        "west": round(min_lon / 10000000.0, 7),
        "south": round(min_lat / 10000000.0, 7),
        "east": round(max_lon / 10000000.0, 7),
        "north": round(max_lat / 10000000.0, 7),
    }


def write_pack(path, pack_id: str, records: dict) -> None:
    """Write one DCP1 pack. Same records + pack_id -> byte-identical file."""
    path = Path(path)
    body = _build_body(records)
    compressed = zlib.compress(body, ZLIB_LEVEL)
    header = {
        "bounds": _fixed_point_bounds(records),
        "body_sha256": hashlib.sha256(compressed).hexdigest(),
        "counts": {type_name: len(records.get(type_name, [])) for type_name in TYPE_ORDER},
        "pack_id": pack_id,
        "schema_version": SCHEMA_VERSION,
    }
    header_bytes = json.dumps(header, sort_keys=True, separators=(",", ":")).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(MAGIC)
        fh.write(struct.pack("B", VERSION))
        fh.write(struct.pack("<I", len(header_bytes)))
        fh.write(header_bytes)
        fh.write(compressed)


def read_pack(path) -> tuple[dict, dict]:
    """Read a DCP1 pack. Returns (header, records). Raises ValueError on any
    bad magic, unsupported version/schema, truncated data or sha256 mismatch."""
    raw_bytes = Path(path).read_bytes()
    if len(raw_bytes) < 9:
        raise ValueError("file too small for DCP1 header")
    if raw_bytes[:4] != MAGIC:
        raise ValueError("bad magic (expected DCP1)")
    version = raw_bytes[4]
    if version != VERSION:
        raise ValueError(f"unsupported version {version}")
    (header_len,) = struct.unpack_from("<I", raw_bytes, 5)
    header_end = 9 + header_len
    if len(raw_bytes) < header_end:
        raise ValueError("header truncated")
    try:
        header = json.loads(raw_bytes[9:header_end])
    except json.JSONDecodeError as exc:
        raise ValueError(f"header is not valid JSON: {exc}") from exc
    if not isinstance(header, dict):
        raise ValueError("header is not a JSON object")
    if header.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"unsupported schema_version {header.get('schema_version')}")

    body = raw_bytes[header_end:]
    digest = hashlib.sha256(body).hexdigest()
    if digest != header.get("body_sha256"):
        raise ValueError("body sha256 mismatch (corrupt pack?)")
    try:
        raw = zlib.decompress(body)
    except zlib.error as exc:
        raise ValueError(f"body is not a zlib stream: {exc}") from exc

    view = memoryview(raw)
    pos = 0
    records: dict[str, list[dict]] = {}
    for type_name in TYPE_ORDER:
        count = int(header["counts"].get(type_name, 0))
        if pos + 4 > len(view):
            raise ValueError(f"{type_name} count truncated")
        (body_count,) = struct.unpack_from("<I", view, pos)
        if body_count != count:
            raise ValueError(f"{type_name} count mismatch (header {count}, body {body_count})")
        pos += 4
        columns: dict[str, list] = {}
        for field, kind in TYPE_FIELDS[type_name]:
            columns[field], pos = _column_reader(kind)(view, pos, count)
        rows = []
        for i in range(count):
            row = {field: columns[field][i] for field, _ in TYPE_FIELDS[type_name]}
            row["geom"] = list(row["geom"]) if row["geom"] else []
            rows.append(row)
        records[type_name] = rows

    if pos != len(view):
        raise ValueError("trailing bytes after body")
    return header, records


def body_sha256(path) -> str:
    """sha256 of the compressed body bytes of a pack (used by parity checks)."""
    raw_bytes = Path(path).read_bytes()
    (header_len,) = struct.unpack_from("<I", raw_bytes, 5)
    return hashlib.sha256(raw_bytes[9 + header_len:]).hexdigest()


# Backwards-friendly alias kept for callers that want the whole digest story.
__all__ = ["MAGIC", "VERSION", "SCHEMA_VERSION", "write_pack", "read_pack", "body_sha256"]
