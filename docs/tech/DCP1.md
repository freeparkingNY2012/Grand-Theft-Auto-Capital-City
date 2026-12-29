# DCP1 — the pack file format

One file holds one pack: the records of one 1 km cell of the world. Written by
`tools/pack/dcp1.py`, read by the same file in Python and by
`game/world/streaming/dcp1_reader.gd` in Godot. Standard library only on both
sides: `struct`, `json`, `zlib`, `hashlib` in Python; `PackedByteArray`,
`FileAccess` and Godot's `ZIPReader`-free `decompress` in GDScript.

Format version: **1**. Schema version: **1**. Both are integers in the header.
A file whose version the reader does not know is rejected, never guessed at.

## Layout

| Offset | Size | What |
|---|---|---|
| 0 | 4 | magic `DCP1` (ASCII) |
| 4 | 2 | format version, unsigned 16-bit little-endian |
| 6 | 4 | header length in bytes, unsigned 32-bit little-endian |
| 10 | H | header: UTF-8 JSON object, keys sorted, `,` and `:` separators, no newline |
| 10+H | rest | body: one zlib stream (level 9) whose decompressed bytes are the body described below |

Byte order is little-endian everywhere, for every integer, in the header's
binary parts and in the body. The header is JSON so it can be read by eye with
`python3 -c "import json,sys; ..."` and so a new field never breaks an old
reader.

## Header

```json
{
  "pack_id": "P_0_0",
  "version": 1,
  "schema": 1,
  "codec": "zlib",
  "bounds": {"west": -77.053, "south": 38.883, "east": -77.0415, "north": 38.892},
  "cell_km": [1.1698, 0.995],
  "record_types": ["building", "road"],
  "counts": {"building": 2, "road": 2},
  "fields": {"building": ["osm_id", "levels", "levels_src", "height_mm", "height_mm_src", "name", "name_src"], "road": ["osm_id", "class", "lanes", "lanes_src", "oneway", "maxspeed_kph", "maxspeed_src", "name", "name_src"]},
  "geometry": {"building": {"parts": 3, "vertices": 12}, "road": {"parts": 2, "vertices": 4}},
  "strings": ["", "Constitution Ave NW", "15th St NW"],
  "body_bytes": 512,
  "body_sha256": "…"
}
```

- `pack_id`: from `config/pack_grid.csv`, `P_<col>_<row>`.
- `bounds`: the cell's edges in WGS84 degrees, taken from `config/pack_grid.csv`.
- `cell_km`: the cell's width and height, informational (see D-016).
- `record_types`: the order the record types appear in the body. A reader must
  use this list, not a hard-coded order.
- `counts`: number of records per type.
- `fields`: the scalar fields of each type, in the order their columns appear in
  the body. A field the writer does not know is not written; a field a reader
  does not know is still read, because the columns are positional and the header
  names them.
- `geometry`: for each type, the total number of parts (rings for a building,
  one part per road) and the total number of vertices.
- `strings`: the string table. String fields store an index into it. `""` is
  always index 0 and means "no value"; it keeps the table stable and lets a
  missing name be `0` rather than a separate null flag.
- `body_bytes` and `body_sha256`: the length and the SHA-256 of the
  **uncompressed** body. A reader checks both before trusting anything. Because
  the hash covers the payload and not the zlib stream, the same records give the
  same hash whichever zlib build wrote the file, which is what the parity test
  (2.6.1) compares.
- No timestamps, no host names, no ordering that depends on a hash table: the
  same records must give byte-identical files (step 2.4.2).

## Body

The body is a plain sequence of integer columns — no tags, no lengths, no
pointers. There are exactly two kinds of column:

1. **A scalar column.** `n` values of signed 64-bit little-endian, where `n` is
   the record count of that type. The first value is absolute; every following
   value is the **delta** from the value before it:

   ```
   stored:  v0,    v1 - v0,      v2 - v1,      …
   value:   v0,    v0 + d1,      v0 + d1 + d2, …
   ```

   So a run of equal values stores zeros, and a count that grows by one stores
   ones. Every integer field, every `src` tag and every enum is a column like
   this, in the order the header's `fields` entry gives.

