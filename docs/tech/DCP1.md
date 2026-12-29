# DCP1 pack format (step 2.1.1, field list 2.1.2)

One pack = one 1 km cell (`config/pack_grid.csv`). Deterministic: same
records in, byte-identical file out (no timestamps anywhere in the file).

## Layout

| Offset | Size | Contents |
|---|---|---|
| 0 | 4 | Magic bytes `DCP1` |
| 4 | 2 | Format version, unsigned big-endian (currently 1) |
| 6 | 4 | Header length in bytes, unsigned big-endian |
| 10 | header length | UTF-8 JSON header (see below) |
| after header | rest of file | Body: zlib-compressed columnar JSON (see below) |

## Header (JSON)

| Field | Type | Meaning |
|---|---|---|
| pack_id | string | e.g. `P_0_0` |
| bounds | object | `{west, south, east, north}` in WGS84 degrees |
| schema_version | int | Record schema version (currently 1) |
| counts | object | `{"road": n, "building": m}` record counts |
| body_sha256 | string | Hex sha256 of the compressed body bytes as stored |

## Body

UTF-8 JSON, then zlib-compressed as a whole. Columns are stored columnar
(one array per field, records in stable input order). Coordinate columns
are integers scaled by 10^7 and delta-coded: each value is stored as the
difference from the previous value in the same polyline/ring (first value
absolute), as a flat int list per record under `<kind>_coords_delta`.

## Record types and fields (2.1.2)

Common: every field also has a `<field>_src` tag recording provenance
(`OSM`, `COUNTY`, `TIGER`, `DEM`, `AERIAL`, `PROC` = procedural fallback).

| Record | Field | Type | Unit | src meaning |
|---|---|---|---|---|
| road | id | string | — | Source feature id |
| road | lanes | int | lanes | OSM `lanes` tag, else PROC default 2 |
| road | lanes_src | code | — | Provenance of lanes |
| road | name | string | — | OSM `name`, else empty |
| road | name_src | code | — | Provenance of name |
| road | road_class | string | — | OSM `highway` value, else `service` |
| road | road_class_src | code | — | Provenance of road_class |
| road | coordinates | int pairs | deg x 10^7, delta | LineString points, delta-coded |
| building | id | string | — | Source feature id |
| building | height_cm | int | centimetres | OSM `height`; else levels x 320; else seeded PROC |
| building | height_src | code | — | Provenance of height |
| building | levels | int | floors, -1 = unknown | OSM `building:levels` |
| building | levels_src | code | — | Provenance of levels |
| building | name | string | — | OSM `name`, else empty |
| building | name_src | code | — | Provenance of name |
| building | ring | int pairs | deg x 10^7, delta | Footprint polygon ring, delta-coded |

src codes in the body: OSM=0, COUNTY=1, TIGER=2, DEM=3, AERIAL=4, PROC=5.
The Python reader (`tools/pack/dcp1.py:read_pack`) returns records with
float degrees, height in metres (`height_m`), and full src tag strings.
