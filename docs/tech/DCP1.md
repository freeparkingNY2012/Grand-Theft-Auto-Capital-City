# DCP1 — the pack format

DCP1 is the binary pack format this project writes and reads. One DCP1 file
holds one 1 km pack of the city: a slice of roads, buildings, and any other
record types the schema defines. The format is small, deterministic, and
readable from Python (stdlib only) and from Godot (GDScript).

This document is the authoritative spec. `tools/pack/dcp1.py` implements it
and `game/world/streaming/dcp1_reader.gd` mirrors it.

## File layout

A DCP1 file is, in order:

```
+------------+------------+------------------+----------------+
|  magic     |  version   |  JSON header     |  body          |
|  4 bytes   |  4 bytes   |  (see below)     |  zlib-compressed |
+------------+------------+------------------+----------------+
```

### Magic

The first 4 bytes are the ASCII string `DCP1` (big-endian, one byte per
character: `0x44 0x43 0x50 0x31`). A reader checks these bytes first and
rejects any file that does not start with them.

### Version

The next 4 bytes are a unsigned big-endian integer (`>I` in Python's
`struct`) giving the format version. Version `1` is this spec. A reader
accepts only the version it was written for; a mismatch is a hard error,
not a silent decode.

### JSON header

The header is a UTF-8 JSON object that starts immediately after the version
field. It is **not** compressed. It is a single line (no pretty-printing) so
it is easy to grep and diff. The header has these keys:

| key | type | meaning |
|---|---|---|
| `pack_id` | string | the pack's id, e.g. `P_0_0` (matches `config/pack_grid.csv`) |
| `bounds` | object | the pack's bounds in EPSG:32618 metres: `{ west, south, east, north }` |
| `records` | object | record counts per type, e.g. `{ "road": 12, "building": 40 }` |
| `schema` | integer | the schema version this pack was written with |
| `body_sha256` | string | lowercase hex sha256 of the **decompressed** body bytes |
| `body_len` | integer | length in bytes of the **decompressed** body |

The header ends with a newline (`0x0A`) so the body starts on a clean byte
boundary. The body is the zlib-compressed payload; `body_sha256` and
`body_len` describe the body **after** decompression, so a reader can verify
the body before trusting it.

### Body

The body is the zlib-compressed payload. After decompression it is a
**columnar** layout: one column per field, fields grouped by record type,
and each column stored in order as a flat sequence of values.

Layout of the decompressed body:

```
[ record_type_0 name (len-prefixed utf-8) ]
[ column_0 (field_0) values ]
[ column_1 (field_1) values ]
...
[ record_type_1 name (len-prefixed utf-8) ]
[ column_0 (field_0) values ]
...
```

For each record type, the body stores:

1. The record type name as a length-prefixed UTF-8 string: a 4-byte
   unsigned big-endian length followed by that many bytes of UTF-8.
2. One column per field defined for that record type (see the field table
   below). Each column is a flat array of values, stored in record order.

**Integers are delta-coded.** For an integer column, the first value is
stored as a signed 64-bit big-endian integer (`>q`). Each subsequent value
stores the *difference* from the previous value, also as a signed 64-bit
big-endian integer. Delta coding keeps coordinate deltas (which are small)
compact even when the absolute coordinates are large.

**Floats** are stored as IEEE-754 doubles, big-endian (`>d`), one per
value, in record order. **Strings** are stored as length-prefixed UTF-8
(4-byte unsigned big-endian length, then bytes). **Booleans** are stored as
one byte each (`0` or `1`).

The whole body — after all columns for all record types are laid out — is
compressed with **zlib** (`zlib.compress`, default level) and written as the
file's body section.

## Determinism

Same inputs and same seed give byte-identical packs. The writer never embeds
a timestamp, a random value, or a machine-specific path. Field order within
a record type is fixed by the schema (not by input order), so re-running the
pipeline over unchanged data produces the same bytes.

## Record types and fields

The schema stores two record types: `road` and `building`. Each field below
carries a `src` tag so provenance survives into the game (D-004).

### `road`

| field | type | unit | `src` tag meaning |
|---|---|---|---|
| `id` | integer (delta) | — | source record id; `OSM` = OSM way id, `TIGER` = TIGER road id |
| `x1` | float | metres (EPSG:32618) | start node x; `OSM`, `TIGER`, or `PROC` |
| `y1` | float | metres (EPSG:32618) | start node y; `OSM`, `TIGER`, or `PROC` |
| `x2` | float | metres (EPSG:32618) | end node x; `OSM`, `TIGER`, or `PROC` |
| `y2` | float | metres (EPSG:32618) | end node y; `OSM`, `TIGER`, or `PROC` |
| `width` | float | metres | carriageway width; `OSM`, `TIGER`, `COUNTY`, or `PROC` |
| `lanes` | integer (delta) | count | number of lanes; `OSM`, `TIGER`, or `PROC` |
| `oneway` | boolean | — | 1 if one-way toward (x2,y2); `OSM` or `PROC` |
| `maxspeed` | float | m/s | speed limit; `OSM`, `COUNTY`, or `PROC` |
| `name` | string | — | street name; `OSM`, `TIGER`, or `COUNTY` |
| `src` | string | — | provenance of this record's primary source: `OSM`, `TIGER`, `COUNTY` |

### `building`

| field | type | unit | `src` tag meaning |
|---|---|---|---|
| `id` | integer (delta) | — | source record id; `OSM` = OSM way/relation id |
| `ring` | string | — | polygon ring as "x,y x,y …" (EPSG:32618, metres); `OSM` |
| `height` | float | metres | building height; `OSM`, `AERIAL`, or `PROC` |
| `levels` | integer (delta) | count | building:levels; `OSM` or `PROC` |
| `name` | string | — | building name; `OSM` or `COUNTY` |
| `src` | string | — | provenance of this record's primary source: `OSM`, `AERIAL`, `COUNTY` |

### `src` tag values

`OSM` — OpenStreetMap. `TIGER` — US Census TIGER/Line. `COUNTY` — county or
city open data. `DEM` — elevation source. `AERIAL` — aerial imagery source.
`PROC` — generated by a seeded procedural rule because the source did not
provide the value.

## Reading a pack

1. Read the 4 magic bytes; reject if not `DCP1`.
2. Read the 4-byte version; reject if unsupported.
3. Read the JSON header up to its terminating newline; parse it.
4. Read the remaining bytes as the zlib body; decompress.
5. Verify the decompressed length equals `body_len` and its sha256 equals
   `body_sha256`; reject on mismatch.
6. Walk the decompressed body: for each record type, read the name, then
   each field column, decoding integers with delta coding.
7. Reassemble records: row `i` of a record type is the `i`-th value of each
   of its field columns, taken together.

## Versioning

- Bump the version integer only for a change that breaks an old reader.
- Additive changes (a new record type, a new field on an existing type)
  bump the **schema** integer in the header, not the file version, so old
  readers still open the file and skip the fields they do not know.
