#!/usr/bin/env python3
"""DCP1 pack writer (reader added in step 2.4.1). Format: docs/tech/DCP1.md. Stdlib only.

write_pack(path, pack_id, records, bounds=None, schema_version=1)
    records: dict mapping record type name (e.g. "road", "building") to a
    list of record dicts. Values may be int (bool counts as 0/1), float or
    str; a missing key means the field is absent for that record. All present
    values in one column must be the same kind (int/float/str).

"""

import hashlib
import json
import struct
import zlib
from pathlib import Path

MAGIC = b"DCP1"
FORMAT_VERSION = 1
KIND_INT = 0
KIND_FLOAT = 1
KIND_STR = 2


def _zigzag(n):
    return (n << 1) ^ (n >> 63) if n >= 0 else ((-n << 1) - 1)


def _unzigzag(n):
    return (n >> 1) ^ -(n & 1)


def _encode_varint(value):
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


def _decode_varint(data, pos):
    result = 0
    shift = 0
    while True:
        if pos >= len(data):
            raise ValueError("truncated varint in DCP1 body")
        byte = data[pos]
        pos += 1
        result |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return result, pos
        shift += 7
        if shift > 70:
            raise ValueError("varint too long in DCP1 body")


def _kind_of(value):
    if isinstance(value, bool):
        return KIND_INT
    if isinstance(value, int):
        return KIND_INT
    if isinstance(value, float):
        return KIND_FLOAT
    if isinstance(value, str):
        return KIND_STR
    raise TypeError(f"unsupported DCP1 value type: {type(value).__name__}")


def _encode_column(records, field):
    present = [r[field] for r in records if field in r]
    bitmap = bytearray((len(records) + 7) // 8)
    for i, record in enumerate(records):
        if field in record:
            bitmap[i // 8] |= 1 << (i % 8)
    if not present:
        return bytes(bitmap) + bytes([KIND_INT])
    kind = _kind_of(present[0])
    for value in present:
        if _kind_of(value) != kind:
            raise TypeError(f"mixed kinds in column {field!r}")
    out = bytearray(bitmap)
    out.append(kind)
    if kind == KIND_INT:
        prev = 0
        for i, value in enumerate(present):
            delta = int(value) - prev if i else int(value)
            prev = int(value)
            out += _encode_varint(_zigzag(delta))
    elif kind == KIND_FLOAT:
        for value in present:
            out += struct.pack("<d", float(value))
    else:
        for value in present:
            raw = value.encode("utf-8")
            if len(raw) > 0xFFFF:
                raise ValueError(f"string too long in column {field!r}")
            out += struct.pack("<H", len(raw)) + raw
    return bytes(out)


def _encode_body(records):
    out = bytearray()
    counts = {}
    for type_name in sorted(records):
        rows = records[type_name]
        counts[type_name] = len(rows)
        name_raw = type_name.encode("utf-8")
        if len(name_raw) > 255:
            raise ValueError("record type name too long")
        fields = []
        for row in rows:
            for key in row:
                if key not in fields:
                    fields.append(key)
        out.append(len(name_raw))
        out += name_raw
        out += struct.pack("<I", len(rows))
        out += struct.pack("<H", len(fields))
        for field in fields:
            field_raw = field.encode("utf-8")
            if len(field_raw) > 255:
                raise ValueError("field name too long")
            out.append(len(field_raw))
            out += field_raw
        for field in fields:
            out += _encode_column(rows, field)
    return bytes(out), counts


def write_pack(path, pack_id, records, bounds=None, schema_version=1):
    """Write records (dict: type name -> list of dicts) as one DCP1 pack."""
    body_plain, counts = _encode_body(records)
    body = zlib.compress(body_plain)
    header = {
        "version": FORMAT_VERSION,
        "schema_version": int(schema_version),
        "pack_id": str(pack_id),
        "bounds": bounds,
        "record_counts": counts,
        "body_sha256": hashlib.sha256(body).hexdigest(),
    }
    header_raw = json.dumps(header, sort_keys=True, separators=(",", ":")).encode("utf-8")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(MAGIC + struct.pack("<I", len(header_raw)) + header_raw + body)
    return path
