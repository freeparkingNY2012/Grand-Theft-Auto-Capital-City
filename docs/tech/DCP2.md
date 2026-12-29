# DCP2 — Downtown City Pack, `schema 2`: the road fields Phase 6 draws from

Step 6.1.1. Decision recorded in `docs/DECISIONS.md` (D-054).

`schema 1` is what the packs on disk are today, and it is still fully described by `DCP1.md`. This document adds **only** what `schema 2` adds. The container, the header keys, the primitive encodings and the record layout rules are **unchanged**: read `DCP1.md` first, this file second.

Status: written in phase 6, step 6.1.1, with no code changed yet. 6.1.2 carries these fields through the writer, both readers and the round-trip test; 6.1.3 fills them from the extract.

## 1. What does not change

- Magic `DCP1`, `version` `1`, header length, zlib body, `body_sha256`, `body_plain_length`. **The container version does not move.** A `schema 2` file is still a `DCP1` file, so a tool that only knows the container keeps reading it, and `tools/parity.sh` keeps comparing the same bytes.
- Every header key in `DCP1.md` §2, with the same meaning. `schema` becomes `2`; that is the only value that changes in the header of an otherwise identical pack.
- The `building` record: byte for byte the same field list as `schema 1`. Phase 7 will want more of it and that will be `schema 3`, not this.
- `record_order`, `record_counts`, column order, `id` delta coding, `str` dictionaries ordered by first appearance, `0` for an unknown number. All `DCP1.md` §3.

## 2. One header change: `src_enum` gains `UNKNOWN`

```
"src_enum": ["OSM","TIGER","COUNTY","DEM","AERIAL","PROC","UNKNOWN"]    (schema 2)
"src_enum": ["OSM","TIGER","COUNTY","DEM","AERIAL","PROC"]              (schema 1, on disk today)
```

`UNKNOWN` (index `6`) means *the source was not asked, or did not say* — it is not a fallback. `PROC` keeps its meaning: a value this compiler derived from the road class because the source had none. The distinction matters because a derived width is a guess we can see in a picture, while a missing one must fall through to the next rule instead of pretending to be data.

`schema 1` files do not carry `UNKNOWN`. A `schema 2` reader that loads one reports `UNKNOWN` for the new fields itself (section 4).

## 3. The road record grows six value columns and six `src` columns

Appended **after** `src_maxspeed`, in this order, so a `schema 1` body is the first twelve columns of a `schema 2` body and nothing existing moves:

| field | kind | unit | `src` tag meaning |
|---|---|---|---|
| `width_mm` | `i` | mm, `0` = unknown | `OSM` from `width`, `PROC` from the class and lane count, else `UNKNOWN` |
| `bridge` | `i` | `0` no/unknown, `1` yes, `2` viaduct | `OSM` from `bridge`, else `UNKNOWN` |
| `tunnel` | `i` | `0` no/unknown, `1` yes, `2` culvert | `OSM` from `tunnel`, else `UNKNOWN` |
| `layer` | `i` | signed OSM `layer`, `0` = the ground level | `OSM` from `layer`, else `UNKNOWN` |
| `surface` | `str` | none; the OSM `surface` value (`asphalt`, `paved`, `gravel`, …), `""` = unknown | `OSM` from `surface`, `PROC` from the class, else `UNKNOWN` |
| `sidewalk` | `i` | `0` unknown, `1` no, `2` both sides, `3` left, `4` right | `OSM` from `sidewalk`/`sidewalk:left`/`sidewalk:right`, `PROC` inside the pilot box, else `UNKNOWN` |
| `src_width` | `e` | — | source of `width_mm` |
| `src_bridge` | `e` | — | source of `bridge` |
| `src_tunnel` | `e` | — | source of `tunnel` |
| `src_layer` | `e` | — | source of `layer` |
| `src_surface` | `e` | — | source of `surface` |
| `src_sidewalk` | `e` | — | source of `sidewalk` |

Rules that come with them:

- **Width is integer millimetres**, like `x_mm` and `y_mm`. No floats anywhere in a pack (`DCP1.md` §3); a `width=12.5 m` tag becomes `12500`. A non-numeric or absurd value (`width=wide`, `width=0`) is dropped and falls through to `PROC`.
- **`bridge`/`tunnel` are presence flags, not geometry.** A bridge deck's height, a tunnel's depth and the portal shapes are the game's business (6.6.1), not the pack's. `layer` is carried because it says which of two roads on the same footprint is on top.
- **`sidewalk` is one integer, not two booleans.** `sidewalk:left`/`sidewalk:right` collapse into `3`/`4` when exactly one side is tagged and `1` when both say no; a road with `sidewalk=both` and `sidewalk:right=no` is `4`. A `PROC` value is only ever `2` (both sides) inside the pilot box for `residential`/`tertiary`/`secondary`, never `3`/`4` — the compiler does not invent a side it was not told.
- **A field the source did not mention keeps `0`/`""` with `src` = `UNKNOWN`.** No record may claim `OSM` for a value OSM did not supply; the existing `src_*` rule (DCP1 §4.1) extends unchanged.

## 4. Compatibility: the one rule both readers implement

| reader | `schema 1` file | `schema 2` file |
|---|---|---|
| `schema 1` reader (today's `game/world/streaming/dcp1_reader.gd`, `tools/pack/dcp1.py`) | reads it | **refuses it** (`schema 2 does not match 1`), as `DCP1.md` §2 already requires |
| `schema 2` reader (6.1.2) | reads it; the twelve new columns are `0`/`""` with `src` = `UNKNOWN` | reads it |

So a `schema 2` reader reads everything a `schema 1` reader reads, and an old reader still reads old packs. That is why the container version stays `1`: the file is well-formed for a `schema 1` reader, it just carries a records version that reader was not taught.

**No pack on disk is rewritten.** `out/packs/pilot/*.dcp` stay `schema 1` until a run recompiles them from source; 6.1.3 recompiles and the parity test then covers both a `schema 1` fixture and a `schema 2` one.

## 5. Size

Per road record, before compression: six `svarint`s (`width_mm` around 10 000 mm is 2 bytes, the four flags 1 byte each, so about 6–7 bytes) plus six `uvarint`s of `src` indices (1 byte each), so about 12–13 bytes. A `surface` `str` column costs one dictionary entry per distinct value (a handful) plus 1 byte per record. Against a record that already spends two `id` `svarint`s on coordinates (5 bytes each before delta compression), this is a small increase. Measured in 6.1.2 (`tools/tests/test_dcp2_roundtrip.py`, 20 primary roads with every new field set): **14.4 bytes per road record** uncompressed, body plain length only. The estimate above was 12–13; the difference is the 4-lane `width_mm` needing three varint bytes.

A `schema 1` file written by the same writer is byte-identical to what the writer produced before this change (`tools/tests/test_dcp2_roundtrip.py::test_schema1_pack_from_disk_shape`), which is what lets old packs stay where they are.

## 6. What is deliberately not in `schema 2`

- Lane-level geometry: turn lanes, lane widths per lane, bike lanes, parking lanes. `lanes` plus `width_mm` is what 6.2.1 draws from; per-lane drawing would need a way to say *which* lane, and OSM's `turn:lanes` is a string grammar that needs its own decision.
- Junction topology. 6.3.1 clusters endpoints inside the game, from the coordinates already in the pack; putting it in the pack would freeze one junction rule on disk.
- Any building change (a `layer`, a roof shape, a `min_height`) — Phase 7, `schema 3`.
- Elevation per road point. Heights come from the `DTM1` tiles (`TERRAIN.md`) and are sampled in the game; a road that also carried heights would have two sources of truth for the same ground.
