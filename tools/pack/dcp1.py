"""DCP1 pack writer and reader, version 1 (docs/tech/DCP1.md). Standard library only.

Writer: write_pack(path, pack_id, records). Step 2.3.1.
Reader: read_pack(path). Step 2.4.1 (added below in this file).

records is a dict:
  {"bounds": {"west","south","east","north"},   # metres, EPSG:32618 (optional)
   "road":     [ {field: value, ...}, ... ],
   "building": [ {field: value, ...}, ... ]}
Every record must have every field in FIELDS (spec §2). Missing values use the
sentinels in the spec (-1 for unknown counts, 0.0 for unknown height, "" for no
text, src 0 for NONE). The writer refuses non-finite floats.
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
import zlib

MAGIC = b"DCP1"
VERSION = 1
SCHEMA_VERSION = 1
TYPES = ("road", "building")

# (name, encoding) per record type, in the order the spec gives them (§2).
FIELDS = {
    "road": [
        ("id", "i64d"), ("name", "str"), ("class", "str"), ("centreline", "str"),
        ("lanes", "i64d"), ("width_m", "f64"), ("src_lanes", "u8"), ("src_width", "u8"),
    ],
    "building": [
        ("id", "i64d"), ("name", "str"), ("height_m", "f64"), ("levels", "i64d"),
        ("footprint", "str"), ("src_height", "u8"),
    ],
}

SRC_CODES = {"NONE": 0, "OSM": 1, "TIGER": 2, "COUNTY": 3, "DEM": 4, "AERIAL": 5, "PROC": 6}


def _encode_column(values, enc: str) -> bytes:
    if enc == "i64d":
        out = []
        prev = 0
        for i, v in enumerate(values):
            v = int(v)
            out.append(v if i == 0 else v - prev)
            prev = v
        return struct.pack("<%dq" % len(out), *out)
    if enc == "f64":
        for v in values:
            if not math.isfinite(float(v)):
                raise ValueError("f64 value is not finite: %r" % (v,))
        return struct.pack("<%dd" % len(values), *[float(v) for v in values])
    if enc == "u8":
        for v in values:
            if not 0 <= int(v) <= 255:
                raise ValueError("u8 value out of range: %r" % (v,))
        return bytes(int(v) for v in values)
    if enc == "str":
        parts = []
        for v in values:
            b = str(v).encode("utf-8")
            parts.append(struct.pack("<I", len(b)) + b)
        return b"".join(parts)
    raise ValueError("unknown encoding %r" % enc)


def _payload(records: dict) -> tuple[bytes, dict]:
    counts = {}
    chunks = []
    for rtype in TYPES:
        rows = records.get(rtype, [])
        counts[rtype] = len(rows)
        for name, enc in FIELDS[rtype]:
            try:
                col = [row[name] for row in rows]
            except KeyError as exc:
                raise ValueError("%s record is missing field %r" % (rtype, exc.args[0])) from None
            chunks.append(_encode_column(col, enc))
    return b"".join(chunks), counts


def encode_pack(pack_id: str, records: dict) -> bytes:
    """Return the complete DCP1 file as bytes. Deterministic for the same input."""
    payload, counts = _payload(records)
    body = zlib.compress(payload, 9)
    header = {
        "pack_id": str(pack_id),
        "bounds": records.get("bounds"),
        "schema_version": SCHEMA_VERSION,
        "counts": counts,
        "fields": {t: [[n, e] for n, e in FIELDS[t]] for t in TYPES},
        "body_len": len(body),
        "body_sha256": hashlib.sha256(body).hexdigest(),
        "payload_len": len(payload),
    }
    hdr = json.dumps(header, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return MAGIC + struct.pack("<H", VERSION) + struct.pack("<I", len(hdr)) + hdr + body


def write_pack(path, pack_id, records):
    """Write one DCP1 pack to path. See the module docstring for records."""
    data = encode_pack(pack_id, records)
    with open(path, "wb") as fh:
        fh.write(data)
    return len(data)


# ---------------------------------------------------------------- reader (2.4.1)

class DCP1Error(ValueError):
    """Raised by read_pack on any file that does not match docs/tech/DCP1.md §5."""


def _decode_column(buf: memoryview, pos: int, count: int, enc: str):
    if enc == "i64d":
        end = pos + 8 * count
        if end > len(buf):
            raise DCP1Error("body too short for an i64d column")
        deltas = struct.unpack_from("<%dq" % count, buf, pos)
        out, acc = [], 0
        for i, d in enumerate(deltas):
            acc = d if i == 0 else acc + d
            out.append(acc)
        return out, end
    if enc == "f64":
        end = pos + 8 * count
        if end > len(buf):
            raise DCP1Error("body too short for an f64 column")
        return list(struct.unpack_from("<%dd" % count, buf, pos)), end
    if enc == "u8":
        end = pos + count
        if end > len(buf):
            raise DCP1Error("body too short for a u8 column")
        return list(buf[pos:end]), end
    if enc == "str":
        out = []
        for _ in range(count):
            if pos + 4 > len(buf):
                raise DCP1Error("body too short for a str length")
            (n,) = struct.unpack_from("<I", buf, pos)
            pos += 4
            if pos + n > len(buf):
                raise DCP1Error("body too short for a str value")
            out.append(bytes(buf[pos:pos + n]).decode("utf-8"))
            pos += n
        return out, pos
    raise DCP1Error("unknown encoding %r" % enc)


def read_pack(path_or_bytes):
    """Read a DCP1 file (path or bytes). Returns a dict with header fields and 'records'.

    Checks magic, version, body length and body sha256 before decompressing.
    Raises DCP1Error on any mismatch, and on bytes left over after the last column.
    """
    if isinstance(path_or_bytes, (bytes, bytearray)):
        data = bytes(path_or_bytes)
    else:
        with open(path_or_bytes, "rb") as fh:
            data = fh.read()
    if len(data) < 10 or data[:4] != MAGIC:
        raise DCP1Error("not a DCP1 file (magic)")
    (version,) = struct.unpack_from("<H", data, 4)
    if version != VERSION:
        raise DCP1Error("unknown DCP1 version %d" % version)
    (hlen,) = struct.unpack_from("<I", data, 6)
    if 10 + hlen > len(data):
        raise DCP1Error("header runs past end of file")
    try:
        header = json.loads(data[10:10 + hlen].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DCP1Error("header is not JSON: %s" % exc) from None
    body = data[10 + hlen:]
    if len(body) != header["body_len"]:
        raise DCP1Error("body_len mismatch: header %d, file %d" % (header["body_len"], len(body)))
    if hashlib.sha256(body).hexdigest() != header["body_sha256"]:
        raise DCP1Error("body_sha256 mismatch")
    try:
        payload = memoryview(zlib.decompress(body))
    except zlib.error as exc:
        raise DCP1Error("body is not valid zlib: %s" % exc) from None
    if len(payload) != header["payload_len"]:
        raise DCP1Error("payload_len mismatch: header %d, decompressed %d" % (header["payload_len"], len(payload)))

    records, pos = {}, 0
    for rtype in TYPES:
        count = header["counts"][rtype]
        cols = {}
        for name, enc in header["fields"][rtype]:
            cols[name], pos = _decode_column(payload, pos, count, enc)
        records[rtype] = [{name: cols[name][i] for name in cols} for i in range(count)]
    if pos != len(payload):
        raise DCP1Error("%d bytes left over after the last column" % (len(payload) - pos))
    return {
        "pack_id": header["pack_id"],
        "bounds": header["bounds"],
        "version": version,
        "schema_version": header["schema_version"],
        "counts": header["counts"],
        "body_sha256": header["body_sha256"],
        "records": records,
    }
