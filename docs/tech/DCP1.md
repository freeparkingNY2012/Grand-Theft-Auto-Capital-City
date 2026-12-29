# DCP1 — the pack format

DCP1 is our own binary format for one pack: one 1 km square of the pilot city
(D-004, D-008). A pack holds road and building records. The writer and reader
live in `tools/pack/dcp1.py` (Python) and `game/world/streaming/dcp1_reader.gd`
(Godot). Both follow this document. Python standard library only
(`struct`, `json`, `zlib`, `hashlib`).

## 1. File layout

All integers are little-endian.

| offset | size | content |
|---|---|---|
| 0 | 4 bytes | magic: the ASCII bytes `DCP1` |
| 4 | 2 bytes | format version, `u16`. This document is version `1` |
| 6 | 4 bytes | header length `N`, `u32` |
| 10 | N bytes | header: UTF-8 JSON (section 2) |
| 10+N | rest of file | body: zlib-compressed raw body (section 3) |

## 2. JSON header

The header is compact JSON with keys sorted (`sort_keys=True`, separators
`,` and `:`), so the same pack always gives the same bytes.

| key | type | meaning |
|---|---|---|
| `pack_id` | string | pack id from `config/pack_grid.csv`, e.g. `P_0_0` |
| `schema_version` | int | `1`. Must match section 4 |
| `bounds` | object or null | `west`, `south`, `east`, `north` in metres, EPSG:32618 |
| `record_counts` | object | number of records per type: `road`, `building` |
| `raw_length` | int | byte length of the raw body before zlib |
| `body_sha256` | string | sha256 hex of the compressed body bytes (the bytes after the header) |

## 3. Body

The raw body is the record types in this order: `road`, then `building`.
For each type, the fields are written in the order of section 4. Each field is
one column block:

1. `u32` block length (bytes that follow in this block).
2. Presence bitmap: `ceil(n/8)` bytes, bit `i` (LSB first) is 1 when record `i`
   has the field. `n` is the record count of the type.
3. Values for the present records only, in record order. The encoding depends on
   the kind (below).
4. `src` column: `n` bytes, one `u8` per record, the source code of this field
   (section 5). Code 0 when the field is absent.

Kinds:

- `int`: signed `i64`. Each value is stored as the difference from the previous
  present value (the first is the difference from 0). Integers are delta-coded.
- `float`: `f64`, stored as is.
- `str`: `u32` byte length, then UTF-8 bytes.
- `xy`: `u32` point count `m`, then `m` pairs of `f64` (x, y) in metres.

The whole raw body is zlib-compressed (level 9) to give the body. Zlib is the
first choice; zstd is not used unless it is measured to be needed (D-008).

## 4. Field table

Schema version 1. `unit` is the unit of the stored value. `src` meaning is in
section 5.

### road

| field | type | unit | src tag meaning |
|---|---|---|---|
| `id` | int | OSM way id | OSM: the way id from the extract |
| `name` | str | text | OSM: the `name` tag |
| `highway` | str | OSM `highway` value (e.g. `primary`) | OSM: the `highway` tag |
| `lanes` | int | count of lanes | OSM: the `lanes` tag. PROC: procedural fallback (step 3.3) |
| `oneway` | int | 0 or 1 | OSM: the `oneway` tag |
| `maxspeed_kmh` | int | km/h | OSM: the `maxspeed` tag, converted to km/h |
| `geom` | xy | metres, EPSG:32618 | OSM: the way's node positions, reprojected |

### building

| field | type | unit | src tag meaning |
|---|---|---|---|
| `id` | int | OSM way or relation id | OSM: the id from the extract |
| `name` | str | text | OSM: the `name` tag |
| `building` | str | OSM `building` value (e.g. `yes`) | OSM: the `building` tag |
| `height_m` | float | metres | OSM: the `height` tag. PROC: from levels × 3.2 m or a seeded value (step 3.3) |
| `levels` | int | count of storeys | OSM: the `building:levels` tag |
| `footprint` | xy | metres, EPSG:32618 | OSM: the outer ring, reprojected |

## 5. src tags

Every field of a record carries a source tag in the `src` column.

| code | tag | meaning |
|---|---|---|
| 0 | `NONE` | the field is absent for this record; nothing stored |
| 1 | `OSM` | the value came from an OpenStreetMap tag |
| 2 | `PROC` | the value is a procedural fallback (phase 3) |

## 6. Determinism and checks

- Same records, same `pack_id`, same bounds give byte-identical files.
- Readers check the magic, the version, `schema_version`, `body_sha256` and
  `raw_length`, and fail on a mismatch.

## 7. Pack grid (`config/pack_grid.csv`)

Columns: `pack_id,west,south,east,north`. Corners are in metres, EPSG:32618
(UTM 18N), not degrees. Pack ids are `P_<col>_<row>`, counted from the
west and south edges of the grid. Cells are 1000 m squares. The pilot grid has
4 columns and 2 rows (D-026). Its east-west span is centred on the must_contain
landmarks, and its south edge is the south edge of the pilot box (D-027).
