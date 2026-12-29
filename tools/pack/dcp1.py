"""DCP1 pack writer (and, from step 2.4.1, reader). Spec: docs/tech/DCP1.md.

Standard library only: struct, json, zlib, hashlib. Python 3.11 is enough.

Usage (writer):
    import dcp1
    dcp1.write_pack("out/packs/P_0_0.dcp1", "P_0_0", {
        "road": [{"id": 1, "name": "Constitution Ave", "highway": "primary",
                  "lanes": 4, "oneway": 1, "maxspeed_kmh": 40, "src": "osm",
                  "points": [(323000.0, 4307000.0), (323100.0, 4307010.0)]}],
        "building": [],
    })

Coordinates are metres in UTM 18N on input; they are stored as integer
centimetres (round(m * 100)). Missing integer fields are 0, missing text is "".
"""

from __future__ import annotations

import hashlib
import json
import struct
import zlib

MAGIC = b"DCP1"
VERSION = 1
SCHEMA_VERSION = 1

# Field order is the column order in the body, and it matches the field table
# in docs/tech/DCP1.md, section 2.1.2. Points come last in every block.
FIELDS = {
    "road": [
        ("id", "int"),
        ("name", "text"),
        ("highway", "text"),
        ("lanes", "int"),
        ("oneway", "int"),
        ("maxspeed_kmh", "int"),
        ("src", "text"),
    ],
    "building": [
        ("id", "int"),
        ("name", "text"),
        ("building", "text"),
        ("height_cm", "int"),
        ("levels", "int"),
        ("src", "text"),
    ],
}
RECORD_TYPES = ("road", "building")


def _delta_i64(values: list[int]) -> bytes:
    """Delta-code a list of integers: first value as-is, then differences."""
    out = bytearray()
    prev = 0
    for i, v in enumerate(values):
        d = v if i == 0 else v - prev
        out += struct.pack("<q", d)
        prev = v
    return bytes(out)


def _string_table(records: dict) -> list[str]:
    """Index 0 is the empty string; the rest are sorted and unique."""
    seen: set[str] = set()
    for rtype in RECORD_TYPES:
        for rec in records.get(rtype, []):
            for name, kind in FIELDS[rtype]:
                if kind == "text":
                    value = rec.get(name, "")
                    if value:
                        seen.add(value)
    return [""] + sorted(seen)


def _cm(v: float) -> int:
    return int(round(float(v) * 100))


def _body(records: dict) -> bytes:
    table = _string_table(records)
    index = {s: i for i, s in enumerate(table)}

    out = bytearray(struct.pack("<I", len(table)))
    for s in table:
        raw = s.encode("utf-8")
        if len(raw) > 0xFFFF:
            raise ValueError(f"string too long for u16 length: {s[:40]!r}...")
        out += struct.pack("<H", len(raw)) + raw

    for rtype in RECORD_TYPES:
        recs = records.get(rtype, [])
        out += struct.pack("<I", len(recs))
        for name, kind in FIELDS[rtype]:
            if kind == "int":
                col = [int(rec.get(name, 0)) for rec in recs]
            else:
                col = [index[rec.get(name, "") or ""] if rec.get(name, "") else 0 for rec in recs]
            out += _delta_i64(col)
        # points: count column, then flattened x and y columns
        counts = []
        xs: list[int] = []
        ys: list[int] = []
        for rec in recs:
            pts = rec.get("points", [])
            counts.append(len(pts))
            for x, y in pts:
                xs.append(_cm(x))
                ys.append(_cm(y))
        out += _delta_i64(counts)
        out += _delta_i64(xs)
        out += _delta_i64(ys)
    return bytes(out)


def _bounds_m(records: dict) -> dict:
    xs: list[float] = []
    ys: list[float] = []
    for rtype in RECORD_TYPES:
        for rec in records.get(rtype, []):
            for x, y in rec.get("points", []):
                xs.append(float(x))
                ys.append(float(y))
    if not xs:
        return {"west": 0.0, "south": 0.0, "east": 0.0, "north": 0.0}
    return {"west": min(xs), "south": min(ys), "east": max(xs), "north": max(ys)}


