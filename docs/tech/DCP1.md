# DCP1 — pack format, version 1

DCP1 is our own pack format (D-004). One pack holds the records for one cell of the
pack grid (`config/pack_grid.csv`, 1 km cells, D-025). Python writes and reads it in
`tools/pack/dcp1.py`; Godot will read it in `game/world/streaming/dcp1_reader.gd` (2.5.1).
Nothing here is copied from another project's format.

## 1. File layout (all integers little-endian)

| Offset | Size | Field | Meaning |
|---|---|---|---|
| 0 | 4 bytes | magic | ASCII `DCP1`. Anything else is not a DCP1 file. |
| 4 | 2 bytes | version | `uint16`. This document describes version `1`. |
| 6 | 4 bytes | header_len | `uint32`. Length in bytes of the header JSON. |
| 10 | header_len | header | UTF-8 JSON object, see section 2. Written with sorted keys, no spaces. |
| 10 + header_len | rest | body | zlib stream (RFC 1950, default level 6). Decompresses to the body in section 3. |

A reader checks the magic and the version first, then the header, then decompresses
the body and checks its sha256 against `body_sha256` before it trusts any column.

## 2. Header (JSON)

| Key | Type | Meaning |
|---|---|---|
| `format` | string | always `"DCP1"` |
| `version` | int | always `1` |
| `schema_version` | int | always `1` for this document |
| `pack_id` | string | pack id from the grid, e.g. `P_1_0` |
| `bounds_wgs84` | object | `{"west","south","east","north"}` in degrees, the pack's cell |
| `counts` | object | `{"road": n, "building": m}`, number of records of each type |
| `compression` | string | always `"zlib"` |
| `body_len` | int | length of the body in bytes **after** decompression |
| `body_sha256` | string | hex sha256 of the **decompressed** body |
| `precision` | string | `"1e-7 deg"`: coordinates are stored as integers in units of 1e-7 degree |

## 3. Body (decompressed)

The body is a string table, then one table per record type in the order `road`,
`building`.

1. **String table.** `uint32` count `S`, then `S` entries of `uint32` byte length
   followed by UTF-8 bytes. Entry 0 is always the empty string. A string field in a
   record is stored as an index into this table (an `int64` column).
2. **Record tables.** For each type: `uint32` record count `N`, then one column per
   field in the order listed in section 4. Every column is `N` values of `int64`
   little-endian, **delta-coded**: the first value is stored as is, every later value
   is stored as the difference from the previous value in that column. Columns that
   hold points (`pts_n`, `lon_e7`, `lat_e7`) are flattened over all records, so the
   point column for record 0 comes first.
3. **Missing numbers** are stored as the sentinel `-2147483648` (`INT_MIN32`). Height
   is stored in millimetres so it stays an integer.

Coordinates: `lon_e7 = round(lon * 1e7)`, `lat_e7 = round(lat * 1e7)`. A reader
divides by `1e7`. The precision is about 1 cm.

Determinism: the same records, written twice, give identical bytes. The header JSON is
written with sorted keys and the zlib level is fixed at 6, so the output is stable.

## 4. Field table

The table lists the fields in the order they are stored. `src` names where the record
came from (the source tag). Units are metres unless stated.

| Record | Field | Type | Unit | Meaning |
|---|---|---|---|---|
| road | id | int | — | OSM way id (or a stable id from the source) |
| road | highway | string | — | OSM `highway` tag value, e.g. `primary`, `residential` |
| road | name | string | — | OSM `name` tag, `""` if none |
| road | lanes | int | lanes | OSM `lanes` tag, sentinel if none |
| road | oneway | int | 0 or 1 | 1 if the way is one-way (OSM `oneway=yes`), else 0 |
| road | maxspeed | int | km/h | OSM `maxspeed` converted to km/h, sentinel if none |
| road | src | string | — | source tag: `osm:<extract>` for OSM-derived records |
| road | pts_n | int | points | number of points of this road |
| road | lon_e7 | int | 1e-7 deg | longitude of each point, all roads flattened |
| road | lat_e7 | int | 1e-7 deg | latitude of each point, all roads flattened |
| building | id | int | — | OSM way or relation id |
| building | name | string | — | OSM `name` tag, `""` if none |
| building | height_mm | int | mm | height in millimetres, sentinel if unknown |
| building | levels | int | storeys | OSM `building:levels`, sentinel if none |
| building | src | string | — | source tag: `osm:<extract>` or `procedural` (3.3.1) |
| building | pts_n | int | points | number of ring points of this building |
| building | lon_e7 | int | 1e-7 deg | longitude of each ring point, all buildings flattened |
| building | lat_e7 | int | 1e-7 deg | latitude of each ring point, all buildings flattened |

A count of table rows for this document: 2 record types, 18 fields in total.

## 5. Versioning

A reader that sees a version it does not know refuses the file and says which version it
found. Version changes are decisions (write them in `docs/DECISIONS.md`).
