# Architecture

## The pipeline in one paragraph
Public data is downloaded and clipped to the region, then reprojected to UTM 18N and cleaned. The cleaned records are fused (priority rules decide which source wins for each field, and every field keeps its source tag). The fused records are written into 1 km tile packs in our own binary format, DCP1. The game streams packs around the camera and builds meshes from the records on background threads. Anything the data does not say is filled by seeded procedural rules.

## Layers
```
Sources (OSM, Census TIGER, county/city open data, elevation, aerial imagery)
  -> tools/data/        download, clip, checksum, record in config/sources.yaml
  -> data/clean/        EPSG:32618, metres, normalised tags
  -> tools/fuse/        priority rules (config/fusion.yaml), src tag on every field
  -> tools/pack/        DCP1 writer, manifest, deterministic output
  -> out/packs/         streamed by the game, git-ignored
  -> game/world/        streaming, meshes, roads, buildings, terrain
  -> game/render/       shaders, environment, quality tiers (planned, not yet created)
  -> game/play/         vehicles, traffic, UI, audio (planned, later phases, not yet created)
```

## Folders
| Path | Owner area | Notes |
|---|---|---|
| `game/world/streaming/` | world | pack index, loader, keep-near, floating origin |
| `game/world/` | world | roads, buildings, terrain, vegetation |
| `game/render/` | render (planned, not yet created) | shaders, environment, quality tiers |
| `game/play/` | gameplay (planned, not yet created) | vehicles, traffic, UI, audio |
| `tools/data/`, `tools/fuse/`, `tools/pack/` | data pipeline | Python 3.12, stdlib + pinned libs |
| `tools/*.sh` | tooling | doctor, screenshot, bench, release helpers |
| `config/` | all | region, sources, fusion, quality tiers |

## Coordinates
- Data and pipeline: EPSG:32618, metres.
- Game: metres, origin shifted near the player (floating origin).
- Tile: 128 m. Pack: 8×8 tiles (1 km). Pack ids come from the pack grid, `config/pack_grid.csv` (created in phase 2).

## Pack format DCP1 (summary; full spec in phase 2)
- Header: magic `DCP1`, version, pack id, bounds, schema version, and a sha256 of the body.
- Body: columnar arrays per record type (roads, buildings, water, trees), delta-coded integers, zlib compressed.
- Each field carries `src` (OSM, TIGER, COUNTY, DEM, AERIAL, PROC) so provenance survives into the game.
- Deterministic: same inputs and seed give byte-identical packs.