def encode_pack(pack_id: str, records: dict, bounds: dict | None = None) -> bytes:
    """Return the full DCP1 file as bytes. Same input, same bytes."""
    body_raw = _body(records)
    body = zlib.compress(body_raw, 9)
    header = {
        "format": "DCP1",
        "version": VERSION,
        "schema_version": SCHEMA_VERSION,
        "pack_id": pack_id,
        "bounds_utm": bounds if bounds is not None else _bounds_m(records),
        "counts": {rtype: len(records.get(rtype, [])) for rtype in RECORD_TYPES},
        "body_bytes": len(body),
        "body_sha256": hashlib.sha256(body).hexdigest(),
    }
    header_json = json.dumps(header, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return MAGIC + struct.pack("<H", VERSION) + struct.pack("<I", len(header_json)) + header_json + body


def write_pack(path: str, pack_id: str, records: dict, bounds: dict | None = None) -> None:
    """Write one pack file. `records` maps "road" and "building" to lists of dicts."""
    data = encode_pack(pack_id, records, bounds)
    with open(path, "wb") as fh:
        fh.write(data)


def _undelta_i64(buf: bytes, pos: int, n: int) -> tuple[list[int], int]:
    """Read n delta-coded i64 values starting at pos. Returns (values, new pos)."""
    values: list[int] = []
    prev = 0
    for i in range(n):
        (d,) = struct.unpack_from("<q", buf, pos)
        pos += 8
        v = d if i == 0 else prev + d
        values.append(v)
        prev = v
    return values, pos


def decode_pack(data: bytes) -> dict:
    """Parse a DCP1 file. Raises ValueError on a bad magic, version or checksum.

    Points come back as integer centimetres (what the writer stored), as
    (x_cm, y_cm) tuples. Text fields come back as strings ("" when empty).
    """
    if data[:4] != MAGIC:
        raise ValueError("not a DCP1 file: bad magic")
    (version,) = struct.unpack_from("<H", data, 4)
    if version != VERSION:
        raise ValueError(f"unsupported DCP1 version {version}")
    (hlen,) = struct.unpack_from("<I", data, 6)
    header = json.loads(data[10 : 10 + hlen].decode("utf-8"))
    body = data[10 + hlen :]
    if len(body) != header["body_bytes"]:
        raise ValueError("body length does not match the header")
    if hashlib.sha256(body).hexdigest() != header["body_sha256"]:
        raise ValueError("body sha256 does not match the header")
    raw = zlib.decompress(body)

    pos = 0
    (nstr,) = struct.unpack_from("<I", raw, pos)
    pos += 4
    table: list[str] = []
    for _ in range(nstr):
        (ln,) = struct.unpack_from("<H", raw, pos)
        pos += 2
        table.append(raw[pos : pos + ln].decode("utf-8"))
        pos += ln

    out: dict = {
        "pack_id": header["pack_id"],
        "bounds_utm": header["bounds_utm"],
        "counts": header["counts"],
    }
    for rtype in RECORD_TYPES:
        (n,) = struct.unpack_from("<I", raw, pos)
        pos += 4
        cols: dict[str, list] = {}
        for name, kind in FIELDS[rtype]:
            vals, pos = _undelta_i64(raw, pos, n)
            cols[name] = vals
        counts, pos = _undelta_i64(raw, pos, n)
        total = sum(counts)
        xs, pos = _undelta_i64(raw, pos, total)
        ys, pos = _undelta_i64(raw, pos, total)

        recs = []
        k = 0
        for i in range(n):
            rec: dict = {}
            for name, kind in FIELDS[rtype]:
                rec[name] = table[cols[name][i]] if kind == "text" else cols[name][i]
            pts = []
            for _ in range(counts[i]):
                pts.append((xs[k], ys[k]))
                k += 1
            rec["points"] = pts
            recs.append(rec)
        out[rtype] = recs
    return out


def read_pack(path: str) -> dict:
    """Read and decode one DCP1 file from disk. See decode_pack."""
    with open(path, "rb") as fh:
        return decode_pack(fh.read())
