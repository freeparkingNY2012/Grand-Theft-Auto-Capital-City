#!/usr/bin/env python3
"""DCP1 pack writer (step 2.3.1) and reader (step 2.4.1).

Follows docs/tech/DCP1.md exactly. Standard library only: struct, json,
zlib, hashlib. Same records in -> byte-identical file out.
"""

import hashlib
import json
import struct
import zlib

MAGIC = b"DCP1"
VERSION = 1
SCHEMA_VERSION = 1

# (name, kind, unit) per record type, in body column order. The geometry
# offsets/flat columns are derived by the writer from each record's
# "nodes" (road) / "ring" (building) list of [lon, lat] pairs.
ROAD_FIELDS = [
    ("id", "int64-delta", ""),
    ("name", "utf8", ""),
    ("highway", "utf8", ""),
    ("lanes", "int64-delta", "lanes"),
    ("oneway", "int64-delta", ""),
    ("maxspeed_kmh", "float64", "km/h"),
    ("length_m", "float64", "m"),
    ("node_offsets", "int64-delta", "nodes"),
    ("node_lons", "float64", "degrees"),
    ("node_lats", "float64", "degrees"),
    ("src", "utf8", ""),
]
BUILDING_FIELDS = [
    ("id", "int64-delta", ""),
    ("name", "utf8", ""),
    ("height_m", "float64", "m"),
    ("levels", "int64-delta", "storeys"),
    ("area_m2", "float64", "m2"),
    ("ring_offsets", "int64-delta", "points"),
    ("ring_lons", "float64", "degrees"),
    ("ring_lats", "float64", "degrees"),
    ("src", "utf8", ""),
]
FIELDS = {"road": ROAD_FIELDS, "building": BUILDING_FIELDS}
GEOMETRY = {"road": ("nodes", "node_offsets", "node_lons", "node_lats"),
            "building": ("ring", "ring_offsets", "ring_lons", "ring_lats")}
DEFAULTS = {"name": "", "highway": "", "lanes": 0, "oneway": 0,
            "maxspeed_kmh": 0.0, "length_m": 0.0, "height_m": 0.0,
            "levels": 0, "area_m2": 0.0, "src": "PROC"}


def _column_values(record_type, records):
    """Return {field_name: [values]} for one record type, in schema order."""
    geom_key, off_name, lons_name, lats_name = GEOMETRY[record_type]
    values = {name: [] for name, _, _ in FIELDS[record_type]}
    offsets = [0]
    lons, lats = [], []
    for rec in records:
        for name, _, _ in FIELDS[record_type]:
            if name in (off_name, lons_name, lats_name):
                continue
            values[name].append(rec.get(name, DEFAULTS.get(name, 0)))
        pts = rec.get(geom_key) or []
        for lon, lat in pts:
            lons.append(float(lon))
            lats.append(float(lat))
        offsets.append(offsets[-1] + len(pts))
    values[off_name] = offsets
    values[lons_name] = lons
    values[lats_name] = lats
    return values


def _encode_column(kind, values):
    out = bytearray()
    if kind == "int64-delta":
        prev = 0
        for i, v in enumerate(values):
            delta = int(v) if i == 0 else int(v) - prev
            prev = int(v)
            out += struct.pack("<q", delta)
    elif kind == "float64":
        for v in values:
            out += struct.pack("<d", float(v))
    elif kind == "utf8":
        for v in values:
            b = str(v).encode("utf-8")
            out += struct.pack("<I", len(b)) + b
    else:  # pragma: no cover - schema is fixed above
        raise ValueError(f"unknown column kind {kind!r}")
    return bytes(out)