2. **A geometry block**, written after that type's scalar columns, per type:

   | Column | Length | Meaning |
   |---|---|---|
   | `part_prefix` | `n + 1` | prefix sum of parts per record: record *i* owns parts `part_prefix[i] … part_prefix[i+1]-1` |
   | `vertex_prefix` | `parts + 1` | prefix sum of vertices per part: part *j* owns vertices `vertex_prefix[j] … vertex_prefix[j+1]-1` |
   | `x` | `vertices` | easting in **millimetres** |
   | `y` | `vertices` | northing in **millimetres** |

   All four are delta-coded columns too, so one column reader serves the whole
   format. Coordinates are millimetres because the format holds only integers:
   a millimetre is finer than the data has and finer than the game can draw, and
   64-bit columns cannot overflow it anywhere in the region (the whole box is
   under 80 km, so under 8×10⁷ mm).

   For a **building** a part is one ring; ring 0 is the outer wall and any
   further rings are holes. For a **road** there is exactly one part and it is
   the centreline. A record with no geometry stores `part_prefix[i+1] ==
   part_prefix[i]`.

Record types appear in the body in `record_types` order; within a type the
records keep the order the caller passed them in. Nothing is sorted implicitly,
because that would make the output depend on something the caller did not say.

## Field tables

Units are in the column name where it matters (`_mm`, `_kph`). `src` columns use
the same enum everywhere; the enum is the provenance the architecture asks for
(`docs/ARCHITECTURE.md`), so a value that came from the data can be told apart
from one the game made up.

**`src` enum**

| Value | Tag | Meaning |
|---|---|---|
| 0 | `PROC` | procedural: no source had it, the game generated it from a seed |
| 1 | `OSM` | OpenStreetMap, through the extract in `config/sources.yaml` |
| 2 | `TIGER` | US Census TIGER/Line |
| 3 | `COUNTY` | a county or city open-data layer |
| 4 | `DEM` | elevation raster |
| 5 | `AERIAL` | sampled from aerial imagery |

**`road`**

| Field | Type | Unit | What the value means |
|---|---|---|---|
| `osm_id` | int64 | — | the OSM way id, or `-1` for a road that is not in OSM |
| `class` | int64 | enum | 0 unknown, 1 motorway, 2 trunk, 3 primary, 4 secondary, 5 tertiary, 6 residential, 7 service, 8 footway, 9 other |
| `lanes` | int64 | count | number of lanes; `0` means unknown |
| `lanes_src` | int64 | `src` enum | where `lanes` came from |
| `oneway` | int64 | 0/1 | 1 = one-way |
| `maxspeed_kph` | int64 | km/h | `0` means unknown |
| `maxspeed_src` | int64 | `src` enum | where `maxspeed_kph` came from |
| `name` | int64 | string index | index into the header's `strings`; `0` = no name |
| `name_src` | int64 | `src` enum | where `name` came from |
| geometry | block | mm | one part: the centreline |

**`building`**

| Field | Type | Unit | What the value means |
|---|---|---|---|
| `osm_id` | int64 | — | the OSM way or relation id, or `-1` for a generated footprint |
| `levels` | int64 | floors | `0` means unknown |
| `levels_src` | int64 | `src` enum | where `levels` came from |
| `height_mm` | int64 | mm | ridge height above the cell's ground; `0` means unknown |
| `height_mm_src` | int64 | `src` enum | where `height_mm` came from |
| `name` | int64 | string index | index into `strings`; `0` = no name |
| `name_src` | int64 | `src` enum | where `name` came from |
| geometry | block | mm | ring 0 is the outer wall, later rings are holes |

New fields are added at the end of a type's `fields` list with a new `schema`
number; a reader that meets a schema it does not know still reads the columns it
was given, because it reads by name from the header.

## What a reader must check

1. The first 4 bytes are `DCP1`, else "not a pack".
2. The version is known, else "DCP1 version N is not supported".
3. `len(header) == header_len` and the header parses as JSON.
4. `sha256(body) == body_sha256` and `len(body) == body_bytes`, else "body does
   not match its hash" — this is the check that catches a truncated download.
5. The body is exactly used up by the columns the header declares. A short body
   is an error, not a shorter list. A long body is an error too, because it means
   the header and the body came from different writers.

## Why this shape

- **Columnar.** One column is one type, one endianness, one code path, in both
  languages; and streaming a single field later (say, building heights for the
  whole pack) is a contiguous read.
- **Delta-coded integers.** Road ids and coordinates of neighbouring vertices are
  close together, so most deltas are small and zlib turns them into long runs of
  zeros and short literals.
- **JSON header.** Costs a few hundred bytes uncompressed and saves the whole
  class of "the format changed and nobody can tell what the bytes mean".
- **Hash of the uncompressed body.** The parity test can compare Python and Godot
  even if their zlib output differs byte for byte, which it may.
