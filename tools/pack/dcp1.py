#!/usr/bin/env python3
"""DCP1 pack writer and reader. Python standard library only.

The format is specified in docs/tech/DCP1.md, and the schema 2 additions in
docs/tech/DCP2.md (D-054). This module is the reference implementation;
game/world/streaming/dcp1_reader.gd must agree with it, and tools/parity.sh
checks that they do.

write_pack() writes `schema 2` by default (pass schema=1 for the older record
list); read_pack() accepts both and, for a schema 1 file, reports the twelve
schema 2 road fields as 0/"" with src = "UNKNOWN".

In-memory record shape
----------------------
A record is a dict. Geometry is a list of integer (x_mm, y_mm) points in
EPSG:32618 millimetres, stored under "xy"; the file's `n_points` column is
len(record["xy"]), so it is never set by hand.

    road = {
        "osm_id": 1234,
        "xy": [(x0, y0), (x1, y1), ...],
        "highway": "residential",
        "name": "Pennsylvania Ave NW",
        "lanes": 4,             # 0 = unknown
        "oneway": 1,            # 0 unknown, 1 yes, 2 no
        "maxspeed_kmh": 48,     # 0 = unknown
        "src_highway": "OSM",   # tag name or index into SRC_ENUM
        "src_name": "OSM",
        "src_lanes": "PROC",
        "src_oneway": "OSM",
        "src_maxspeed": "PROC",
        # schema 2 (docs/tech/DCP2.md); absent means 0/"" with src "UNKNOWN"
        "width_mm": 15200,      # 0 = unknown
        "bridge": 0,            # 0 no, 1 yes, 2 viaduct
        "tunnel": 0,            # 0 no, 1 yes, 2 culvert
        "layer": 0,             # signed OSM layer, 0 = ground level
        "surface": "",          # OSM surface value, "" = unknown
        "sidewalk": 0,          # 0 unknown, 1 no, 2 both, 3 left, 4 right
        "src_width": "OSM",
        "src_bridge": "UNKNOWN",
        "src_tunnel": "UNKNOWN",
        "src_layer": "UNKNOWN",
        "src_surface": "UNKNOWN",
        "src_sidewalk": "UNKNOWN",
    }

    building = {
        "osm_id": 5678,
        "xy": [(x0, y0), ...],
        "height_mm": 32000,     # 0 = unknown
        "levels": 10,           # 0 = unknown
        "name": "",
        "src_height": "OSM",
        "src_levels": "OSM",
        "src_name": "PROC",
    }

Anything missing from a record is written as 0 (numbers) or "" (strings) and
its default src tag is PROC.

Public functions
----------------
write_pack(path, pack_id, records, bounds_wgs84=None) -> dict (the header)
read_pack(path) -> {"header": dict, "<record type>": [record, ...], ...}
"""

import hashlib
import json
import struct
import zlib
from pathlib import Path

MAGIC = b"DCP1"
VERSION = 1
# `schema 2` appends twelve road columns (docs/tech/DCP2.md, D-054). The
# container version stays 1 so a schema 1 reader still sees a DCP1 file, and
# this reader accepts both record schemas on the way in.
SCHEMA = 2
SCHEMAS_READABLE = (1, 2)

SRC_ENUM = ["OSM", "TIGER", "COUNTY", "DEM", "AERIAL", "PROC", "UNKNOWN"]
SRC_ENUM_V1 = SRC_ENUM[:6]

