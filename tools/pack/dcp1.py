#!/usr/bin/env python3
"""DCP1 pack writer and reader (see docs/tech/DCP1.md).

A DCP1 file is: magic ``DCP1`` (4 B), version (1 B), header length (4 B
little-endian), a JSON header, then a zlib-compressed columnar body. Integer
columns are delta-coded. Pure standard library: ``struct``, ``json``, ``zlib``,
``hashlib``.

``write_pack`` infers the field schema from the records. ``read_pack`` (added
in step 2.4.1) returns the same records.
"""

import hashlib
import json
import struct
import zlib

MAGIC = b"DCP1"
VERSION = 1
SCHEMA = 1

# Storage type tags (see docs/tech/DCP1.md, "Field types").
TYPE_INT = "i"
TYPE_FLOAT = "f"
TYPE_STRING = "s"

# Field kinds: "scalar" or "points". "points" declares that an int column holds
# a flat sequence of (x, y) pairs (see the points field in the field table).
KIND_SCALAR = "scalar"
KIND_POINTS = "points"


def _infer_type(values):
    """Infer the storage type tag from a list of field values."""
    if not values:
        return TYPE_INT
    first = values[0]
    if isinstance(first, bool):
        return TYPE_INT
    if isinstance(first, int):
        return TYPE_INT
    if isinstance(first, float):
        return TYPE_FLOAT
    if isinstance(first, str):
        return TYPE_STRING
    if isinstance(first, (list, tuple)):
        return TYPE_INT  # points: a flat int column
    raise TypeError("cannot infer type for value %r" % (first,))


def _flatten_points(column_values):
    """Build the flat int sequence for a points column, with per-record counts.

    ``column_values`` is the list of the field's value for each record; each
    value is a list of (x, y) pairs. The column is a single delta-coded int
    sequence: for each record, a point count, then that record's x and y
    values in order. The reader walks it the same way (see ``read_pack``).
    """
    flat = []
    for points in column_values:
        flat.append(len(points))
        for point in points:
            flat.append(int(point[0]))
            flat.append(int(point[1]))
    return flat


def _delta_encode(values):
    """Delta-encode a list of ints: first as-is, each later = current - prev."""
    out = []
    prev = 0
    for v in values:
        d = int(v) - prev
        out.append(d)
        prev = int(v)
    return out


def _encode_column(type_tag, values):
    """Encode one column's values (after the type tag) into bytes."""
    if type_tag == TYPE_INT:
        if values and isinstance(values[0], (list, tuple)):
            flat = _flatten_points(values)
            deltas = _delta_encode(flat)
        else:
            deltas = _delta_encode(values)
        return b"".join(struct.pack("<i", d) for d in deltas)
    if type_tag == TYPE_FLOAT:
        return b"".join(struct.pack("<f", float(v)) for v in values)
    if type_tag == TYPE_STRING:
        parts = []
        for v in values:
            b = str(v).encode("utf-8")
            if len(b) > 0xFFFF:
                raise ValueError("string too long for 2-byte length: %d" % len(b))
            parts.append(struct.pack("<H", len(b)))
            parts.append(b)
        return b"".join(parts)
    raise ValueError("unknown type tag: %r" % type_tag)


def _schema_from_records(records):
    """Infer field_names, field_types, field_kinds from a list of record dicts.

    Field order is first-seen across the records. Missing keys are filled with
    a zero/empty value of the inferred type at write time.
    """
    field_names = []
    seen = set()
    for rec in records:
        for key in rec:
            if key not in seen:
                seen.add(key)
                field_names.append(key)
    field_types = []
    field_kinds = []
    for name in field_names:
        values = [rec.get(name) for rec in records]
        t = _infer_type(values)
        field_types.append(t)
        kind = KIND_POINTS if (values and isinstance(values[0], (list, tuple))) else KIND_SCALAR
        field_kinds.append(kind)
    return field_names, field_types, field_kinds


