"""DCP1 pack writer and reader (steps 2.3.1 and 2.4.1). Format: docs/tech/DCP1.md.

Standard library only: struct, json, zlib, hashlib. Deterministic: the same
records give the same bytes. Geometry comes back as lists of [x, y].
"""
import hashlib
import json
import math
import struct
import zlib

MAGIC = b"DCP1"
VERSION = 1
SCHEMA_VERSION = 1
RECORD_TYPES = ("road", "building")

# (field name, kind) in the order of docs/tech/DCP1.md section 4.
SCHEMA = {
    "road": [("id", "int"), ("name", "str"), ("highway", "str"), ("lanes", "int"),
             ("oneway", "int"), ("maxspeed_kmh", "int"), ("geom", "xy")],
    "building": [("id", "int"), ("name", "str"), ("building", "str"), ("height_m", "float"),
                 ("levels", "int"), ("footprint", "xy")],
}
SRC_CODES = {"NONE": 0, "OSM": 1, "PROC": 2}
SRC_NAMES = {v: k for k, v in SRC_CODES.items()}
I64_MIN, I64_MAX = -(2 ** 63), 2 ** 63 - 1


def _check_value(kind, value, where):
    if kind == "int":
        if isinstance(value, bool) or not isinstance(value, int) or not I64_MIN <= value <= I64_MAX:
            raise TypeError("%s: expected a 64-bit int, got %r" % (where, value))
    elif kind == "float":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("%s: expected a float, got %r" % (where, value))
    elif kind == "str":
        if not isinstance(value, str):
            raise TypeError("%s: expected a string, got %r" % (where, value))
    elif kind == "xy":
        if not isinstance(value, (list, tuple)):
            raise TypeError("%s: expected a list of (x, y), got %r" % (where, value))
        for pt in value:
            if len(pt) != 2:
                raise TypeError("%s: each point must be (x, y)" % where)


def _encode_column(kind, values):
    """values: list with None for absent. Returns the value bytes (presence handled by caller)."""
    present = [v for v in values if v is not None]
    out = bytearray()
    if kind == "int":
        prev = 0
        for v in present:
            out += struct.pack("<q", v - prev)
            prev = v
    elif kind == "float":
        for v in present:
            out += struct.pack("<d", float(v))
    elif kind == "str":
        for v in present:
            raw = v.encode("utf-8")
            out += struct.pack("<I", len(raw)) + raw
    elif kind == "xy":
        for pts in present:
            out += struct.pack("<I", len(pts))
            for x, y in pts:
                out += struct.pack("<dd", float(x), float(y))
    return bytes(out)


def _decode_column(kind, data, n, present_flags):
    """Decode the value bytes of one column. Returns a list of length n with None when absent."""
    pos = 0
    out = [None] * n
    prev = 0
    count = sum(present_flags)
    values = []
    for _ in range(count):
        if kind == "int":
            (d,) = struct.unpack_from("<q", data, pos)
            pos += 8
            prev = prev + d
            values.append(prev)
        elif kind == "float":
            (v,) = struct.unpack_from("<d", data, pos)
            pos += 8
            values.append(v)
        elif kind == "str":
            (ln,) = struct.unpack_from("<I", data, pos)
            pos += 4
            values.append(data[pos:pos + ln].decode("utf-8"))
            pos += ln
        elif kind == "xy":
            (m,) = struct.unpack_from("<I", data, pos)
            pos += 4
            pts = []
            for _p in range(m):
                x, y = struct.unpack_from("<dd", data, pos)
                pos += 16
                pts.append([x, y])
            values.append(pts)
    if pos != len(data):
        raise ValueError("column has %d unread bytes" % (len(data) - pos))
    it = iter(values)
    for i in range(n):
        if present_flags[i]:
            out[i] = next(it)
    return out


