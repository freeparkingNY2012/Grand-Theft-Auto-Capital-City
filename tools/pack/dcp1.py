#!/usr/bin/env python3
"""DCP1 pack writer and reader. Implements docs/tech/DCP1.md.

Standard library only: struct, json, zlib, hashlib. The format is
deterministic: same inputs give byte-identical packs.
"""
import hashlib
import json
import struct
import zlib

MAGIC = b"DCP1"
VERSION = 1
SCHEMA = 1

# Field order is fixed by the schema, not by input order, so re-running the
# pipeline over unchanged data produces byte-identical packs (determinism).
# Each field is (name, kind) where kind is one of:
#   'int'   -> delta-coded signed 64-bit big-endian
#   'float' -> IEEE-754 double big-endian
#   'str'   -> length-prefixed UTF-8 (4-byte unsigned big-endian length)
#   'bool'  -> one byte (0 or 1)
ROAD_FIELDS = [
    ("id", "int"), ("x1", "float"), ("y1", "float"),
    ("x2", "float"), ("y2", "float"), ("width", "float"),
    ("lanes", "int"), ("oneway", "bool"), ("maxspeed", "float"),
    ("name", "str"), ("src", "str"),
]
BUILDING_FIELDS = [
    ("id", "int"), ("ring", "str"), ("height", "float"),
    ("levels", "int"), ("name", "str"), ("src", "str"),
]

SCHEMA_FIELDS = {
    "road": ROAD_FIELDS,
    "building": BUILDING_FIELDS,
}


def _enc_len_str(s):
    b = s.encode("utf-8")
    return struct.pack(">I", len(b)) + b


def _enc_int_column(values):
    """Delta-coded signed 64-bit big-endian column."""
    out = bytearray()
    prev = 0
    for v in values:
        delta = int(v) - prev
        out += struct.pack(">q", delta)
        prev = int(v)
    return bytes(out)


def _enc_float_column(values):
    out = bytearray()
    for v in values:
        out += struct.pack(">d", float(v))
    return bytes(out)


def _enc_str_column(values):
    out = bytearray()
    for v in values:
        out += _enc_len_str("" if v is None else str(v))
    return bytes(out)


def _enc_bool_column(values):
    out = bytearray()
    for v in values:
        out += bytes([1 if v else 0])
    return bytes(out)


def _encode_column(kind, values):
    if kind == "int":
        return _enc_int_column(values)
    if kind == "float":
        return _enc_float_column(values)
    if kind == "str":
        return _enc_str_column(values)
    if kind == "bool":
        return _enc_bool_column(values)
    raise ValueError(f"unknown field kind: {kind}")


def _encode_body(records):
    """Encode the columnar body. records: {type_name: [ {field: value}, ... ]}."""
    out = bytearray()
    # Fixed record-type order for determinism.
    for type_name in sorted(records):
        fields = SCHEMA_FIELDS[type_name]
        rows = records[type_name]
        out += _enc_len_str(type_name)
        # One column per field, in schema order.
        for field_name, kind in fields:
            values = [row.get(field_name) for row in rows]
            out += _encode_column(kind, values)
    return bytes(out)


def write_pack(path, pack_id, records, bounds=None, schema=SCHEMA):
    """Write a DCP1 pack to path.

    records: dict {type_name: [ {field: value}, ... ]}.
    bounds:  dict {west, south, east, north} in EPSG:32618 metres.
    """
    body = _encode_body(records)
    body_sha = hashlib.sha256(body).hexdigest()
    body_len = len(body)

    record_counts = {t: len(rows) for t, rows in records.items()}
    header = {
        "pack_id": pack_id,
        "bounds": bounds or {},
        "records": record_counts,
        "schema": schema,
        "body_sha256": body_sha,
        "body_len": body_len,
    }
    header_bytes = (json.dumps(header, separators=(",", ":")) + "\n").encode("utf-8")

    compressed = zlib.compress(body)
    with open(path, "wb") as fh:
        fh.write(MAGIC)
        fh.write(struct.pack(">I", VERSION))
        fh.write(header_bytes)
        fh.write(compressed)
    return header


def _dec_len_str(buf, pos):
    (n,) = struct.unpack_from(">I", buf, pos)
    pos += 4
    s = buf[pos:pos + n].decode("utf-8")
    pos += n
    return s, pos


def _dec_int_column(buf, pos, count):
    out = []
    prev = 0
    for _ in range(count):
        (delta,) = struct.unpack_from(">q", buf, pos)
        pos += 8
        prev = prev + delta
        out.append(prev)
    return out, pos


def _dec_float_column(buf, pos, count):
    out = []
    for _ in range(count):
        (v,) = struct.unpack_from(">d", buf, pos)
        pos += 8
        out.append(v)
    return out, pos


def _dec_str_column(buf, pos, count):
    out = []
    for _ in range(count):
        (n,) = struct.unpack_from(">I", buf, pos)
        pos += 4
        out.append(buf[pos:pos + n].decode("utf-8"))
        pos += n
    return out, pos


def _dec_bool_column(buf, pos, count):
    out = []
    for _ in range(count):
        out.append(bool(buf[pos]))
        pos += 1
    return out, pos


def _decode_column(kind, buf, pos, count):
    if kind == "int":
        return _dec_int_column(buf, pos, count)
    if kind == "float":
        return _dec_float_column(buf, pos, count)
    if kind == "str":
        return _dec_str_column(buf, pos, count)
    if kind == "bool":
        return _dec_bool_column(buf, pos, count)
    raise ValueError(f"unknown field kind: {kind}")


def read_pack(path):
    """Read a DCP1 pack. Returns (header, records) where records is
    {type_name: [ {field: value}, ... ]}."""
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:4] != MAGIC:
        raise ValueError("not a DCP1 file (bad magic)")
    (version,) = struct.unpack_from(">I", data, 4)
    if version != VERSION:
        raise ValueError(f"unsupported DCP1 version: {version}")
    nl = data.index(b"\n", 8)
    header = json.loads(data[8:nl].decode("utf-8"))
    body = zlib.decompress(data[nl + 1:])
    if len(body) != header["body_len"]:
        raise ValueError("body length mismatch")
    if hashlib.sha256(body).hexdigest() != header["body_sha256"]:
        raise ValueError("body sha256 mismatch")

    records = {}
    pos = 0
    while pos < len(body):
        type_name, pos = _dec_len_str(body, pos)
        fields = SCHEMA_FIELDS[type_name]
        count = header["records"].get(type_name, 0)
        columns = {}
        for field_name, kind in fields:
            values, pos = _decode_column(kind, body, pos, count)
            columns[field_name] = values
        rows = [{f: columns[f][i] for f, _ in fields} for i in range(count)]
        records[type_name] = rows
    return header, records