def write_pack(path, pack_id, records, bounds=None):
    """Write a DCP1 pack to ``path``.

    ``records`` is a list of dicts. The field schema (names, storage types,
    and scalar/points kinds) is inferred from the records. Integers are
    delta-coded; points fields (list of (x, y) tuples) are flattened to a flat
    delta-coded int column. The whole body is zlib-compressed.
    """
    field_names, field_types, field_kinds = _schema_from_records(records)

    # Build the columnar body: one type-tagged column per field, in order.
    columns = []
    for name, t in zip(field_names, field_types):
        values = [rec.get(name) for rec in records]
        columns.append(t.encode("ascii") + _encode_column(t, values))
    body = b"".join(columns)

    compressed = zlib.compress(body)
    body_sha256 = hashlib.sha256(compressed).hexdigest()

    header = {
        "pack_id": pack_id,
        "schema": SCHEMA,
        "record_count": len(records),
        "field_names": field_names,
        "field_types": field_types,
        "field_kinds": field_kinds,
        "bounds": bounds or {},
        "body_sha256": body_sha256,
    }
    header_bytes = json.dumps(header, separators=(",", ":")).encode("utf-8")

    out = MAGIC + struct.pack("<B", VERSION) + struct.pack("<I", len(header_bytes)) + header_bytes + compressed
    with open(path, "wb") as fh:
        fh.write(out)
    return out


def read_pack(path):
    """Read a DCP1 pack from ``path`` and return the records.

    Returns a list of dicts, the same records ``write_pack`` was given. The
    field schema comes from the header. Integers are delta-decoded; points
    columns are walked as per-record (count, x, y, ...) segments.
    """
    with open(path, "rb") as fh:
        data = fh.read()

    if data[:4] != MAGIC:
        raise ValueError("not a DCP1 file (bad magic)")
    version = data[4]
    if version != VERSION:
        raise ValueError("unsupported DCP1 version %d" % version)
    header_len = struct.unpack("<I", data[5:9])[0]
    header = json.loads(data[9 : 9 + header_len].decode("utf-8"))
    body = zlib.decompress(data[9 + header_len :])

    if hashlib.sha256(zlib.compress(body)).hexdigest() != header["body_sha256"]:
        raise ValueError("body sha256 mismatch")

    field_names = header["field_names"]
    field_types = header["field_types"]
    field_kinds = header.get("field_kinds", [KIND_SCALAR] * len(field_names))
    record_count = header["record_count"]

    pos = 0
    columns = []
    for name, t, kind in zip(field_names, field_types, field_kinds):
        tag = body[pos : pos + 1].decode("ascii")
        pos += 1
        if tag != t:
            raise ValueError("type tag mismatch for field %s: %r != %r" % (name, tag, t))
        values, pos = _decode_column(body, pos, t, kind, record_count)
        columns.append(values)

    records = []
    for i in range(record_count):
        rec = {}
        for name, values in zip(field_names, columns):
            rec[name] = values[i]
        records.append(rec)
    return records


def _delta_decode(buf, pos, count):
    """Delta-decode ``count`` signed 32-bit ints from ``buf`` at ``pos``."""
    values = []
    prev = 0
    for _ in range(count):
        (d,) = struct.unpack_from("<i", buf, pos)
        pos += 4
        prev = prev + d
        values.append(prev)
    return values, pos


def _decode_column(buf, pos, type_tag, kind, record_count):
    """Decode one column's values from ``buf`` at ``pos``.

    Returns (values, new_pos). ``values`` is a list of length ``record_count``.
    """
    if type_tag == TYPE_INT:
        if kind == KIND_POINTS:
            # The whole column is one continuous delta-coded int sequence:
            # per record, a count, then that record's x, y values. Decode
            # incrementally, carrying ``prev`` across records and points.
            values = []
            prev = 0
            for _ in range(record_count):
                (d,) = struct.unpack_from("<i", buf, pos)
                pos += 4
                prev = prev + d
                count = prev
                points = []
                for _ in range(count):
                    (dx,) = struct.unpack_from("<i", buf, pos)
                    pos += 4
                    prev = prev + dx
                    x = prev
                    (dy,) = struct.unpack_from("<i", buf, pos)
                    pos += 4
                    prev = prev + dy
                    y = prev
                    points.append((x, y))
                values.append(points)
            return values, pos
        values, pos = _delta_decode(buf, pos, record_count)
        return values, pos
    if type_tag == TYPE_FLOAT:
        values = []
        for _ in range(record_count):
            (v,) = struct.unpack_from("<f", buf, pos)
            pos += 4
            values.append(v)
        return values, pos
    if type_tag == TYPE_STRING:
        values = []
        for _ in range(record_count):
            (len_,) = struct.unpack_from("<H", buf, pos)
            pos += 2
            s = buf[pos : pos + len_].decode("utf-8")
            pos += len_
            values.append(s)
        return values, pos
    raise ValueError("unknown type tag: %r" % type_tag)
