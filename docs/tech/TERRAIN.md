# TERRAIN — the height tile format (DTM1)

The ground under the city is stored in square height tiles. One tile is one file: a small header and a compressed grid of heights. The Python tools and the Godot mesh builder both read it; nothing else is needed to put ground under the packs.

This document is the contract, the same way `docs/tech/DCP1.md` is the contract for packs. Changing it means bumping the version number in the header and adding a line to `docs/DECISIONS.md`.

Status: written for Phase 5, step 5.1.1.

## 1. What one tile covers

- **Tile size on the ground: 512 m.** The pilot box is 4.68 km × 1.99 km, so it is 10 tiles across and 4 tiles up (40 tiles); the grid is written by `tools/terrain/grid.py` to `config/terrain_grid.csv`.
- **Post spacing: 16 m.** A 512 m tile therefore holds 32 intervals per side, and **33 × 33 = 1089 samples**, edges included, so neighbouring tiles share their edge posts and no gap opens between them.
- A tile whose cell is smaller than 512 m because the box does not divide evenly (the pilot's cells are 468 m × 497.5 m) keeps the same 33 × 33 sample count; the header's `post_m` says what the real spacing is, and readers must use `post_m`, not assume 16.
- Heights are in **decimetres** (`int16`): −32768 dm to 32767 dm, i.e. −3.2 km to +3.2 km, which covers the region with room to spare. One decimetre is finer than any elevation source in the region.
- **Water is not in the height tile.** A tile says what the ground is at each post; where water covers the ground, that is the water layer's business (5.4). Heights under water are kept as the source reports them.

## 2. File layout

```
offset 0    4 bytes    magic, ASCII "DTM1"
offset 4    2 bytes    version, uint16 little-endian (1 today)
offset 6    4 bytes    header_length, uint32 little-endian
offset 10   header_length bytes   header, UTF-8 JSON object (no BOM, no trailing newline)
offset 10+header_length           body, zlib (RFC 1950) stream, deflate level 9
```

- Every integer in the file is little-endian.
- The header is written with `json.dumps(..., sort_keys=True, separators=(",", ":"))`, so two runs on the same samples give identical bytes.
- The body's length is `filesize - 10 - header_length`; it must equal the header's `body_length`, and the reader refuses the file if it does not.
- The body is the zlib stream of `columns * rows` little-endian `int16` samples, **row-major, south to north**: sample `(col, row)` is at index `row * columns + col`, row 0 is the southern edge, col 0 the western edge.

## 3. Header JSON

| key | type | meaning |
|---|---|---|
| `format` | string | always `"DTM1"` |
| `version` | int | container version, `1` |
| `schema` | int | sample schema, `1`; a change to the sample layout bumps this |
| `tile_id` | string | from `config/terrain_grid.csv`, e.g. `T_3_1` |
| `bounds_wgs84` | object | `west`, `east`, `south`, `north` in degrees (EPSG:4326), the cell from the grid |
| `bounds_mm` | object | `west`, `east`, `south`, `north` in EPSG:32618 millimetres, the same cell, for the mesh builder |
| `crs_data` | string | `"EPSG:4326"` |
| `crs_local` | string | `"EPSG:32618"` |
| `columns` | int | samples across, 33 for a 512 m tile |
| `rows` | int | samples up, 33 for a 512 m tile |
| `post_m` | number | real post spacing in metres for this tile (16.0 for a 512 m tile, 14.625 for a 468 m cell) |
| `sample_type` | string | `"int16"` |
| `unit` | string | `"dm"` |
| `nodata` | int | value meaning "no data", `-32768` |
| `source` | string | where the heights came from: a `config/sources.yaml` key such as `usgs_dem`, or `"PROC"` for a generated fixture |
| `body_length` | int | body bytes after compression |
| `body_plain_length` | int | body bytes before compression (`columns * rows * 2`) |
| `body_sha256` | string | lowercase hex sha256 of the compressed body |

A reader that meets another `version` or `schema` refuses the file rather than guessing. Extra keys are allowed and ignored.

## 4. Determinism

Same samples and same tile id must give byte-identical files. That needs the header rule above, `zlib.compress(body, 9)`, and no floats inside the body. `post_m` is the only fractional number in the file; it is written by `json.dumps` from a Python float computed once, so it is stable for a given grid row.

## 5. In-memory shape

- Python (`tools/terrain/dtm.py`): `read_tile(path)` returns `{"header": dict, "samples": [[int, ...], ...]}` with `samples[row][col]`, row 0 south. `write_tile(path, tile_id, samples, bounds_wgs84, bounds_mm, post_m, source)` takes the same shape and returns the header it wrote.
- GDScript: the same header and the same `samples[row][col]` order. Heights become vertex `y` in metres (`sample / 10.0`); `x` and `z` come from `bounds_mm` and `post_m`, so the tile can be placed without its neighbours. Where it lives today: the DTM1 reader and the tile-mesh builder are in `game/scripts/tests/terrain_test.gd` — step 5.3.2's Check builds one tile mesh from a DTM1 fixture there and prints `PASS: TERRAIN TILES` (CI run 52613884261 on `76a0f77`, 1089 vertices / 2048 triangles). 5.3.2's Do list named a runtime file `game/world/terrain/terrain_mesh.gd`; **that file does not exist on `main`**, so the tile builder is still test-side and step 5.3.4 owns moving it under `PilotStreamed`.

## 6. What this format does not do

- No normals, colours, textures or water: the tile is heights only.
- No variable resolution pyramid yet. If the full region needs one, it becomes a `schema` change with its own decision.
- No per-sample source tag. A tile has one `source`; height fusion from several sources (5.2) keeps the finest available and records which one in the header.