# Fixed field order per record type. Changing either list bumps SCHEMA and the
# docs/tech/DCP1.md tables in the same commit.
FIELDS = {
    "road": [
        ("osm_id", "i"),
        ("n_points", "i"),
        ("x_mm", "id"),
        ("y_mm", "id"),
        ("highway", "str"),
        ("name", "str"),
        ("lanes", "i"),
        ("oneway", "i"),
        ("maxspeed_kmh", "i"),
        ("src_highway", "e"),
        ("src_name", "e"),
        ("src_lanes", "e"),
        ("src_oneway", "e"),
        ("src_maxspeed", "e"),
        # schema 2 (docs/tech/DCP2.md): appended, never interleaved, so a
        # schema 1 body is exactly the first ROAD_V1_FIELDS columns of this one.
        ("width_mm", "i"),
        ("bridge", "i"),
        ("tunnel", "i"),
        ("layer", "i"),
        ("surface", "str"),
        ("sidewalk", "i"),
        ("src_width", "e"),
        ("src_bridge", "e"),
        ("src_tunnel", "e"),
        ("src_layer", "e"),
        ("src_surface", "e"),
        ("src_sidewalk", "e"),
    ],
    "building": [
        ("osm_id", "i"),
        ("n_points", "i"),
        ("x_mm", "id"),
        ("y_mm", "id"),
        ("height_mm", "i"),
        ("levels", "i"),
        ("name", "str"),
        ("src_height", "e"),
        ("src_levels", "e"),
        ("src_name", "e"),
    ],
}

RECORD_ORDER = ["road", "building"]

# How many columns the `road` record had in schema 1. A schema 1 body carries
# these and nothing after them.
ROAD_V1_FIELDS = 14

# The schema 2 road fields and their "nobody said" values, used for a schema 1
# file (the columns are absent) and never written as if they were data.
NEW_ROAD_DEFAULTS = {
    "width_mm": 0,
    "bridge": 0,
    "tunnel": 0,
    "layer": 0,
    "surface": "",
    "sidewalk": 0,
    "src_width": "UNKNOWN",
    "src_bridge": "UNKNOWN",
    "src_tunnel": "UNKNOWN",
    "src_layer": "UNKNOWN",
    "src_surface": "UNKNOWN",
    "src_sidewalk": "UNKNOWN",
}


def fields_for(rtype: str, schema: int):
    """The column list of one record type in one schema version."""
    fields = FIELDS[rtype]
    if schema == 1 and rtype == "road":
        return fields[:ROAD_V1_FIELDS]
    return fields


def src_enum_for(schema: int):
    return SRC_ENUM_V1 if schema == 1 else SRC_ENUM

# Fields whose default src tag is PROC when the record does not say otherwise.
GEOMETRY_FIELDS = ("n_points", "x_mm", "y_mm")


# ---------------------------------------------------------------- primitives


def _uvarint(value: int) -> bytes:
    if value < 0:
        raise ValueError("uvarint needs a non-negative value")
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


def _read_uvarint(buf: bytes, pos: int):
    value = 0
    shift = 0
    while True:
        if pos >= len(buf):
            raise ValueError("truncated varint")
        byte = buf[pos]
        pos += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, pos
        shift += 7
        if shift > 70:
            raise ValueError("varint too long")


def _zigzag(value: int) -> int:
    return (value << 1) ^ (value >> 63)


def _unzigzag(value: int) -> int:
    return (value >> 1) ^ -(value & 1)


def _enc_int(values):
    return b"".join(_uvarint(_zigzag(int(v))) for v in values)


def _dec_int(buf, pos, count):
    out = []
    for _ in range(count):
        raw, pos = _read_uvarint(buf, pos)
        out.append(_unzigzag(raw))
    return out, pos


def _enc_delta(values):
    out = bytearray()
    prev = 0
    for v in values:
        v = int(v)
        out += _uvarint(_zigzag(v - prev))
        prev = v
    return bytes(out)


def _dec_delta(buf, pos, count):
    out = []
    prev = 0
    for _ in range(count):
        raw, pos = _read_uvarint(buf, pos)
        prev += _unzigzag(raw)
        out.append(prev)
    return out, pos


def _enc_enum(values):
    return b"".join(_uvarint(_src_index(v)) for v in values)


def _dec_enum(buf, pos, count):
    out = []
    for _ in range(count):
        raw, pos = _read_uvarint(buf, pos)
        if raw >= len(SRC_ENUM):
            raise ValueError(f"src index {raw} is outside src_enum")
        out.append(SRC_ENUM[raw])
    return out, pos