def _bitmap(flags):
    out = bytearray((len(flags) + 7) // 8)
    for i, f in enumerate(flags):
        if f:
            out[i // 8] |= 1 << (i % 8)
    return bytes(out)


def _flags_from_bitmap(bm, n):
    return [bool(bm[i // 8] >> (i % 8) & 1) for i in range(n)]


def _raw_body(records):
    body = bytearray()
    for rtype in RECORD_TYPES:
        recs = records.get(rtype, [])
        n = len(recs)
        allowed = {f for f, _ in SCHEMA[rtype]}
        for rec in recs:
            unknown = set(rec) - allowed - {"src"}
            if unknown:
                raise ValueError("%s: unknown fields %s" % (rtype, sorted(unknown)))
        for field, kind in SCHEMA[rtype]:
            values, srcs = [], []
            for i, rec in enumerate(recs):
                v = rec.get(field)
                if v is not None:
                    _check_value(kind, v, "%s[%d].%s" % (rtype, i, field))
                values.append(v)
                tag = (rec.get("src") or {}).get(field, "NONE") if v is not None else "NONE"
                if tag not in SRC_CODES:
                    raise ValueError("%s[%d].%s: unknown src %r" % (rtype, i, field, tag))
                srcs.append(SRC_CODES[tag])
            flags = [v is not None for v in values]
            block = _bitmap(flags) + _encode_column(kind, values) + bytes(srcs)
            body += struct.pack("<I", len(block)) + block
    return bytes(body)


def _split_body(raw, counts):
    """Inverse of _raw_body. counts: {type: n}. Returns {type: [record dicts]}."""
    pos = 0
    out = {}
    for rtype in RECORD_TYPES:
        n = counts.get(rtype, 0)
        recs = [dict() for _ in range(n)]
        srcs = [dict() for _ in range(n)]
        for field, kind in SCHEMA[rtype]:
            (ln,) = struct.unpack_from("<I", raw, pos)
            pos += 4
            block = raw[pos:pos + ln]
            pos += ln
            bm_len = (n + 7) // 8
            flags = _flags_from_bitmap(block[:bm_len], n)
            # value bytes are everything between the bitmap and the last n src bytes
            value_bytes = block[bm_len:len(block) - n]
            vals = _decode_column(kind, value_bytes, n, flags)
            src_codes = block[len(block) - n:]
            for i in range(n):
                if flags[i]:
                    recs[i][field] = vals[i]
                    code = src_codes[i]
                    if code != 0:
                        srcs[i][field] = SRC_NAMES[code]
        for i in range(n):
            if srcs[i]:
                recs[i]["src"] = srcs[i]
        out[rtype] = recs
    if pos != len(raw):
        raise ValueError("body has %d unread bytes" % (len(raw) - pos))
    return out


def write_pack(path, pack_id, records, bounds=None):
    """Write one DCP1 pack.

    records: {"road": [dict, ...], "building": [dict, ...]}. Each dict has the fields of
    SCHEMA; optional "src": {field: "OSM" | "PROC"} for each present field.
    bounds: optional {"west","south","east","north"} in metres (EPSG:32618) or None.
    """
    unknown_types = set(records) - set(RECORD_TYPES)
    if unknown_types:
        raise ValueError("unknown record types %s" % sorted(unknown_types))
    counts = {t: len(records.get(t, [])) for t in RECORD_TYPES}
    raw = _raw_body(records)
    body = zlib.compress(raw, 9)
    header = {
        "body_sha256": hashlib.sha256(body).hexdigest(),
        "bounds": None if bounds is None else {k: float(bounds[k]) for k in ("west", "south", "east", "north")},
        "pack_id": str(pack_id),
        "raw_length": len(raw),
        "record_counts": counts,
        "schema_version": SCHEMA_VERSION,
    }
    hdr = json.dumps(header, sort_keys=True, separators=(",", ":")).encode("utf-8")
    blob = MAGIC + struct.pack("<H", VERSION) + struct.pack("<I", len(hdr)) + hdr + body
    with open(path, "wb") as fh:
        fh.write(blob)
    return header


def read_pack(path):
    """Read a DCP1 pack. Returns {"header": {...}, "records": {"road": [...], "building": [...]}}.

    Raises ValueError on a bad magic, version, schema, digest or length.
    """
    data = open(path, "rb").read()
    if data[:4] != MAGIC:
        raise ValueError("not a DCP1 file: magic %r" % data[:4])
    (version,) = struct.unpack_from("<H", data, 4)
    if version != VERSION:
        raise ValueError("unsupported DCP1 version %d" % version)
    (hlen,) = struct.unpack_from("<I", data, 6)
    header = json.loads(data[10:10 + hlen].decode("utf-8"))
    body = data[10 + hlen:]
    if header["schema_version"] != SCHEMA_VERSION:
        raise ValueError("unsupported schema_version %r" % header["schema_version"])
    if hashlib.sha256(body).hexdigest() != header["body_sha256"]:
        raise ValueError("body_sha256 mismatch")
    raw = zlib.decompress(body)
    if len(raw) != header["raw_length"]:
        raise ValueError("raw_length mismatch")
    records = _split_body(raw, header["record_counts"])
    return {"header": header, "records": records}
