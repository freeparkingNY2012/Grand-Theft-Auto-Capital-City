# DCP1 — pack format, version 1

DCP1 is our own pack format (D-004). One file holds one 1 km pack (8 × 8 tiles of 128 m, see `config/region.yaml`). The method follows the tile → pack → stream approach; no code or format is copied.

Status: version 1, written in step 2.1.1 (session f0ca2010). The writer is `tools/pack/dcp1.py` (step 2.3.1); the reader is `read_pack` in the same file (step 2.4.1). A Godot reader is `game/world/streaming/dcp1_reader.gd` (step 2.5.1).

## 1. File layout (all integers little-endian)

| offset | size | field | meaning |
|---|---|---|---|
| 0 | 4 | magic | ASCII `DCP1` |
| 4 | 2 | version | `u16`, must be `1` |
| 6 | 4 | header_len | `u32`, byte length of the header |
| 10 | header_len | header | UTF-8 JSON, keys sorted, no extra whitespace |
| 10 + header_len | rest of file | body | zlib stream (level 9) of the payload, see §3 |

### 1.1 Header (JSON object)

| key | type | meaning |
|---|---|---|
| `pack_id` | string | e.g. `P_0_1`, from `config/pack_grid.csv` |
| `bounds` | object | `west`, `south`, `east`, `north` in metres, EPSG:32618 (UTM 18N) |
| `schema_version` | int | `1` |
| `counts` | object | record count per type, e.g. `{"building": 3, "road": 2}` |
| `fields` | object | per type, the ordered list of `[name, type]` pairs (§2) |
| `body_len` | int | byte length of the compressed body |
| `body_sha256` | string | lowercase hex sha256 of the **compressed** body bytes |
| `payload_len` | int | byte length of the **uncompressed** payload (§3). Added in v1 before any pack was released (D-022) so that the Godot reader can size its decompression buffer |

The reader checks `magic`, `version`, `body_len` and `body_sha256` before it decompresses anything, and `payload_len` after.

## 2. Record types and fields

Road geometry was missing from the first draft of this spec; `centreline` was added to v1 before any pack was released (D-023).

Types: `road`, `building`. The body stores the types in this order: `road`, then `building`. A type with zero records is still listed in `counts` with `0`.

Column encodings (§3):
- `i64d` — 64-bit signed integer, **delta-coded** (first value, then each value minus the one before).
- `f64` — 64-bit IEEE float. Must be finite; the writer refuses NaN and infinities.
- `u8` — one byte, a `src` code (below).
- `str` — UTF-8 text, each value as `u32` byte length then the bytes. Not delta-coded.

### 2.1 `road`

| field | type | unit | src tag meaning |
|---|---|---|---|
| `id` | i64d | OSM way id | always OSM |
| `name` | str | text, `""` when the tag is absent | OSM `name` tag |
| `class` | str | OSM `highway` value, e.g. `primary` | OSM `highway` tag |
| `centreline` | str | closed or open polyline as `x y;x y;...` in metres, EPSG:32618, at least two points | OSM way geometry (the road ribbon is built from it in phase 4) |
| `lanes` | i64d | count; `-1` when unknown | OSM `lanes` tag (src_lanes) |
| `width_m` | f64 | metres, total carriageway width | OSM if given, otherwise PROC from the class rule (src_width) |
| `src_lanes` | u8 | src code of `lanes` | see §2.3 |
| `src_width` | u8 | src code of `width_m` | see §2.3 |

### 2.2 `building`

| field | type | unit | src tag meaning |
|---|---|---|---|
| `id` | i64d | OSM way or relation id | always OSM |
| `name` | str | text, `""` when absent | OSM `name` tag |
| `height_m` | f64 | metres; `0.0` when unknown until phase 3 fills it | OSM `height` tag, or `levels × 3.2`, or PROC (src_height) |
| `levels` | i64d | count; `-1` when unknown | OSM `building:levels` tag |
| `footprint` | str | closed ring as `x y;x y;...` in metres, EPSG:32618, first point repeated last | OSM geometry |
| `src_height` | u8 | src code of `height_m` | see §2.3 |

### 2.3 `src` codes (u8)

| code | tag | meaning |
|---|---|---|
| 0 | NONE | no value (only with a sentinel: `-1`, `0.0`, `""`) |
| 1 | OSM | OpenStreetMap |
| 2 | TIGER | Census TIGER |
| 3 | COUNTY | county or city open data |
| 4 | DEM | elevation model |
| 5 | AERIAL | aerial imagery sample |
| 6 | PROC | procedural rule (seeded, see phase 3) |

## 3. Body (before zlib)

For each type in order, for each field in the order of `fields[type]`, one column of `counts[type]` values:
- `i64d`: the first value as `i64`, then `i64` differences. Packed as `count × int64 LE`.
- `f64`: `count × float64 LE`.
- `u8`: `count × uint8`.
- `str`: for each value, `u32 LE` byte length, then the UTF-8 bytes.

The payload is the concatenation of all columns. The body is `zlib.compress(payload, level=9)`. No other compression is used in v1 (D-008).

## 4. Determinism

Same records and same bounds give byte-identical files: JSON keys are sorted, zlib level is fixed, and records are written in the order given. The writer does not store timestamps or paths. Tests: `tools/tests/test_dcp1_roundtrip.py` (step 2.4.2).

## 5. Errors

A reader raises on: wrong magic, unknown version, header that is not JSON, `body_len` mismatch, `body_sha256` mismatch, or a count that does not match the columns.
