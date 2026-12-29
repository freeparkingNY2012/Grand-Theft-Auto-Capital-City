# DCP1 — Downtown City Pack, version 1

One pack holds one square piece of the city: its roads, its buildings and its elevation samples, with the source of every field kept. A pack is a single file, about one kilometre on a side, streamed by the game and written by `tools/pack/compile.py`.

This document is the contract. The Python writer (`tools/pack/dcp1.py`), the Python reader (same file), and the Godot reader (`game/world/streaming/dcp1_reader.gd`) all follow it, and `tools/parity.sh` checks that the two readers agree byte for byte.

Status: written in phase 2. Nothing here may change without a new `schema` number in the header and a line in `docs/DECISIONS.md`.

## 1. File layout

```
offset 0   4 bytes      magic, ASCII "DCP1"
offset 4   2 bytes      version, uint16 little-endian (1 today)
offset 6   4 bytes      header_length, uint32 little-endian
offset 10  header_length bytes   header, UTF-8 JSON object (no BOM, no trailing newline)
offset 10+header_length          body, zlib (RFC 1950) stream, deflate level 9
```

- The body's length is `filesize - 10 - header_length`. It is also written in the header as `body_length`, and both must agree; the reader fails if they do not.
- Every integer in the file is little-endian.
- The header is JSON with no whitespace control of its own; the writer emits `json.dumps(..., sort_keys=True, separators=(",", ":"))` so two runs on the same records give identical bytes.
- An empty body is legal (a pack with no roads and no buildings still compresses to a non-empty zlib stream).

## 2. Header JSON

Required keys. Extra keys are allowed and ignored by readers.

| key | type | meaning |
|---|---|---|
| `format` | string | always `"DCP1"` |
| `version` | int | container version, `1` |
| `schema` | int | record schema version, `2` (elevation records added in schema 2; backlog 5.3.1/5.3.2, D-047); a field list change bumps this |
| `pack_id` | string | from `config/pack_grid.csv`, e.g. `P_2_1` |
| `bounds_wgs84` | object | `west`, `east`, `south`, `north` as floats in EPSG:4326 degrees |
| `crs_data` | string | `"EPSG:4326"`, the CRS of `bounds_wgs84` |
| `crs_local` | string | `"EPSG:32618"` (UTM 18N), the CRS of stored coordinates |
| `xy_unit` | string | `"mm"`; coordinates are integers in millimetres |
| `record_order` | array of string | the record types present, in body order: `["road","building","elevation"]` |
| `record_counts` | object | number of records per type, e.g. `{"road": 812, "building": 2140, "elevation": 121}` |
| `elevation_grid` | object (optional) | present when elevation records exist (schema 2): `spacing_mm`, `nx`, `ny` of the sample grid |
| `src_enum` | array of string | the source tags, in index order: `["OSM","TIGER","COUNTY","DEM","AERIAL","PROC"]` |
| `body_length` | int | body bytes after compression |
| `body_plain_length` | int | body bytes before compression; the Godot reader needs it because `PackedByteArray.decompress` requires the output size |
| `body_sha256` | string | lowercase hex sha256 of the compressed body |

A reader that sees another `schema` value refuses the file rather than guessing.

## 3. Body: columnar encoding

The body is the zlib stream of the concatenated columns. There are no row separators, no padding and no per-column lengths: the reader knows the column order from the schema below and the record count from `record_counts`, so it can walk the stream from start to end.

Columns are written in this order: for each record type in `record_order`, for each field in the fixed field order of section 4. All values of one column are contiguous.

### 3.1 Primitive encodings

| kind | bytes | meaning |
|---|---|---|
| `uvarint` | 1..10 | unsigned LEB128, little-endian groups of 7 bits, high bit means "more" |
| `svarint` | 1..10 | zigzag then uvarint: `(n << 1) ^ (n >> 63)` for int64 `n` |
| `string` | `uvarint` length + that many bytes | UTF-8, no terminator, no length limit below 2^32 |

### 3.2 Column kinds

| kind | encoding |
|---|---|
| `i` | one `svarint` per record: absolute value |
| `id` | one `svarint` per record: the difference from the previous record's value, with the first record's difference taken from `0` |
| `e` | one `uvarint` per record: index into `src_enum` |
| `str` | one `uvarint` `n_unique`; then `n_unique` `string`s in order of first appearance; then one `uvarint` per record, the index into that list |

- `id` keeps city coordinates small even though absolute UTM values are around 5 400 000 000 mm. It is used for coordinates only.
- The dictionary in a `str` column is ordered by first appearance, never sorted, so the same records always give the same bytes.
- Missing or unknown numbers are written as `0`; the `src` column says whether the value came from data or from a fallback.

## 4. Records and fields

Coordinates are millimetres in EPSG:32618, absolute (not pack-relative), so a pack can be read without its neighbours. Geometry is a flat list of point offsets into the shared `x_mm` / `y_mm` columns: record *r* owns the next `n_points[r]` points after the points of records `0..r-1`.

