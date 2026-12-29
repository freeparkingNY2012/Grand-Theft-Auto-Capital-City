# DCP1 pack format (schema version 1)

One pack file holds the records for one 1 km pack cell (see
`config/pack_grid.csv`, step 2.2.1): roads and buildings from `data/fused/`
(step 3.2.1), with a provenance (`src`) string on every record. Writers and
readers: Python `tools/pack/dcp1.py` (steps 2.3.1, 2.4.1) and Godot
`game/world/streaming/dcp1_reader.gd` (step 2.5.1). Both must produce and
accept byte-identical files for the same records — step 2.6.1 checks that
the Python and Godot readers agree.

## File layout

```text
offset  size  contents
0       4     magic: the ASCII bytes  D C P 1
4       4     header length in bytes, uint32 little-endian
8       N     header: UTF-8 JSON object (see below)
8+N     M     body: zlib-compressed column payloads (see below)
```

## Header

A JSON object with these keys:

| Key | Meaning |
|---|---|
| `magic` | always `"DCP1"` |
| `version` | pack format version; `1` for this document |
| `schema_version` | record schema version; `1` for this document |
| `pack_id` | pack cell id, e.g. `"P_0_0"` (step 2.2.1) |
| `bounds` | `{"west": …, "south": …, "east": …, "north": …}` in WGS84 degrees, or `null` |
| `record_counts` | object mapping record type to count, e.g. `{"road": 12, "building": 30}` |
| `columns` | ordered list of column descriptors (see "Body"); the body stores columns in exactly this order |
| `body_sha256` | hex sha256 of the **uncompressed** body bytes |
| `body_raw_len` | length of the uncompressed body in bytes |
| `body_len` | length of the compressed body that follows the header, in bytes |

Writers emit the header JSON with sorted keys and compact separators so the
same records give byte-identical files. Readers must not depend on key
order.

## Body

The uncompressed body is the concatenation of one payload per column in
`columns` order. The whole body is then compressed with zlib (RFC 1950,
level 6 in the Python writer; the format only requires that the reader can
inflate it) and stored after the header. `body_sha256` lets a reader detect
corruption: inflate, hash, compare.

Each column descriptor names the record type it belongs to and how its
values are encoded:

| Key | Meaning |
|---|---|
| `record_type` | `"road"` or `"building"` |
| `name` | field name (step 2.1.2) |
| `kind` | encoding: `"int64-delta"`, `"float64"` or `"utf8"` |
| `unit` | unit of the field, or `""` where not applicable |

Value encodings, in record order within the record type:

- **`int64-delta`** — integers, delta-coded: the first value is stored as a
  signed 64-bit little-endian integer; each later value is stored as the
  signed 64-bit little-endian difference from the previous value. Readers
  reconstruct by cumulative sum.
- **`float64`** — IEEE 754 double, little-endian.
- **`utf8`** — uint32 little-endian byte length followed by that many UTF-8
  bytes.

A column holds exactly `record_counts[record_type]` values. Readers check
the magic, the header fields, the inflated length against `body_raw_len`,
and the sha256 against `body_sha256`, and fail loudly on any mismatch
instead of returning partial records.

## Determinism

Same input records, same pack id and bounds → byte-identical file: fixed
column order, fixed zlib level, sorted header keys, no timestamps anywhere
in the file. Step 2.4.2 tests this.

## Fields (schema version 1)

Record types stored in a pack: `road` and `building`. Every record carries
every field of its type; missing source values are filled by the fusion
step (phase 3) before packing, never left null in a pack.

`src` is the provenance tag of the record's fields as fused (phase 3,
`config/fusion.yaml`): which source won for the record's fields. Values:
`OSM`, `TIGER`, `COUNTY`, `CITY`, `DEM`, `AERIAL`, or `PROC` when the value
was filled procedurally because no source had it. Schema v1 stores one
`src` string per record; per-field provenance inside a fused record lives
in `data/fused/` (prior to packing), and the pack keeps the record-level
tag the game colours by (step 3.5.1).

### `road`

| Name | Kind | Unit | Meaning |
|---|---|---|---|
| `id` | int64-delta | — | stable integer id within the pack |
| `name` | utf8 | — | road name, `""` when unnamed |
| `highway` | utf8 | — | OSM highway class, e.g. `motorway`, `primary`, `residential` |
| `lanes` | int64-delta | lanes | number of lanes, `0` when unknown before fusion |
| `oneway` | int64-delta | — | `1` one-way, `0` two-way |
| `maxspeed_kmh` | float64 | km/h | speed limit, `0` when unknown before fusion |
| `length_m` | float64 | m | polyline length inside the pack |
| `node_offsets` | int64-delta | nodes | `count+1` cumulative node-start indexes into `node_lons`/`node_lats` (first entry 0, last entry total nodes) |
| `node_lons` | float64 | degrees | flat longitude of every road node, in record order |
| `node_lats` | float64 | degrees | flat latitude of every road node, in record order |
| `src` | utf8 | — | provenance tag (see above) |

### `building`

| Name | Kind | Unit | Meaning |
|---|---|---|---|
| `id` | int64-delta | — | stable integer id within the pack |
| `name` | utf8 | — | building name, `""` when unnamed |
| `height_m` | float64 | m | height above ground |
| `levels` | int64-delta | storeys | number of floors, `0` when unknown |
| `area_m2` | float64 | m² | footprint area |
| `ring_offsets` | int64-delta | points | `count+1` cumulative point-start indexes into `ring_lons`/`ring_lats` (first entry 0, last entry total points) |
| `ring_lons` | float64 | degrees | flat longitude of every footprint-ring point, in record order |
| `ring_lats` | float64 | degrees | flat latitude of every footprint-ring point, in record order |
| `src` | utf8 | — | provenance tag (see above) |

Variable-length geometry uses the offsets columns: `node_lons` holds every
road's node longitudes concatenated, and `node_offsets[i]`/`[i+1]` delimit
road `i`. Building rings work the same way with `ring_offsets`. A column
whose values are flat concatenations (`node_lons`, `ring_lats`, …) has a
value count equal to the last offset, not to `record_counts[record_type]`;
the header's column list is the only place this is spelled out, per column.
