# DCP1 — the pack format

DCP1 (Declarative City Pack, version 1) is a small binary file format that holds
one piece of a city: a set of typed records (roads, buildings, …) for a single
1 km × 1 km pack. A pack is self-describing and self-verifying: a reader can load
it without any other file, and can confirm the body is intact from the header's
checksum.

The format is deliberately simple and is implemented twice — once in Python
(standard library only) and once in Godot (GDScript) — so the two must agree
byte for byte.

## File layout

A DCP1 file is, in order:

```
+-----------+--------+------------------+-------------------+
|  magic    | version|  header (JSON)   |  body             |
|  4 bytes  | 4 bytes|  UTF-8, length   |  zlib-compressed  |
|  "DCP1"   | uint32 |  prefix, see below|  column-major data|
+-----------+--------+------------------+-------------------+
```

### Magic

The first four bytes are the ASCII magic `DCP1` (bytes `44 43 50 31`). A reader
checks these bytes first; if they do not match, the file is not a DCP1 pack and
the reader rejects it.

### Version

The next four bytes are the pack format version, a little-endian unsigned 32-bit
integer (`struct.pack("<I", version)`). Version 1 is the current version. A
reader accepts only the version it was written for; a mismatch is a hard error.

### Header (JSON)

Immediately after the version is a JSON object, encoded as UTF-8. The header is
not length-prefixed: the body begins at the first byte after the header's
closing `}`. The header is a single JSON object on one line and contains:

| field            | type    | meaning                                                        |
|------------------|---------|----------------------------------------------------------------|
| `pack_id`        | string  | pack identifier, e.g. `P_0_0`                                |
| `record_type`    | string  | record type held in the body: `road` or `building`             |
| `bounds`         | object  | pack bounds in metres: `west, south, east, north`             |
| `record_count`   | integer | number of records in the body                                  |
| `schema_version` | integer | schema version of the record fields (see field table below)   |
| `sha256`         | string  | lowercase hex sha256 of the **raw (uncompressed) body bytes** |

The `sha256` is computed over the uncompressed body bytes before compression. A
reader decompresses the body, recomputes its sha256, and compares it to the
header value to detect corruption.

### Body

The body holds the records in **column-major** order: one column per field, all
values of a field stored together in record order. This layout is chosen because
integer fields are delta-coded, and deltas are small and cluster well when the
whole column is together.

- **Fields are stored in the order defined by the schema** (see the field table
  below). A reader uses `schema_version` to know which fields to expect and in
  what order.
- **Integer fields are delta-coded.** The first value in a column is stored
  as-is (a signed 64-bit little-endian integer, `struct.pack("<q", v)`); every
  following value is stored as the delta from the previous value, also a signed
  64-bit little-endian integer. The reader reconstructs a value by summing the
  deltas. Delta-coding keeps road/building coordinates compact because adjacent
  records in a pack are spatially close.
- **Float fields are stored as IEEE-754 double-precision little-endian**
  (`struct.pack("<d", v)`), unmodified.
- **String fields** are stored as a count (unsigned 32-bit little-endian,
  `struct.pack("<I", n)`) followed by `n` UTF-8 bytes. A count of `0` means an
  empty string.
- **Boolean fields** are stored as one byte each (`0` or `1`).

After all columns are written, the **entire body is compressed with zlib**
(`zlib.compress`) and that byte sequence is what is appended to the header. The
header's `sha256` refers to the body *before* compression.

## Record fields

The body stores two record types: `road` and `building`. Each record type has a
fixed set of fields; the order of the fields is the order of the columns in the
body. `src` is the OSM tag the value comes from.

### road

| field | type | unit | src | meaning |
|---|---|---|---|---|
| `way_id` | integer | OSM way id | `id` | source OSM way identifier |
| `highway` | string | — | `highway` | road class (motorway, primary, …) |
| `name` | string | — | `name` | road name |
| `lanes` | integer | lanes | `lanes` | number of lanes (0 if absent) |
| `oneway` | boolean | — | `oneway` | `1` if one-way, `0` otherwise |
| `maxspeed` | integer | km/h | `maxspeed` | speed limit (0 if absent) |
| `node_east` | integer | metres (scaled) | geometry (nodes) | delta-coded node easting in the pack |
| `node_north` | integer | metres (scaled) | geometry (nodes) | delta-coded node northing in the pack |

### building

| field | type | unit | src | meaning |
|---|---|---|---|---|
| `way_id` | integer | OSM way id | `id` | source OSM way identifier |
| `building` | string | — | `building` | building class (yes, residential, …) |
| `height` | integer | metres (scaled) | `height` | building height (0 if absent) |
| `building_levels` | integer | levels | `building:levels` | number of storeys (0 if absent) |
| `name` | string | — | `name` | building name |
| `ring_east` | integer | metres (scaled) | geometry (ring) | delta-coded ring easting in the pack |
| `ring_north` | integer | metres (scaled) | geometry (ring) | delta-coded ring northing in the pack |

`src` values that are geometry (`geometry (nodes)`, `geometry (ring)`) mean the
value is taken from the record's coordinate list, not from a named OSM tag.

## Reading order

1. Read 4 bytes; they must equal `DCP1`.
2. Read 4 bytes as the version; accept only the known version.
3. Read the JSON header (UTF-8) up to its closing `}`.
4. Read the rest of the file as the compressed body.
5. Decompress the body with zlib.
6. Recompute the sha256 of the decompressed body; compare to the header.
7. Split the decompressed body into columns by `schema_version`; undo
   delta-coding on integer columns; assemble records.

## Writing order

1. Build the records and split them into columns by field order.
2. Delta-code integer columns; lay out each column's bytes in record order.
3. Concatenate the columns to form the raw body; compute its sha256.
4. Compress the raw body with zlib.
5. Write magic `DCP1`, version, the JSON header (with the sha256), then the
   compressed body.
