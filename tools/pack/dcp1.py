#!/usr/bin/env python3
"""DCP1: write and read one pack of the city. Standard library only.

The format is specified in `docs/tech/DCP1.md`; this file follows it exactly. If
the two disagree, the document is wrong only after the tests pass on this file,
so change both together.

Everything an integer here is a little-endian 64-bit signed integer. Every column
is the same kind of column: the first value absolute, every later value the delta
from the one before it. That is why one small decoder serves the whole format,
in Python and in GDScript.

    import dcp1
    dcp1.write_pack("out/packs/test/P_0_0.dcp1", "P_0_0", records, bounds=cell)
    pack = dcp1.read_pack("out/packs/test/P_0_0.dcp1")

`records` is `{"building": [...], "road": [...]}`. A road's `geom` is a list of
`[x_mm, y_mm]` vertices; a building's `geom` is a list of rings, each a list of
`[x_mm, y_mm]` vertices, ring 0 being the outer wall. A record's `name` may be a
string (the writer interns it into the header's string table) or an integer index;
`read_pack` gives the string back, `""` meaning no name.
"""

from __future__ import annotations

import hashlib
import json
import struct
import zlib
from pathlib import Path

MAGIC = b"DCP1"
VERSION = 1
SCHEMA = 1
CODEC = "zlib"
PACK_SUFFIX = ".dcp1"

#: Record types, in the order their columns appear in the body.
RECORD_TYPES = ("building", "road")

#: Scalar fields per record type, in the order their columns appear.
FIELDS = {
    "building": ["osm_id", "levels", "levels_src", "height_mm", "height_mm_src",
                 "name", "name_src"],
    "road": ["osm_id", "class", "lanes", "lanes_src", "oneway", "maxspeed_kph",
             "maxspeed_src", "name", "name_src"],
}

#: Provenance tags, one integer per field. See docs/ARCHITECTURE.md.
SRC = {"PROC": 0, "OSM": 1, "TIGER": 2, "COUNTY": 3, "DEM": 4, "AERIAL": 5}

#: Road class enum, from docs/tech/DCP1.md.
ROAD_CLASS = {"unknown": 0, "motorway": 1, "trunk": 2, "primary": 3, "secondary": 4,
              "tertiary": 5, "residential": 6, "service": 7, "footway": 8, "other": 9}

_INT = struct.Struct("<q")


class Dcp1Error(ValueError):
    """A pack that does not match docs/tech/DCP1.md."""


# --- column helpers ---------------------------------------------------------

def encode_column(values) -> bytes:
    """int64 little-endian: first value absolute, then deltas from the previous."""
    out = bytearray()
    previous = 0
    for i, value in enumerate(values):
        value = int(value)
        out += _INT.pack(value if i == 0 else value - previous)
        previous = value
    return bytes(out)


def decode_column(body: bytes, offset: int, count: int):
    """Inverse of encode_column. Returns (values, new_offset)."""
    needed = 8 * count
    if offset + needed > len(body):
        raise Dcp1Error(f"body is short: column at {offset} wants {needed} bytes, "
                        f"{len(body) - offset} left")
    values = []
    previous = 0
    for i in range(count):
        (stored,) = _INT.unpack_from(body, offset + 8 * i)
        previous = stored if i == 0 else previous + stored
        values.append(previous)
    return values, offset + needed


# --- geometry ---------------------------------------------------------------

def parts_of(kind: str, geom) -> list:
    """Normalise a record's geometry into a list of parts (a part = list of vertices)."""
    if geom is None:
        return []
    if kind == "road":
        # a flat list of [x, y] vertices is one part
        if not isinstance(geom, list):
            raise Dcp1Error("road geom must be a list of [x_mm, y_mm] vertices")
        if geom and not isinstance(geom[0], (list, tuple)):
            raise Dcp1Error("road geom must be a list of [x_mm, y_mm] vertices")
        if geom and len(geom[0]) and isinstance(geom[0][0], (list, tuple)):
            return [list(part) for part in geom]   # already a list of parts
        return [list(geom)] if geom else []
    if kind == "building":
        if not isinstance(geom, list):
            raise Dcp1Error("building geom must be a list of rings")
        return [list(ring) for ring in geom]
    raise Dcp1Error(f"no geometry rule for record type {kind!r}")


