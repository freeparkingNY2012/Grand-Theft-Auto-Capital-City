# DCP1 — pack format for Grand Theft Auto: Capital City

DCP1 is the on-disk pack format. One file holds one 1 km tile of the city:
the records for that tile, compressed and self-describing. The game streams
these files in from `out/packs/...` (git-ignored) and builds meshes at
runtime. The same bytes are produced and read by `tools/pack/dcp1.py`
(Python, used by the offline compiler and the tests) and by
`game/world/streaming/dcp1_reader.gd` (Godot, used by the running game).

This document is the authority. `tools/pack/dcp1.py` and
`game/world/streaming/dcp1_reader.gd` must follow it exactly. If they
disagree, this file wins and the code is wrong.

## Layout

```
+--------------------------------------------------------------+
| magic          4 bytes   ASCII "DCP1"                        |
| version        1 byte    uint8, currently 1                  |
| header_len     4 bytes   uint32 little-endian                |
| header         header_len bytes  UTF-8 JSON (see below)      |
| body           remaining bytes  zlib-compressed columnar data|
+--------------------------------------------------------------+
```

The body is the compressed form of the columnar record data described
under "Body". `header.body_sha256` is the SHA-256 of the *compressed* body
bytes (everything after the header in the file). A reader must recompute
that digest and reject the file if it does not match: this is how
corruption is detected.

## JSON header

A single UTF-8 JSON object. It MUST be serialized with sorted keys and no
extra whitespace so that two writers produce byte-identical headers for
identical inputs ("deterministic" — see Done-when of 2.4.2). Fields:

| key           | type   | meaning                                              |
|---------------|--------|------------------------------------------------------|
| `pack_id`     | string | Pack identifier, e.g. `P_3_1` (matches `pack_grid.csv`). |
| `schema_version` | int  | `1`. Bumped only when the body layout changes.       |
| `bounds`      | object | `{west, south, east, north}` in WGS84 degrees, rounded to 1e-7. Derived from the records' geometry. `null` if the pack has no geometry. |
| `counts`      | object | `{ "roads": <int>, "buildings": <int> }` record counts per type. |
| `body_sha256` | string | Hex SHA-256 of the compressed body.                  |

## Body

The body is the columnar record data, then `zlib.compress(..., 9)` (Python)
or the equivalent. Before compression it is a flat byte stream built the
same way by writer and reader:

1. For each record type, in this fixed order: `roads`, then `buildings`.
2. Write a `uint32` little-endian **count** of how many records of that
   type follow.
3. For each field of that type, in the fixed field order from the table
   below, write the field as a **column** across all records of that type,
   in the same record order. Records are sorted by `id` ascending before
   writing, so identical inputs give identical output.

### Field encodings

- **`i32`** — a signed integer (coordinates are stored as fixed-point
  degrees × 1e7, see below). The column is **delta-coded**: the first
  value is written as-is, each later value is written as the delta from the
  previous value. Deltas are stored as zig-zag varints (little-endian
  base-128, high bit = continuation, see the varint note).
- **`str`** — a UTF-8 string. Each value is written as a `uint32` length
  in bytes followed by the UTF-8 bytes. Empty string is length 0.
- **`geom`** — a geometry: a list of `(lon, lat)` vertices (a linestring
  for roads, a polygon ring for buildings). Written as a `uint32` vertex
  count, then the vertices as interleaved `i32` fixed-point coordinates
  (`lon*1e7`, `lat*1e7`) delta-coded within the column (first vertex
  absolute, later vertices delta from the previous). Vertex order is
  preserved.

### Varint note

A zig-zag varint encodes a signed integer `n` as `zz = (n << 1) ^ (n >> 63)`
(floors the sign into the low bit), then as base-128 little-endian: emit
`b & 0x7f`, shift right 7; if more bits remain, set the high bit (0x80) on
the emitted byte. To decode, accumulate 7-bit groups, then undo the
zig-zag: `n = (zz >> 1) ^ -(zz & 1)`.

### Fixed-point coordinates

WGS84 degrees are not stored as floats. Each coordinate is `round(deg *
10000000)` so it is an exact integer, then delta-coded as an `i32` column.
This keeps the whole body integer-based and is what makes the body
deterministic and easy to delta-code.

## Record types and fields

Every field carries a `src` tag (the provenance of that field's value):
`OSM`, `TIGER`, `COUNTY`, `DEM`, `AERIAL`, or `PROC` (procedural fallback).
`src` is an `str` field like any other.

### road

| field     | type  | unit            | src meaning                                  |
|-----------|-------|-----------------|----------------------------------------------|
| `id`      | i32   | —               | Stable record id (sort key).                 |
| `src`     | str   | —               | Source of the merged record (OSM/TIGER/PROC).|
| `highway` | str   | class name      | Road class from OSM `highway` (e.g. `primary`). |
| `name`    | str   | text            | Road name from OSM `name`. Empty if none.    |
| `lanes`   | i32   | count           | Lane count from OSM `lanes`, or 0 if unknown.|
| `oneway`  | str   | `yes`/`no`/`1`  | One-way flag from OSM `oneway`.              |
| `maxspeed`| i32   | km/h            | Speed limit from OSM `maxspeed`, or 0.       |
| `geom`    | geom  | WGS84 degrees   | Centreline linestring (fixed-point 1e7).     |

### building

| field     | type  | unit            | src meaning                                     |
|-----------|-------|-----------------|-------------------------------------------------|
| `id`      | i32   | —               | Stable record id (sort key).                    |
| `src`     | str   | —               | Source of the merged record (OSM/COUNTY/PROC).  |
| `building`| str   | class name      | Building class from OSM `building`.             |
| `name`    | str   | text            | Building name from OSM `name`. Empty if none.   |
| `height`  | i32   | metres          | Height from OSM `height`/`building:levels`×3.2, or 0 if procedural. |
| `levels`  | i32   | storeys         | Floor count from OSM `building:levels`, or 0.   |
| `geom`    | geom  | WGS84 degrees   | Footprint polygon ring (fixed-point 1e7), closed by repetition not required. |

## Determinism

Same records and same `pack_id` → byte-identical file. Achieved by:
sorted-keys JSON header with no whitespace, records sorted by `id` before
writing, fixed field and type order, and a fixed zlib compression level (9).
The round-trip and determinism checks (2.4.2) enforce this.

## Reader contract

`read_pack(path)` returns `(header, records)` where `records` is
`{ "roads": [...], "buildings": [...] }`, each record a dict with the
fields above. It raises `ValueError` on a bad magic, an unsupported version,
a truncated header, or a `body_sha256` mismatch. The Godot reader
(`game/world/streaming/dcp1_reader.gd`) returns the same `records` as a
`Dictionary` and must reject the same failures.

## Known parity risk (not a blocker for the Python side)

The body uses zlib (RFC 1950) compression, per the spec. Godot 4's
`PackedByteArray.decompress` does not expose a raw-zlib option on every
version; the matching mode must be chosen when the Godot reader is wired to
the CI render (step 2.6.1). If Godot cannot read the zlib stream, the
Python writer switches to `gzip` (Python `gzip` ↔ Godot
`COMPRESSION_GZIP`) — a wording-only change to this file and to
`dcp1.py`. Flagged here so 2.6.1 knows to verify it.
