#!/usr/bin/env python3
"""DCP1 pack format — writer and reader.

Follows docs/tech/DCP1.md exactly. Uses only the Python standard library
(struct, json, zlib, hashlib). A pack is:

    magic "DCP1" (4 bytes) | version uint32 LE | JSON header (UTF-8) | body

The body is column-major (one column per field, in schema order), integers
delta-coded, then zlib-compressed. The header's sha256 is over the raw
(uncompressed) body.
"""
import hashlib
import json
import struct
import zlib

MAGIC = b"DCP1"
VERSION = 1
SCHEMA_VERSION = 1

# Field order per record type: (field_name, kind). Kind is one of
# "int", "float", "str", "bool". The order here is the column order in the body.
SCHEMA = {
    "road": [
        ("way_id", "int"),
        ("highway", "str"),
        ("name", "str"),
        ("lanes", "int"),
        ("oneway", "bool"),
        ("maxspeed", "int"),
        ("node_east", "int"),
        ("node_north", "int"),
    ],
    "building": [
        ("way_id", "int"),
        ("building", "str"),
        ("height", "int"),
        ("building_levels", "int"),
        ("name", "str"),
        ("ring_east", "int"),
        ("ring_north", "int"),
    ],
}

# Fields that carry pack coordinates (used to derive bounds when not supplied).
_COORD_FIELDS = {"node_east", "node_north", "ring_east", "ring_north"}


def detect_type(records):
    """Infer the record type from the keys of the first record."""
    if not records:
        raise ValueError("cannot detect record type from an empty record list")
    keys = set(records[0].keys())
    if "highway" in keys:
        return "road"
    if "building" in keys:
        return "building"
    raise ValueError(f"unknown record type, keys: {sorted(keys)}")


def _encode_column(kind, values):
    """Encode one column's values into bytes per the DCP1 field kind."""
    out = bytearray()
    if kind == "int":
        prev = 0
        for v in values:
            delta = int(v) - prev
            out += struct.pack("<q", delta)
            prev = int(v)
    elif kind == "float":
        for v in values:
            out += struct.pack("<d", float(v))
    elif kind == "str":
        for v in values:
            b = str(v).encode("utf-8")
            out += struct.pack("<I", len(b))
            out += b
    elif kind == "bool":
        for v in values:
            out += b"\x01" if v else b"\x00"
    else:
        raise ValueError(f"unknown field kind: {kind}")
    return bytes(out)


def _decode_column(kind, data, offset, count):
    """Decode `count` values of one column from data starting at offset.

    Returns (values, new_offset). The column length is implied by `count` and
    the fixed size per value (int/float = 8 bytes, bool = 1 byte) or by the
    per-value length prefix for strings.
    """
    values = []
    if kind == "int":
        prev = 0
        for _ in range(count):
            (delta,) = struct.unpack_from("<q", data, offset)
            offset += 8
            prev = prev + delta
            values.append(prev)
    elif kind == "float":
        for _ in range(count):
            (v,) = struct.unpack_from("<d", data, offset)
            offset += 8
            values.append(v)
    elif kind == "str":
        for _ in range(count):
            (n,) = struct.unpack_from("<I", data, offset)
            offset += 4
            values.append(data[offset:offset + n].decode("utf-8"))
            offset += n
    elif kind == "bool":
        for _ in range(count):
            values.append(bool(data[offset]))
            offset += 1
    else:
        raise ValueError(f"unknown field kind: {kind}")
    return values, offset


def _derive_bounds(records, fields):
    """Derive a bounds box from the coordinate columns present in the records."""
    easts, norths = [], []
    for r in records:
        for name, _kind in fields:
            if name in _COORD_FIELDS and name.endswith("_east"):
                easts.append(float(r[name]))
            if name in _COORD_FIELDS and name.endswith("_north"):
                norths.append(float(r[name]))
    if not easts or not norths:
        return {"west": 0.0, "south": 0.0, "east": 0.0, "north": 0.0}
    return {
        "west": min(easts),
        "south": min(norths),
        "east": max(easts),
        "north": max(norths),
    }


def write_pack(path, pack_id, records):
    """Write a DCP1 pack to `path` from a list of record dicts."""
    rtype = detect_type(records)
    fields = SCHEMA[rtype]

    # Build columns in schema order.
    columns = []
    for name, kind in fields:
        columns.append(_encode_column(kind, [r[name] for r in records]))
    raw_body = b"".join(columns)

    header = {
        "pack_id": pack_id,
        "bounds": _derive_bounds(records, fields),
        "record_count": len(records),
        "schema_version": SCHEMA_VERSION,
        "sha256": hashlib.sha256(raw_body).hexdigest(),
    }

    compressed = zlib.compress(raw_body)
    with open(path, "wb") as fh:
        fh.write(MAGIC)
        fh.write(struct.pack("<I", VERSION))
        fh.write(json.dumps(header, separators=(",", ":")).encode("utf-8"))
        fh.write(compressed)


def read_pack(path):
    """Read a DCP1 pack from `path` and return the list of record dicts."""
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:4] != MAGIC:
        raise ValueError("bad magic")
    (version,) = struct.unpack_from("<I", data, 4)
    if version != VERSION:
        raise ValueError(f"unsupported version: {version}")
    # Header JSON starts at byte 8; find the matching closing brace for the
    # top-level object (the header contains a nested `bounds` object, so a
    # naive first-`}` search would cut the header short).
    header_start = 8
    depth = 0
    brace = None
    in_str = False
    esc = False
    for i in range(header_start, len(data)):
        c = data[i:i + 1]
        if in_str:
            if esc:
                esc = False
            elif c == b"\\":
                esc = True
            elif c == b'"':
                in_str = False
            continue
        if c == b'"':
            in_str = True
        elif c == b"{":
            depth += 1
        elif c == b"}":
            depth -= 1
            if depth == 0:
                brace = i
                break
    header = json.loads(data[header_start:brace + 1].decode("utf-8"))
    body = zlib.decompress(data[brace + 1:])
    if hashlib.sha256(body).hexdigest() != header["sha256"]:
        raise ValueError("sha256 mismatch: body is corrupt")

    # Detect type: try each schema, decoding exactly record_count values per
    # column; pick the one that consumes the whole body cleanly.
    count = header["record_count"]
    for rtype, fields in SCHEMA.items():
        columns = []
        offset = 0
        try:
            for _name, kind in fields:
                values, offset = _decode_column(kind, body, offset, count)
                columns.append(values)
        except struct.error:
            continue  # this schema does not match the body
        if offset == len(body):
            records = []
            for i in range(count):
                records.append({name: columns[j][i] for j, (name, _k) in enumerate(fields)})
            return records
    raise ValueError("could not decode pack with any known schema")