def flatten_parts(parts):
    """Return (part_lengths, vertices) for a list of parts."""
    lengths = [len(p) for p in parts]
    vertices = [v for part in parts for v in part]
    return lengths, vertices


def prefix_sums(lengths):
    out = [0]
    for n in lengths:
        out.append(out[-1] + n)
    return out


def unflatten(part_lengths, vertices):
    parts = []
    at = 0
    for n in part_lengths:
        parts.append([list(v) for v in vertices[at:at + n]])
        at += n
    return parts


# --- header -----------------------------------------------------------------

def _string_table(records) -> list:
    """`""` at index 0, then every name used, sorted, so the output is stable."""
    names = set()
    for kind in RECORD_TYPES:
        for record in records.get(kind, []):
            name = record.get("name")
            if isinstance(name, str) and name:
                names.add(name)
    return [""] + sorted(names)


def _encode_header(header: dict) -> bytes:
    return json.dumps(header, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


# --- writer -----------------------------------------------------------------

def write_pack(path, pack_id: str, records: dict, bounds: dict | None = None,
               cell_km=None) -> dict:
    """Write one pack and return the header that was written."""
    path = Path(path)
    records = {kind: list(records.get(kind) or []) for kind in RECORD_TYPES}
    strings = _string_table(records)
    index_of = {name: i for i, name in enumerate(strings)}

    body = bytearray()
    counts = {}
    geometry = {}
    for kind in RECORD_TYPES:
        items = records[kind]
        counts[kind] = len(items)
        n = len(items)

        for field in FIELDS[kind]:
            values = []
            for record in items:
                value = record.get(field, 0)
                if field == "name" and isinstance(value, str):
                    value = index_of.get(value, 0)
                values.append(int(value or 0))
            body += encode_column(values)

        all_parts = []
        for record in items:
            all_parts.append(parts_of(kind, record.get("geom")))
        # prefix over parts-per-record, then over vertices-per-part
        parts_per_record = [len(parts) for parts in all_parts]
        flat_parts = [part for parts in all_parts for part in parts]
        vertex_lengths = [len(part) for part in flat_parts]
        vertices = [v for part in flat_parts for v in part]

        body += encode_column(prefix_sums(parts_per_record))
        body += encode_column(prefix_sums(vertex_lengths))
        body += encode_column([int(v[0]) for v in vertices])
        body += encode_column([int(v[1]) for v in vertices])
        geometry[kind] = {"parts": len(flat_parts), "vertices": len(vertices)}

    body = bytes(body)
    header = {
        "pack_id": pack_id,
        "version": VERSION,
        "schema": SCHEMA,
        "codec": CODEC,
        "bounds": {k: float(bounds[k]) for k in ("west", "south", "east", "north")}
                  if bounds else None,
        "record_types": list(RECORD_TYPES),
        "counts": counts,
        "fields": {kind: list(FIELDS[kind]) for kind in RECORD_TYPES},
        "geometry": geometry,
        "strings": strings,
        "body_bytes": len(body),
        "body_sha256": hashlib.sha256(body).hexdigest(),
    }
    if cell_km:
        header["cell_km"] = [float(cell_km[0]), float(cell_km[1])]

    header_bytes = _encode_header(header)
    blob = (MAGIC
            + struct.pack("<H", VERSION)
            + struct.pack("<I", len(header_bytes))
            + header_bytes
            + zlib.compress(body, 9))

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob)
    return header


# --- reader -----------------------------------------------------------------