def _enc_str(values):
    dictionary = []
    index_of = {}
    indices = []
    for v in values:
        v = "" if v is None else str(v)
        if v not in index_of:
            index_of[v] = len(dictionary)
            dictionary.append(v)
        indices.append(index_of[v])
    out = bytearray(_uvarint(len(dictionary)))
    for word in dictionary:
        raw = word.encode("utf-8")
        out += _uvarint(len(raw))
        out += raw
    out += b"".join(_uvarint(i) for i in indices)
    return bytes(out)


def _dec_str(buf, pos, count):
    n_unique, pos = _read_uvarint(buf, pos)
    dictionary = []
    for _ in range(n_unique):
        length, pos = _read_uvarint(buf, pos)
        if pos + length > len(buf):
            raise ValueError("truncated string")
        dictionary.append(buf[pos : pos + length].decode("utf-8"))
        pos += length
    out = []
    for _ in range(count):
        raw, pos = _read_uvarint(buf, pos)
        if raw >= n_unique:
            raise ValueError("string index outside the dictionary")
        out.append(dictionary[raw])
    return out, pos


def _src_index(value) -> int:
    if isinstance(value, bool):
        raise ValueError("a src tag is a name or an index, not a bool")
    if isinstance(value, int):
        if not 0 <= value < len(SRC_ENUM):
            raise ValueError(f"src index {value} is outside src_enum")
        return value
    if value is None:
        return SRC_ENUM.index("PROC")
    if isinstance(value, str):
        try:
            return SRC_ENUM.index(value)
        except ValueError:
            raise ValueError(f"unknown src tag {value!r}; known: {SRC_ENUM}")
    raise ValueError(f"a src tag cannot be {type(value).__name__}")


# ---------------------------------------------------------------- columns


def _column_values(kind, records, field, points):
    if field == "n_points":
        return [len(r.get("xy") or []) for r in records]
    if field == "x_mm":
        return points[0]
    if field == "y_mm":
        return points[1]
    if kind == "str":
        return [r.get(field, "") for r in records]
    if kind == "e":
        # A field nobody supplied says UNKNOWN, never PROC: PROC means this
        # compiler derived the value from the road class.
        return [r.get(field, NEW_ROAD_DEFAULTS.get(field, "PROC")) for r in records]
    return [r.get(field, 0) for r in records]


def _encode_column(kind, values):
    if kind == "i":
        return _enc_int(values)
    if kind == "id":
        return _enc_delta(values)
    if kind == "e":
        return _enc_enum(values)
    if kind == "str":
        return _enc_str(values)
    raise ValueError(f"unknown column kind {kind}")


def _decode_column(kind, buf, pos, count):
    if kind == "i":
        return _dec_int(buf, pos, count)
    if kind == "id":
        return _dec_delta(buf, pos, count)
    if kind == "e":
        return _dec_enum(buf, pos, count)
    if kind == "str":
        return _dec_str(buf, pos, count)
    raise ValueError(f"unknown column kind {kind}")


# ---------------------------------------------------------------- writer