def write_pack(path, pack_id, records, bounds=None):
    """Write records (dicts with a "type" of road/building) as a DCP1 pack."""
    by_type = {"road": [], "building": []}
    for rec in records:
        by_type[rec["type"]].append(rec)
    columns = []
    body = bytearray()
    for record_type in ("road", "building"):
        values = _column_values(record_type, by_type[record_type])
        for name, kind, unit in FIELDS[record_type]:
            columns.append({"record_type": record_type, "name": name,
                            "kind": kind, "unit": unit})
            body += _encode_column(kind, values[name])
    raw = bytes(body)
    compressed = zlib.compress(raw, 6)
    header = {
        "magic": "DCP1",
        "version": VERSION,
        "schema_version": SCHEMA_VERSION,
        "pack_id": pack_id,
        "bounds": bounds,
        "record_counts": {t: len(by_type[t]) for t in by_type},
        "columns": columns,
        "body_sha256": hashlib.sha256(raw).hexdigest(),
        "body_raw_len": len(raw),
        "body_len": len(compressed),
    }
    header_bytes = json.dumps(header, sort_keys=True,
                              separators=(",", ":")).encode("utf-8")
    with open(path, "wb") as f:
        f.write(MAGIC)
        f.write(struct.pack("<I", len(header_bytes)))
        f.write(header_bytes)
        f.write(compressed)
    return header


def _decode_column(kind, raw, pos, count):
    values = []
    if kind == "int64-delta":
        prev = 0
        for i in range(count):
            (delta,) = struct.unpack_from("<q", raw, pos)
            pos += 8
            prev = delta if i == 0 else prev + delta
            values.append(prev)
    elif kind == "float64":
        for _ in range(count):
            (v,) = struct.unpack_from("<d", raw, pos)
            pos += 8
            values.append(v)
    elif kind == "utf8":
        for _ in range(count):
            (n,) = struct.unpack_from("<I", raw, pos)
            pos += 4
            values.append(raw[pos:pos + n].decode("utf-8"))
            pos += n
    else:  # pragma: no cover - schema is fixed above
        raise ValueError(f"unknown column kind {kind!r}")
    return values, pos


def read_pack_with_header(path):
    """Return (header, records) for a DCP1 pack; raises ValueError if corrupt."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != MAGIC:
        raise ValueError("not a DCP1 pack (bad magic)")
    (header_len,) = struct.unpack_from("<I", data, 4)
    header = json.loads(data[8:8 + header_len].decode("utf-8"))
    body = data[8 + header_len:8 + header_len + header["body_len"]]
    if len(body) != header["body_len"]:
        raise ValueError("truncated DCP1 body")
    raw = zlib.decompress(body)
    if len(raw) != header["body_raw_len"]:
        raise ValueError("DCP1 body length mismatch")
    if hashlib.sha256(raw).hexdigest() != header["body_sha256"]:
        raise ValueError("DCP1 body sha256 mismatch")
    decoded = {}  # (record_type, column name) -> values
    pos = 0
    for col in header["columns"]:
        rtype, name, kind = col["record_type"], col["name"], col["kind"]
        geom_key, off_name, lons_name, lats_name = GEOMETRY[rtype]
        if name == off_name:
            count = header["record_counts"][rtype] + 1
        elif name in (lons_name, lats_name):
            count = decoded[(rtype, off_name)][-1]
        else:
            count = header["record_counts"][rtype]
        values, pos = _decode_column(kind, raw, pos, count)
        decoded[(rtype, name)] = values
    records = []
    for rtype in ("road", "building"):
        geom_key, off_name, lons_name, lats_name = GEOMETRY[rtype]
        scalar = [n for n, _, _ in FIELDS[rtype]
                  if n not in (off_name, lons_name, lats_name)]
        offsets = decoded[(rtype, off_name)]
        lons = decoded[(rtype, lons_name)]
        lats = decoded[(rtype, lats_name)]
        for i in range(header["record_counts"][rtype]):
            rec = {"type": rtype}
            for name in scalar:
                rec[name] = decoded[(rtype, name)][i]
            rec[geom_key] = [[lons[j], lats[j]]
                             for j in range(offsets[i], offsets[i + 1])]
            records.append(rec)
    return header, records


def read_pack(path):
    """Return the records of a DCP1 pack, in the same shape write_pack took."""
    return read_pack_with_header(path)[1]