def read_pack(path) -> dict:
    """Read a pack. Returns {'header':…, 'records': {...}} with names resolved."""
    blob = Path(path).read_bytes()
    if len(blob) < 10:
        raise Dcp1Error(f"{path}: {len(blob)} bytes is too short to be a pack")
    if blob[:4] != MAGIC:
        raise Dcp1Error(f"{path}: not a pack (magic is {blob[:4]!r}, wanted {MAGIC!r})")
    (version,) = struct.unpack_from("<H", blob, 4)
    if version != VERSION:
        raise Dcp1Error(f"{path}: DCP1 version {version} is not supported "
                        f"(this reader knows {VERSION})")
    (header_len,) = struct.unpack_from("<I", blob, 6)
    if len(blob) < 10 + header_len:
        raise Dcp1Error(f"{path}: header says {header_len} bytes, "
                        f"{len(blob) - 10} present")
    try:
        header = json.loads(blob[10:10 + header_len].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise Dcp1Error(f"{path}: header is not JSON: {exc}") from exc

    compressed = blob[10 + header_len:]
    try:
        body = zlib.decompress(compressed)
    except zlib.error as exc:
        raise Dcp1Error(f"{path}: body does not decompress: {exc}") from exc
    if len(body) != header.get("body_bytes"):
        raise Dcp1Error(f"{path}: body is {len(body)} bytes, header says "
                        f"{header.get('body_bytes')}")
    digest = hashlib.sha256(body).hexdigest()
    if digest != header.get("body_sha256"):
        raise Dcp1Error(f"{path}: body does not match its hash")

    strings = header.get("strings") or [""]
    counts = header.get("counts") or {}
    out = {}
    offset = 0
    for kind in header.get("record_types") or []:
        n = int(counts.get(kind, 0))
        fields = (header.get("fields") or {}).get(kind) or FIELDS[kind]
        columns = {}
        for field in fields:
            columns[field], offset = decode_column(body, offset, n)
        geom = (header.get("geometry") or {}).get(kind) or {}
        part_prefix, offset = decode_column(body, offset, n + 1)
        vertex_prefix, offset = decode_column(body, offset, int(geom.get("parts", 0)) + 1)
        xs, offset = decode_column(body, offset, int(geom.get("vertices", 0)))
        ys, offset = decode_column(body, offset, int(geom.get("vertices", 0)))

        records = []
        for i in range(n):
            record = {}
            for field in fields:
                value = columns[field][i]
                if field == "name":
                    value = strings[value] if 0 <= value < len(strings) else ""
                record[field] = value
            part_lengths = [vertex_prefix[j + 1] - vertex_prefix[j]
                            for j in range(part_prefix[i], part_prefix[i + 1])]
            vertices = [[xs[k], ys[k]] for k in range(vertex_prefix[part_prefix[i]],
                                                     vertex_prefix[part_prefix[i + 1]])]
            parts = unflatten(part_lengths, vertices)
            record["geom"] = (parts[0] if kind == "road" and len(parts) == 1
                              else parts)
            records.append(record)
        out[kind] = records
    if offset != len(body):
        raise Dcp1Error(f"{path}: {len(body) - offset} bytes left over at the end of "
                        f"the body; header and body disagree")
    return {"header": header, "records": out}


def body_sha256(path) -> str:
    """SHA-256 of the *uncompressed* body, without parsing the records.

    Used by the parity test to compare this reader and the Godot reader even if
    their zlib output differs.
    """
    blob = Path(path).read_bytes()
    if blob[:4] != MAGIC:
        raise Dcp1Error(f"{path}: not a pack")
    (header_len,) = struct.unpack_from("<I", blob, 6)
    body = zlib.decompress(blob[10 + header_len:])
    return hashlib.sha256(body).hexdigest()


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print(__doc__)
        raise SystemExit(2)
    pack = read_pack(sys.argv[1])
    print(json.dumps({"header": pack["header"],
                      "records": {k: len(v) for k, v in pack["records"].items()}},
                     indent=2, sort_keys=True))
