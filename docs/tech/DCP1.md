# DCP1 pack format

DCP1 stores one 1 km tile pack (see `tools/pack/grid.py`, `config/pack_grid.csv`)
as a single deterministic binary file. The Python writer/reader is
`tools/pack/dcp1.py`; the Godot reader is `game/world/streaming/dcp1_reader.gd`.
Both must produce/accept exactly the layout below (step 2.6.1 parity).

## Byte layout

| Offset | Size | Contents |
| --- | --- | --- |
| 0 | 4 | Magic bytes `DCP1` (ASCII) |
| 4 | 4 | Header length in bytes, unsigned little-endian (`struct <I`) |
| 8 | N | JSON header, UTF-8, keys sorted, no spaces (`separators=(",", ":")`) |
| 8+N | rest | Body: the columnar payload below, zlib-compressed as one block |

## Header

The header is one JSON object with exactly these keys:

| Key | Type | Meaning |
| --- | --- | --- |
| `version` | int | DCP1 format version. Currently `1`. |
| `schema_version` | int | Record schema version (field meanings below). Currently `1`. |
| `pack_id` | string | Pack id from `config/pack_grid.csv`, e.g. `P_2_1`. |
| `bounds` | object or null | `{west, south, east, north}` in WGS84 degrees, or `null` when unknown. |
| `record_counts` | object | Map of record type name to count, e.g. `{"building": 2, "road": 3}`. |
| `body_sha256` | string | Lowercase hex SHA-256 of the **compressed** body bytes (everything after the JSON header). |
| `body_plain_length` | int | Length in bytes of the body **before** zlib compression. Godot readers need this because `PackedByteArray.decompress(size, mode)` requires the output size up front. |

## Body (before compression)

Record types are stored in alphabetical order of type name. For each type:

| Order | Size | Contents |
| --- | --- | --- |
| 1 | 1 byte + n | Type name length (unsigned byte), then the UTF-8 type name, e.g. `road`. |
| 2 | 4 | Record count, unsigned little-endian (`struct <I`). |
| 3 | 2 | Field count, unsigned little-endian (`struct <H`). |
| 4 | per field | Field name length (1 byte) + UTF-8 field name, in column order. |
| 5 | per column | One column (see below), in the same order as the field names. |

Field order is the order fields first appear when scanning that type's records
in input order. The same input records always give the same order.

### Columns

Each column stores one field for every record of the type, in record order:

| Part | Size | Contents |
| --- | --- | --- |
| Presence bitmap | `ceil(count / 8)` bytes | Bit 1 = record has this field. Bit `i` is in byte `i // 8`, bit `i % 8` (least-significant bit first). Zero bytes when count is 0. |
| Kind tag | 1 byte | `0` = integer column, `1` = float column, `2` = string column. Inferred from the first present value (bools are stored as integers 0/1). |
| Values | varies | One value per present record, in record order, encoded by kind below. |

| Kind tag | Encoding per value |
| --- | --- |
| 0 (int) | Delta-coded signed integers: the first present value is stored as a zigzag varint; each later value is stored as a zigzag varint of its difference from the previous present value. Zigzag map: `0→0, -1→1, 1→2, -2→3, 2→4`; varint is little-endian base-128 with the high bit set on all but the last byte. |
| 1 (float) | IEEE-754 double, little-endian (`struct <d`). Ints in a float column are not allowed; write floats as floats. |
| 2 (string) | Unsigned 16-bit little-endian byte length (`struct <H`), then that many UTF-8 bytes. |

A column with no present values (can only happen when the record count is 0,
since field names come from present records) has kind tag `0` and no values.

The whole body payload above is compressed with zlib (`zlib.compress` at the
default level) and stored as the file body. The header `body_sha256` is taken
over those compressed bytes.

## Determinism

Same pack id, bounds, schema version and records give byte-identical files:
record types are sorted, JSON keys are sorted with compact separators, zlib
output has no timestamp, and no dict iteration order leaks into the output.

## Reader rules

A reader must: check the magic is `DCP1`; parse the header length and JSON;
recompute the SHA-256 of the remaining bytes and refuse the pack on mismatch;
decompress the body; decode every type/column; and return records with missing
fields absent (not null). Writers must refuse a column whose present values mix
kinds (e.g. int and string), and refuse strings longer than 65535 bytes.

## Record types and fields

Two record types are stored in the pilot packs. Field order in a file follows
first appearance (see above); this table is the schema meaning of each field.
Every field also carries provenance in the fused records (step 3.2.1): in the
pack, a `<field>_src` string column may sit beside a field column (see the
`src` table below).

### `road`

| Field | Type | Unit | Meaning |
| --- | --- | --- | --- |
| `id` | int | OSM way id | Source object id of the road way. |
| `name` | string | — | Road name (`name` tag), empty when unnamed in source data is stored as absent. |
| `highway` | string | — | Road class from the `highway` tag, e.g. `primary`, `residential`. |
| `lanes` | int | lanes | Lane count (`lanes` tag) when present. |
| `oneway` | int | 0/1 | 1 when the way is one-way in the forward direction. |
| `maxspeed` | int | km/h | Speed limit when present in source data. |
| `width_m` | float | metres | Rendered road width derived from class and lanes (procedural, Phase 6). |
| `geom` | string | WGS84 degrees | Polyline as `lon,lat;lon,lat;…` in way order. |

### `building`

| Field | Type | Unit | Meaning |
| --- | --- | --- | --- |
| `id` | int | OSM object id | Source object id of the building way/relation. |
| `name` | string | — | Building name (`name` tag) when present. |
| `height` | float | metres | Building height (`height` tag, or `levels × 3.2 m`, or procedural fallback). |
| `levels` | int | floors | Floor count (`building:levels`) when present. |
| `building` | string | — | Building kind tag, e.g. `yes`, `apartments`, `office`. |
| `geom` | string | WGS84 degrees | Footprint ring as `lon,lat;lon,lat;…` in ring order. |

## `src` provenance tags

Each fused field keeps the source that supplied its value. In packs this is a
sibling string column named `<field>_src` next to `<field>`.

| `src` value | Meaning |
| --- | --- |
| `OSM` | OpenStreetMap (Geofabrik extract, `config/sources.yaml`). |
| `TIGER` | US Census TIGER/Line data. |
| `COUNTY` | County or city open data (Baltimore/DC sources). |
| `DEM` | Elevation model value. |
| `AERIAL` | Sampled from aerial imagery (e.g. roof colour). |
| `PROC` | Procedural fallback generated by seeded rules (Phase 3), never measured. |

## Versioning

`version` changes only when the byte layout changes; `schema_version` changes
when field meanings change. Readers must reject a `version` they do not know.
