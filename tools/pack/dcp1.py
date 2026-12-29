#!/usr/bin/env python3
"""DCP1 pack writer and reader. Format: docs/tech/DCP1.md. Stdlib only.

write_pack(path, pack_id, records, bounds=None, schema_version=1)
    records: dict mapping record type name (e.g. "road", "building") to a
    list of record dicts. Values may be int (bool counts as 0/1), float or
    str; a missing key means the field is absent for that record. All present
    values in one column must be the same kind (int/float/str).

read_pack(path) -> dict with keys version, schema_version, pack_id, bounds,
record_counts and records (same type -> list-of-dicts shape that was written).
Raises ValueError on bad magic, unknown version, truncated data or a
body_sha256 mismatch.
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
        "body_plain_length": len(body_plain),
    }
    header_raw = json.dumps(header, sort_keys=True, separators=(",", ":")).encode("utf-8")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(MAGIC + struct.pack("<I", len(header_raw)) + header_raw + body)
    return path


def _decode_column(data, pos, count):
    bitmap_len = (count + 7) // 8
    if pos + bitmap_len + 1 > len(data):
        raise ValueError("truncated column in DCP1 body")
    bitmap = data[pos : pos + bitmap_len]
    pos += bitmap_len
    kind = data[pos]
    pos += 1
    present_idx = [i for i in range(count) if bitmap[i // 8] >> (i % 8) & 1]
    values = {}
    if kind == KIND_INT:
        prev = 0
        for j, idx in enumerate(present_idx):
            raw, pos = _decode_varint(data, pos)
            delta = _unzigzag(raw)
            prev = delta if j == 0 else prev + delta
            values[idx] = prev
    elif kind == KIND_FLOAT:
        for idx in present_idx:
            if pos + 8 > len(data):
                raise ValueError("truncated float column in DCP1 body")
            (values[idx],) = struct.unpack_from("<d", data, pos)
            pos += 8
    elif kind == KIND_STR:
        for idx in present_idx:
            if pos + 2 > len(data):
                raise ValueError("truncated string column in DCP1 body")
            (n,) = struct.unpack_from("<H", data, pos)
            pos += 2
            if pos + n > len(data):
                raise ValueError("truncated string value in DCP1 body")
            values[idx] = data[pos : pos + n].decode("utf-8")
            pos += n
    else:
        raise ValueError(f"unknown column kind {kind} in DCP1 body")
    return values, pos


def read_pack(path):
    """Read a DCP1 pack. Returns header fields plus decoded records."""
    data = Path(path).read_bytes()
    if len(data) < 8 or data[:4] != MAGIC:
        raise ValueError("not a DCP1 pack (bad magic)")
    (header_len,) = struct.unpack_from("<I", data, 4)
    header_end = 8 + header_len
    if header_end > len(data):
        raise ValueError("truncated DCP1 header")
    header = json.loads(data[8:header_end].decode("utf-8"))
    if header.get("version") != FORMAT_VERSION:
        raise ValueError(f"unsupported DCP1 version: {header.get('version')!r}")
    body = data[header_end:]
    if hashlib.sha256(body).hexdigest() != header.get("body_sha256"):
        raise ValueError("DCP1 body_sha256 mismatch (pack corrupt)")
    plain = zlib.decompress(body)
    if "body_plain_length" in header and len(plain) != header["body_plain_length"]:
        raise ValueError("DCP1 body_plain_length mismatch")
    records = {}
    pos = 0
    while pos < len(plain):
        name_len = plain[pos]
        pos += 1
        type_name = plain[pos : pos + name_len].decode("utf-8")
        pos += name_len
        (count,) = struct.unpack_from("<I", plain, pos)
        pos += 4
        (field_count,) = struct.unpack_from("<H", plain, pos)
        pos += 2
        fields = []
        for _ in range(field_count):
            flen = plain[pos]
            pos += 1
            fields.append(plain[pos : pos + flen].decode("utf-8"))
            pos += flen
        rows = [dict() for _ in range(count)]
        for field in fields:
            values, pos = _decode_column(plain, pos, count)
            for idx, value in values.items():
                rows[idx][field] = value
        records[type_name] = rows
    return {
        "version": header["version"],
        "schema_version": header["schema_version"],
        "pack_id": header["pack_id"],
        "bounds": header["bounds"],
        "record_counts": header["record_counts"],
        "body_sha256": header["body_sha256"],
        "records": records,
    }
