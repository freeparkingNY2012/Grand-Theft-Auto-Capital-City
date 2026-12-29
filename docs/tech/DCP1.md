# DCP1 — pack format

DCP1 is the binary pack format the game streams around the camera. One file holds
one 1 km pack: the roads and buildings (and later water, trees, terrain) that fall
inside that pack's bounds. The format is small, versioned, deterministic, and
readable from both Python (the offline compiler) and Godot (the runtime reader).

This document is the specification. `tools/pack/dcp1.py` (Python) and
`game/world/streaming/dcp1_reader.gd` (Godot) implement it. The two readers must
agree byte-for-byte on the records and on the `body_sha256` (step 2.6.1).

## Design goals

- **Small.** Columnar, delta-coded integers, then one zlib pass over the whole body.
- **Versioned.** A version number and a schema version sit in the header so old
  packs can be detected and recompiled.
- **Self-describing.** The JSON header carries the pack id, bounds, per-type
  record counts, and the sha256 of the uncompressed body, so a reader can validate
  a pack without knowing the compiler that made it.
- **Deterministic.** Same inputs and same seed produce byte-identical packs. Integer
  fields use a fixed, canonical encoding and the string table is sorted, so there is
  no map-ordering drift (step 2.4.2).
- **Provenance survives.** Every data field carries a `src` tag
  (`OSM`, `TIGER`, `COUNTY`, `DEM`, `AERIAL`, `PROC`) so the game and the data
  report can tell real data from seeded procedural fills.

## File layout

The file is, in order:

```
+-------------+-----------------------------------------------------------+
| offset      | field                                                     |
+-------------+-----------------------------------------------------------+
| 0           | magic: 4 bytes ASCII "DCP1" (0x44 0x43 0x50 0x31)        |
| 4           | version: uint32, little-endian, currently 1               |
| 8           | header_len: uint32, little-endian, byte length of the     |
|             |   JSON header that immediately follows                     |
| 12          | header: header_len bytes of UTF-8 JSON (see below)        |
| 12+hl       | body: zlib-compressed bytes of the columnar body           |
|             |   (the sha256 of the *uncompressed* body is header.body_sha256) |
+-------------+-----------------------------------------------------------+
```

Notes:

- All multi-byte integers are **little-endian**.
- The header length is stored so a future version can grow the header without
  breaking readers that only parse the fixed 12-byte prefix.
- The body is the zlib stream of the uncompressed columnar body; its sha256 is
  recorded in `header.body_sha256` so tampering or a bad write is caught.

## Header (JSON)

The header is UTF-8 JSON (no trailing newline required). Keys:

| key              | type    | meaning                                                        |
|------------------|---------|----------------------------------------------------------------|
| `pack_id`        | string  | Pack identifier, e.g. `"P_0_0"` (from `config/pack_grid.csv`). |
| `bounds`         | object  | `{ "west", "south", "east", "north" }` in metres (EPSG:32618). |
| `schema_version` | int     | Schema of the body columns; bumped when the column set changes. |
| `counts`         | object  | Per record type: `{ "road": N, "building": M, ... }`.         |
| `body_sha256`    | string  | Hex sha256 of the **uncompressed** body bytes.                 |

Example:

```json
{
  "pack_id": "P_0_0",
  "bounds": { "west": 380000.0, "south": 430000.0, "east": 381000.0, "north": 431000.0 },
  "schema_version": 1,
  "counts": { "road": 42, "building": 310 },
  "body_sha256": "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
}
```

The header is produced with `json.dumps(obj, separators=(",", ":"), sort_keys=True)`
so that identical packs produce identical header bytes (determinism).

## Body (columnar, delta-coded, zlib)

