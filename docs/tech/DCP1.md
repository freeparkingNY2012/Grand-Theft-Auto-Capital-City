# DCP1 — the pack format

Status: version 1, written in step 2.1.1 (2026-12-29). Our own format (D-004). A pack holds one 1 km cell of the city. Python and Godot both read it. `tools/pack/dcp1.py` is the reference writer and reader; this document is the spec. If the two disagree, the spec wins and the code is fixed.

## Byte layout

All integers are little-endian.

| Offset | Size | Field | Meaning |
|---|---|---|---|
| 0 | 4 bytes | magic | ASCII `DCP1` |
| 4 | 2 bytes | version | `u16`, value `1` |
| 6 | 4 bytes | header_len | `u32`, length in bytes of the header JSON |
| 10 | header_len | header | UTF-8 JSON, keys sorted, no extra whitespace |
| 10 + header_len | rest of file | body | zlib stream (level 9) of the uncompressed body |

### Header (JSON)

| Key | Type | Meaning |
|---|---|---|
| `format` | string | always `DCP1` |
| `version` | int | always `1` |
| `schema_version` | int | version of the field table below; `1` |
| `pack_id` | string | e.g. `P_0_0` (see step 2.2.1) |
| `bounds_utm` | object | `west`, `south`, `east`, `north` in metres, UTM 18N (EPSG:32618) |
| `counts` | object | number of records per type, e.g. `{"road": 12, "building": 40}` |
| `body_bytes` | int | length of the compressed body in bytes |
| `body_sha256` | string | hex sha256 of the **compressed** body bytes |

The writer serialises the header with `sort_keys=True` and no spaces after separators, so the same pack always gives the same header bytes.

### Body (before zlib)

1. **String table.** `u32` count `N`, then `N` entries of `u16` length + UTF-8 bytes. Entry `0` is always the empty string. Every text field stores an index into this table. Strings are sorted and de-duplicated by the writer.
2. **Record blocks**, in this fixed order: `road`, then `building`. Each block is:
   - `u32` record count `n`;
   - for each field in the field table (section 2 below), one **column**;
   - for the point list (roads and buildings), a count column and then the flattened `x` and `y` columns.

### Columns

- **Integer column.** `n` values, each an `i64`. The first value is stored as-is; each later value is stored as the difference from the previous value (delta coding). Delta coding runs across the whole column only; it never crosses a record block.
- **Point columns.** For a record type, the count column holds the number of points of each record (delta-coded). The `x` column and the `y` column hold all points of all records in order, each as one delta-coded `i64` stream that runs across the whole flattened column.
- **Coordinates** are stored as integer **centimetres** in UTM 18N: the writer takes metres and stores `round(metres * 100)`. The reader returns the same integers. No float is stored in the body.

Compression: the whole body is one zlib stream at level 9. The sha256 in the header covers the compressed bytes, so a reader can check a pack before it trusts it.

## Compatibility rules

- A reader rejects a file whose magic is not `DCP1`, whose version is not `1`, or whose `body_sha256` does not match.
- New fields are added by bumping `schema_version`, never by changing the meaning of an existing field.
- Text is UTF-8. Empty text is index `0`.

## 2.1.2 — Field table

Units: metres are stored as centimetres (see above). "Delta" means the column is delta-coded. "Index" means an index into the string table. "src" says where the value came from (`OSM` = OpenStreetMap tag, `PROC` = procedural fill (tags are upper case, as in docs/tech/DCP1.md and the fusion step 3.2.2)).

### Record type `road`

| Name | Type | Unit | Stored as | Meaning of `src` tag |
|---|---|---|---|---|
| id | int | — | delta i64 | OSM way id |
| name | text | — | index | `name` tag; empty if none |
| highway | text | — | index | `highway` tag, e.g. `primary` |
| lanes | int | count | delta i64 | `lanes` tag; `0` = unknown |
| oneway | int | code | delta i64 | `oneway`: `0` unknown, `1` no, `2` yes, `3` reverse |
| maxspeed_kmh | int | km/h | delta i64 | `maxspeed` tag, converted; `0` = unknown |
| src | text | — | index | `OSM` or `PROC` |
| points | list of (x, y) | cm, UTM 18N | count + delta x, delta y | — |

### Record type `building`

| Name | Type | Unit | Stored as | Meaning of `src` tag |
|---|---|---|---|---|
| id | int | — | delta i64 | OSM way or relation id |
| name | text | — | index | `name` tag; empty if none |
| building | text | — | index | `building` tag value, e.g. `office`, `yes` |
| height_cm | int | cm | delta i64 | `height` tag, converted; `0` = unknown |
| levels | int | count | delta i64 | `building:levels` tag; `0` = unknown |
| src | text | — | index | `OSM` or `PROC` (PROC = height filled by the procedural step) |
| points | list of (x, y) | cm, UTM 18N | count + delta x, delta y | footprint outer ring |
