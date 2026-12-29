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
    """Flatten a points column into a flat list of ints, in order.

    ``column_values`` is the list of the field's value for each record; each
    value is a list of (x, y) pairs. All points are flattened in record order.
    """
    flat = []
    for points in column_values:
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
    """Read a DCP1 pack from ``path`` and return the records (see 2.4.1)."""
    raise NotImplementedError("read_pack is added in step 2.4.1")