`src` values are the `src_enum` indices: `OSM` (from OpenStreetMap), `TIGER` (Census road geometry), `COUNTY` (county or city open data), `DEM` (elevation), `AERIAL` (aerial imagery), `PROC` (procedural fallback).

### 4.1 `road`

| field | kind | unit | `src` tag meaning |
|---|---|---|---|
| `osm_id` | `i` | none (OSM way id) | always `OSM`; not a `src`-tracked field |
| `n_points` | `i` | count | number of points this road owns; at least 2 |
| `x_mm` | `id` | mm, EPSG:32618 easting | `OSM` or `TIGER` — whichever supplied the geometry |
| `y_mm` | `id` | mm, EPSG:32618 northing | same `src` as `x_mm` |
| `highway` | `str` | none | `OSM`; the `highway` tag value (`residential`, `primary`, …) |
| `name` | `str` | none | `OSM`; empty string when unnamed |
| `lanes` | `i` | count, 0 = unknown | `OSM` when the tag exists, `PROC` when filled from the road class |
| `oneway` | `i` | 0 unknown, 1 yes, 2 no | `OSM` when tagged, `PROC` when derived from road class |
| `maxspeed_kmh` | `i` | km/h, 0 = unknown | `OSM` when tagged, `PROC` when derived from road class |
| `src_highway` | `e` | — | source of `highway` |
| `src_name` | `e` | — | source of `name` |
| `src_lanes` | `e` | — | source of `lanes` |
| `src_oneway` | `e` | — | source of `oneway` |
| `src_maxspeed` | `e` | — | source of `maxspeed_kmh` |

### 4.2 `building`

| field | kind | unit | `src` tag meaning |
|---|---|---|---|
| `osm_id` | `i` | none (OSM way or relation id) | always `OSM`; not a `src`-tracked field |
| `n_points` | `i` | count | points in the footprint ring; at least 3 |
| `x_mm` | `id` | mm, EPSG:32618 easting | `OSM` or `COUNTY` — whichever supplied the footprint |
| `y_mm` | `id` | mm, EPSG:32618 northing | same `src` as `x_mm` |
| `height_mm` | `i` | mm, 0 = unknown | `OSM` from `height`, `COUNTY` from a county layer, `DEM` from elevation, `PROC` from the seeded fallback |
| `levels` | `i` | floors, 0 = unknown | `OSM` from `building:levels`, else `PROC` |
| `name` | `str` | none | `OSM`; empty string when unnamed |
| `src_height` | `e` | — | source of `height_mm` |
| `src_levels` | `e` | — | source of `levels` |
| `src_name` | `e` | — | source of `name` |

### 4.3 `elevation`

One record per terrain grid sample (schema 2; backlog 5.3.1/5.3.2). The grid geometry (`spacing_mm`, `nx`, `ny`) is in the header's optional `elevation_grid` object; samples are stored in row-major order from the south-west corner, west to east within each row.

| field | kind | unit | `src` tag meaning |
|---|---|---|---|
| `osm_id` | `i` | none (sample index, row-major) | not a `src`-tracked field |
| `n_points` | `i` | count | always 1 |
| `x_mm` | `id` | mm, EPSG:32618 easting | `DEM` for real samples, `PROC` for synthetic (D-016) |
| `y_mm` | `id` | mm, EPSG:32618 northing | same `src` as `x_mm` |
| `elev_mm` | `i` | mm above NAVD88 (may be negative) | `DEM` from dc_dem, `PROC` from the synthetic grid |
| `src_elev` | `e` | — | source of `elev_mm` |

## 5. Determinism

Same inputs and same pack id must give byte-identical files. This requires:

- `json.dumps(..., sort_keys=True, separators=(",", ":"))` for the header.
- Records sorted by `osm_id` before writing (the compiler sorts; the writer does not reorder).
- Dictionary columns ordered by first appearance, which is stable once the records are sorted.
- zlib level 9, default strategy, no timestamp (zlib streams from `zlib.compress` carry no mtime).
- Floats never stored; all numbers are integers.

`tools/tests/test_dcp1_roundtrip.py` writes the same records twice and compares the bytes.

## 6. What this format does not do

- No compression other than zlib (see D-008: zstd only if measured to be needed).
- No water or trees yet; those record types arrive with their phases and bump `schema`. Elevation arrived in schema 2 (backlog 5.3.1/5.3.2, D-047).
- No spatial index inside a pack; a pack is small enough to read whole.
- No version negotiation beyond `schema`; a mismatched `schema` is an error, not a best effort.

## 7. In-memory shape (Python and GDScript)

A record is a dict with `osm_id`, `xy` (a list of `(x_mm, y_mm)` integer points) and the named fields of section 4. `n_points` is never set by hand: it is `len(xy)` on write and rebuilt on read. Missing numbers default to `0`, missing strings to `""`, and a missing `src` tag to `PROC`.