The uncompressed body is a sequence of **record-type sections** in a fixed order:
`road`, then `building`. (Later phases append `water`, `tree`, `terrain` in that
order; a reader must skip section types it does not understand, keyed by the
section's type tag.)

Each record-type section is itself columnar:

```
section := type_tag (varint) | n (varint) | column_0 | column_1 | ... | column_k
```

- `type_tag`: a small int naming the record type (1=road, 2=building, 3=water, ...).
- `n`: the number of records of this type (must equal `counts[<type>]`).
- Each `column_i` is the values of field `i` for all `n` records, stored as a
  sequence of signed LEB128 varints.

### Delta coding

Within a column, the **first** value is stored absolute; each following value is
stored as the **delta** from the previous value:

```
encoded[0]   = value[0]
encoded[i]   = value[i] - value[i-1]      for i > 0
```

All values are integers before coding. Delta coding makes the common case
(coordinates that change by small, similar steps along a road) compress well under
zlib. Columns are stored in the fixed field order given in the **Field table**
section below; the order is part of the schema and must not change without bumping
`schema_version`.

### Turning non-integer fields into integers

- **Coordinates (metres, EPSG:32618):** scaled by `COORD_SCALE = 1000`
  (millimetre precision) and stored as `int64` varints:
  `stored = round(metres * 1000)`.
- **Strings** (`name`, `src`-label, etc.): interned into one shared **string
  table** for the whole pack. Each string occurrence is stored as the `int32`
  index into that table. The string table itself is appended at the **end of the
  uncompressed body** as UTF-8 entries separated by a single NUL byte (`0x00`),
  with the table stored in **sorted order** so identical string sets always yield
  identical indices (determinism). A missing string is index `-1`.
- **Enums / small flags** (`road class`, `oneway`, `src` provenance code,
  `lanes`, `maxspeed`, `building:levels`): stored as small ints.

### Provenance (`src`)

Every data field that can come from more than one source carries a parallel
`<field>_src` column of `int8` provenance codes:

| code | meaning     |
|------|-------------|
| 0    | `OSM`       |
| 1    | `TIGER`     |
| 2    | `COUNTY`    |
| 3    | `DEM`       |
| 4    | `AERIAL`    |
| 5    | `PROC`      |

For example a `building` height column is paired with a `height_src` column, so a
value filled by the procedural rule (code 5) is distinguishable from a measured
one. The exact field-to-`src` pairing is listed in the field table below.

## Field table

Each record type is a fixed ordered list of fields, stored as columns in the
order listed here. The order is part of the schema: changing it requires bumping
`schema_version`. The `type` is the pre-delta integer type; coordinate columns
are `int64` holding `round(metres * COORD_SCALE)` (millimetres, `COORD_SCALE =
1000`). The `src` column names the parallel `<field>_src` column (codes from the
table above) and the source code that normally fills it; `—` means the field is
structural and has no provenance column.

A field with a **variable-length geometry per record** (a road's polyline, a
building's footprint ring) is flattened across the whole pack in record order:
the `point_count` column holds one entry per record, and the `x` and `y` columns
hold `sum(point_count)` entries, delta-coded over the whole flattened sequence.

### `road` (type_tag = 1)

| # | field | type | unit | src |
|---|-------|------|------|-----|
| 0 | `id` | int64 | — | — (pack-local id assigned by the writer) |
| 1 | `class` | uint8 enum | — | `class_src`: 0 OSM; 5 PROC if seeded |
| 2 | `name` | int32 string index | — | `name_src`: 0 OSM; -1 when unnamed |
| 3 | `oneway` | uint8 flag (0/1) | — | `oneway_src`: 0 OSM; 5 PROC if seeded |
| 4 | `lanes` | uint8 | count | `lanes_src`: 0 OSM; 5 PROC if seeded |
| 5 | `maxspeed` | uint16 | km/h | `maxspeed_src`: 0 OSM; 5 PROC if seeded |
| 6 | `layer` | int8 | — | `layer_src`: 0 OSM; 5 PROC if seeded |
| 7 | `point_count` | varint | count | — |
| 8 | `x` | int64 (flattened, delta) | metres x 1000 | `geom_src`: 0 OSM; 1 TIGER |
| 9 | `y` | int64 (flattened, delta) | metres x 1000 | `geom_src`: 0 OSM; 1 TIGER |

`road.class` enum: 0 unknown, 1 motorway, 2 trunk, 3 primary, 4 secondary,
5 tertiary, 6 residential, 7 service, 8 path, 9 rail.

### `building` (type_tag = 2)

| # | field | type | unit | src |
|---|-------|------|------|-----|
| 0 | `id` | int64 | — | — (pack-local id assigned by the writer) |
| 1 | `name` | int32 string index | — | `name_src`: 0 OSM; -1 when unnamed |
| 2 | `height` | uint16 | metres x 10 (decimetres) | `height_src`: 0 OSM (`height`/`building:levels`); 5 PROC seeded fill |
| 3 | `levels` | uint8 | count | `levels_src`: 0 OSM; 5 PROC seeded fill |
| 4 | `point_count` | varint | count | — |
| 5 | `x` | int64 (flattened, delta) | metres x 1000 | `geom_src`: 2 COUNTY; 0 OSM; 4 AERIAL |
| 6 | `y` | int64 (flattened, delta) | metres x 1000 | `geom_src`: 2 COUNTY; 0 OSM; 4 AERIAL |

`building` footprints are closed rings stored without repeating the first point;
`point_count` is therefore the ring vertex count (at least 3). `height` is stored
in decimetres so a 12.5 m building is `125`, which keeps the column integral.

### Provenance pairing at a glance

| record type | field | parallel column | normal source | fallback |
|-------------|-------|-----------------|---------------|----------|
| `road` | `class` | `class_src` | 0 OSM | 5 PROC |
| `road` | `name` | `name_src` | 0 OSM | -1 unnamed |
| `road` | `oneway` | `oneway_src` | 0 OSM | 5 PROC |
| `road` | `lanes` | `lanes_src` | 0 OSM | 5 PROC |
| `road` | `maxspeed` | `maxspeed_src` | 0 OSM | 5 PROC |
| `road` | `layer` | `layer_src` | 0 OSM | 5 PROC |
| `road` | `x`,`y` | `geom_src` | 0 OSM | 1 TIGER |
| `building` | `name` | `name_src` | 0 OSM | -1 unnamed |
| `building` | `height` | `height_src` | 0 OSM | 5 PROC |
| `building` | `levels` | `levels_src` | 0 OSM | 5 PROC |
| `building` | `x`,`y` | `geom_src` | 2 COUNTY | 0 OSM, 4 AERIAL |

## Whole-body compression

After all sections and the string table are written as the uncompressed body, the
body is compressed with **zlib at a fixed `compresslevel=9`** and the result is
appended after the header. The fixed level keeps packs byte-identical across runs
on the same zlib build. (Cross-build byte-identity is not required for correctness;
the `body_sha256` guards integrity regardless.)

## Determinism contract

To satisfy "same inputs and seed give byte-identical packs":

1. Header JSON is dumped with sorted keys and no whitespace (`json.dumps(obj,
   separators=(",", ":"), sort_keys=True)`).
2. Section order, column order, and field order are fixed by this spec and the
   field table; they are never derived from dict iteration order.
3. The string table is sorted before indexing, so strings map to stable indices.
4. Coordinate scaling is fixed (`COORD_SCALE = 1000`) and rounding is
   deterministic (`round()`).
5. The zlib level is fixed at 9.
6. The `src` code for procedurally filled fields is derived from the pack id seed
   (step 3.3.1), never from time or randomness.

## Reader contract

A reader (Python or Godot) MUST:

- Reject any file whose first 4 bytes are not `DCP1`.
- Reject any file whose `version` is not 1 (until a newer reader exists).
- Decompress the body, recompute its sha256, and reject the pack if it does not
  equal `header.body_sha256`.
- Read sections in order, skip type tags it does not recognise, and rebuild each
  record by reversing the delta coding column by column.
- Resolve string indices against the trailing string table.

## What is NOT in DCP1

- No geometry clipping: a road that crosses a pack boundary keeps its full
  polyline; clipping to the pack rectangle happens at mesh-build time in the game
  (see `game/world/`). The pilot extract already keeps features by bounding-box
  membership, not clipping.
- No textures or meshes: DCP1 carries data, not render assets. Real roof tones
  and facade detail come later (phase 7) from the `src: AERIAL` / procedural rules.
- No real-world elevation yet: `DEM` columns arrive in a later phase; the terrain
  section is reserved but not required for the Phase 2 gate.
