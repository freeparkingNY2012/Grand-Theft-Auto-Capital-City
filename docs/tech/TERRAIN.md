# Terrain spike (step 5.1.1)

Question, from `docs/TECHNIQUES.md`: in Phase 5, does the terrain come from
Godot's own chunked mesh or from the Terrain3D addon? The decision is
recorded in `docs/DECISIONS.md` (step 5.1.2). This file is the evidence.

## What Phase 5 needs

- One heightfield per pilot pack, carried in DCP1 (step 5.3.1 bumps the
  schema), heights from a DEM clipped to the pilot box (step 5.2).
- A mesh per pack near the camera, built off the main thread and added on
  the main thread, like `road_mesh.gd` and `building_mesh.gd` already do.
- Positions in the floating-origin frame (`floating_origin.gd`): nodes are
  moved by the origin delta, everything else stays put.
- One blended ground material (grass, dirt, rock, asphalt by height and
  slope, triplanar where the renderer supports it — `docs/TECHNIQUES.md`).
- Headless checks: the sandbox has no Godot and cannot download one
  (`release-assets.githubusercontent.com` fails TLS, issue #3); Godot
  Checks run on CI runners and are read back as text (D-039). Any terrain
  route has to survive that workflow.

## Option A — Godot chunked mesh (built in)

A heightfield grid per pack becomes an `ArrayMesh` triangle strip:
vertices from the grid heights, one normal per vertex, indices between
neighbouring grid points. The builder is a sibling of `road_mesh.gd`:
grid data in, mesh data built on a `WorkerThreadPool` task, node added on
the main thread.

- Fit with packs: exact. The pack already is a 1 km cell with a bounds
  rectangle; the grid fills that rectangle. Streaming, keep-near and the
  floating origin treat the terrain node like every other pack node.
- No new dependency: no binary to fetch, pin or vendor. The repo rule is
  no big files in git, and a GDExtension `.so`/`.dll` per platform is
  exactly that.
- Testable the same way as roads and buildings: synthetic grid in,
  `PASS` line and PNG out, on CI.
- Cost: LOD, texture blending and detiling are ours to write when a later
  phase needs them. Phase 5 needs none beyond the blended material.

## Option B — Terrain3D addon

Terrain3D (TokisanGames/Terrain3D, read this session) is an editable
terrain system for Godot 4 written in C++ as a GDExtension addon, MIT
licence. Its README lists: regions from 64x64 m up to 65.5x65.5 km,
non-contiguous and variable sized; up to 32 textures; up to 10 mesh LOD
levels; foliage instancing; sculpting, holes and texture painting;
heightmap import from external tools.

- Fit with packs: workable but indirect. Terrain3D keeps its own region
  data and settings; our per-pack DEM grids would be imported into its
  regions through its API, and pack streaming would load/unload its
  regions instead of our nodes. The sculpting/painting surface is built
  for hand-authored terrain; Phase 5 terrain is data, not authored.
- Binary dependency: a GDExtension build for each platform must be
  downloaded or compiled, pinned to a Godot 4.4.x-compatible release, and
  kept working in CI. The sandbox cannot fetch release assets at all
  (issue #3), so every local check would depend on CI downloading and
  loading the right binary first.
- Floating origin: Terrain3D regions are nodes, so the delta move applies,
  but its LOD and internal handling assume its own transforms; that
  combination is untested here and would need its own proof step.
- Strengths we do not need in Phase 5: editing, painting, foliage
  instancing. Vegetation is Phase 8; if instancing LODs become the
  bottleneck then, Terrain3D is the candidate to re-spike.

## Comparison

| | Chunked mesh (built in) | Terrain3D addon |
|---|---|---|
| Pack fit | Grid per pack, same builder pattern as roads/buildings | Own regions; grids imported through its API |
| Floating origin | Node moved by the existing delta code | Node move plus untested addon behaviour |
| Dependency | None | C++ GDExtension binary per platform, version-pinned |
| CI/headless | Same shot.sh path as Phase 4 | Needs the addon binary fetched and loaded on the runner |
| Licence | Godot engine licence (already in use) | MIT (its README) |
| Editing/painting | None (not needed: terrain is data) | Full editor tooling (unused in Phase 5) |
| LOD/instancing | Written when measured (Phase 14 bench) | Built in (foliage is Phase 8) |

## Recommendation

Build the terrain as Godot chunked meshes first (Option A), accepting
D-009. It matches the proven road/building builder pattern, needs no
binary dependency the sandbox or CI cannot fetch, and keeps pack
streaming and the floating origin on one code path. Revisit Terrain3D
only on measured evidence: if the Phase 14 bench shows chunk rebuild or
draw cost is the problem, or Phase 8 vegetation needs its instancing,
spike it again with those numbers in hand.