def write_pack(path, pack_id: str, records: dict, bounds_wgs84=None, extra_header: dict = None,
               schema: int = SCHEMA) -> dict:
    """Write one DCP1 file. Returns the header that was written.

    records: {"road": [record, ...], "building": [record, ...]}. A missing or
    empty record type is allowed. Records are written in the order given.
    bounds_wgs84: {"west","east","south","north"} in degrees, or None.
    extra_header: keys to add to the JSON header, e.g. {"synthetic": True} for
    a pack built from the labelled synthetic set (D-016). Readers ignore keys
    they do not know (docs/tech/DCP1.md section 2).
    """
    unknown = set(records) - set(FIELDS)
    if unknown:
        raise ValueError(f"unknown record types: {sorted(unknown)}")
    if schema not in SCHEMAS_READABLE:
        raise ValueError(f"schema {schema} is not writable; known: {list(SCHEMAS_READABLE)}")

    types = [t for t in RECORD_ORDER if records.get(t)]
    body = bytearray()

    for rtype in types:
        rows = list(records[rtype])
        points = ([], [])
        for row in rows:
            for point in row.get("xy") or []:
                if len(point) != 2:
                    raise ValueError(f"{rtype} {row.get('osm_id')}: a point is (x_mm, y_mm)")
                points[0].append(int(point[0]))
                points[1].append(int(point[1]))
        for field, kind in fields_for(rtype, schema):
            values = _column_values(kind, rows, field, points)
            body += _encode_column(kind, values)

    body = bytes(body)
    compressed = zlib.compress(body, 9)

    if bounds_wgs84 is None:
        bounds_wgs84 = {"west": 0.0, "east": 0.0, "south": 0.0, "north": 0.0}
    header = {
        "format": "DCP1",
        "version": VERSION,
        "schema": schema,
        "pack_id": str(pack_id),
        "bounds_wgs84": {
            "west": float(bounds_wgs84["west"]),
            "east": float(bounds_wgs84["east"]),
            "south": float(bounds_wgs84["south"]),
            "north": float(bounds_wgs84["north"]),
        },
        "crs_data": "EPSG:4326",
        "crs_local": "EPSG:32618",
        "xy_unit": "mm",
        "record_order": types,
        "record_counts": {t: len(records[t]) for t in types},
        "src_enum": list(src_enum_for(schema)),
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


# ---------------------------------------------------------------- reader


def read_pack(path) -> dict:
    """Read one DCP1 file.

    Returns {"header": <header dict>, "<record type>": [record, ...]} for each
    record type the file holds, with records in the same shape write_pack took.
    """
    raw = Path(path).read_bytes()
    if len(raw) < 10 or raw[:4] != MAGIC:
        raise ValueError(f"{path}: not a DCP1 file (bad magic)")
    version, header_length = struct.unpack("<HI", raw[4:10])
    if version != VERSION:
        raise ValueError(f"{path}: DCP1 version {version} is not supported")
    header_end = 10 + header_length
    if header_end > len(raw):
        raise ValueError(f"{path}: header length {header_length} runs past the end of the file")
    header = json.loads(raw[10:header_end].decode("utf-8"))
    schema = header.get("schema")
    if schema not in SCHEMAS_READABLE:
        raise ValueError(
            f"{path}: schema {schema} is not one this reader knows {list(SCHEMAS_READABLE)}"
        )
    body = raw[header_end:]
    if header.get("body_length") != len(body):
        raise ValueError(
            f"{path}: body_length {header.get('body_length')} but {len(body)} bytes are present"
        )
    if header.get("body_sha256") != hashlib.sha256(body).hexdigest():
        raise ValueError(f"{path}: body sha256 does not match the header")

    plain = zlib.decompress(body)
    if header.get("body_plain_length") != len(plain):
        raise ValueError(
            f"{path}: body_plain_length {header.get('body_plain_length')} but {len(plain)} bytes inflated"
        )
    pos = 0
    out = {"header": header}
    for rtype in header.get("record_order", []):
        if rtype not in FIELDS:
            raise ValueError(f"{path}: unknown record type {rtype!r}")
        count = int(header.get("record_counts", {}).get(rtype, 0))
        columns = {}
        for field, kind in fields_for(rtype, schema):
            total = count
            if field in ("x_mm", "y_mm"):
                if "n_points" not in columns:
                    raise ValueError(f"{path}: {rtype} has points before n_points")
                total = sum(columns["n_points"])
            values, pos = _decode_column(kind, plain, pos, total)
            columns[field] = values

        rows = []
        cursor = 0
        for i in range(count):
            n = columns["n_points"][i]
            row = {}
            for field, _kind in fields_for(rtype, schema):
                if field == "n_points":
                    continue
                if field == "x_mm":
                    row["xy"] = [
                        (columns["x_mm"][cursor + j], columns["y_mm"][cursor + j])
                        for j in range(n)
                    ]
                elif field == "y_mm":
                    continue
                else:
                    row[field] = columns[field][i]
            if schema == 1 and rtype == "road":
                # The twelve schema 2 columns are not in this file: report them
                # as nobody said, not as data.
                for name, value in NEW_ROAD_DEFAULTS.items():
                    row[name] = value
            cursor += n
            rows.append(row)
        out[rtype] = rows

    if pos != len(plain):
        raise ValueError(f"{path}: {len(plain) - pos} unread bytes at the end of the body")
    return out
