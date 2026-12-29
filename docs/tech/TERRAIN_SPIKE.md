# Terrain spike — how Phase 5 terrain gets built

Step 5.1.1 (2026-12-29). Spike notes only: this file compares the two candidate
terrain approaches for the streamed city and ends with a recommendation. It is
not the decision. The decision is step 5.1.3, recorded in `docs/DECISIONS.md`
as the next free D-number superseding D-009, and it must also cite the 5.1.2
prototype numbers.

Everything below was checked on 2026-12-29. Licence and release facts come from
the upstream repository `https://github.com/TokisanGames/Terrain3D` (GitHub API,
read this session). Where a fact could not be checked from this environment it
says so instead of guessing.

## The project context both options must fit

- **Engine: Godot 4.4.1**, downloaded by `tools/get_godot.sh` (`VERSION="4.4.1-stable"`)
  and pinned in CI (`.github/workflows/ci.yml`, step "Download Godot 4.4.1").
  This is a hard constraint, not a preference.
- **Data spine: DCP1 packs** (`docs/tech/DCP1.md`). One pack ≈ 1 km on a side,
  integer millimetre coordinates in EPSG:32618, streamed by the game from
  `out/packs/`. Terrain heights are to ride in the packs (steps 5.3.1–5.3.3),
  compiled from a DEM on a runner — no hand-edited terrain data exists or is
  planned. Source: `config/sources.yaml` (planned `usgs_srtm`, SRTMGL1,
  1 arc-second ≈ 30 m, 1201×1201 big-endian int16 `.hgt`, nodata −32768).
- **Grid:** `tile_m: 128`, `pack_tiles: 8` (`config/region.yaml`) → 1024 m packs,
  8×8 tiles per pack. The pilot box (~4.68 km × 2.00 km, `config/pilot.yaml`)
  is about 5×2 = 10 packs (D-011 correction).
- **Floating origin** (`game/world/streaming/floating_origin.gd`): world is
  EPSG:32618 millimetres (~4.3e9); geometry is placed in metres relative to a
  local origin that snaps to the camera beyond 1 km, int64 end to end, so a
  shift is exact. Meshes sit in origin-relative coordinates and do not need
  rebuilding on a shift.
- **Build pattern:** heavy geometry is built on `WorkerThreadPool` tasks from
  pure maths functions (`road_mesh.gd`, `building_mesh.gd`); the main thread
  only turns the result into a `MeshInstance3D`. Pack heights will ride the
  same path.
- **Renders/previews come from CI** on the exact commit (D-017); this sandbox
  has no Godot and cannot download one (issue #11). "It builds a mesh" cannot
  be proven locally; the 5.1.2 step wires the prototype into `ci.yml` for that
  reason.
- Expected sample spacing: SRTMGL1's ~30 m posting is coarser than the 16 m
  grid the pack terrain plan uses (9×9 heights per 128 m tile → per 65×65 grid
  per pack, ~8192 triangles per pack, ~82k triangles for a full 5×2 pilot).

## Option (a) — Godot chunked `ArrayMesh` heightfields (code we own)

One heightfield `ArrayMesh` per pack, filled from that pack's terrain heights
in the DCP1 pack, built exactly like `road_mesh.gd`: pure array maths on a
worker thread, mesh assembly on the main thread, one `MeshInstance3D` per
pack, coordinates relative to the floating origin. Vertices coloured by height
band and slope (flat-shaded, cheap) per step 5.4.2; normals from the height
gradient; water is a separate sea-level plane (step 5.4.4).

What it costs and what it buys:

- **Dependencies:** none. No new addon, no new binary, no engine bump, no
  change to the CI image. Previews and the `preview-release` workflow keep
  capturing the same scenes.
- **Data model:** identical to the rest of the game — packs are the source of
  truth; heights are compiled from the DEM into the pack (5.3.3), the manifest
  input hash covers the DEM tile digests, and `verify.py` re-checks them.
  Nothing else to keep in sync.
- **Fit with floating origin / streaming:** total. Per-pack chunks load and
  unload with their pack; a 5×2 pilot is 10 meshes, ~42k vertices, nothing for
  the GPU to notice. LOD is unnecessary at this scale and within any
  foreseeable step in Phase 5.
- **Known gaps (deliberate):** no clipmap LOD/geomorphing; collision is ours to
  write (trimesh or manual height sampling against the same arrays the mesh
  builder uses — the data exists, so this is bookkeeping, not research); no
  sculpting tools (data is DEM-derived, so sculpting is out of scope by
  definition); texturing is height-band vertex colours until a Techniques
  decision says otherwise.

Sizing sanity check: 8 tiles × 128 m = 1024 m per pack side; 16 m spacing
(9 samples per tile side) → 65×65 = 4225 vertices and 2×64×64 = 8192 triangles
per pack; 10 packs ≈ 42,250 vertices / ~82k triangles total. Trivially
buildable on worker threads, in O(seconds of total CPU), inside the existing
per-pack load loop.

## Option (b) — the Terrain3D addon (`TokisanGames/Terrain3D`)

What it is (all read this session from the upstream repository):

- **Licence: MIT** (`LICENSE.txt` in the repo; `gh api repos/TokisanGames/Terrain3D`
  reports `spdx_id: MIT`).
- **Written in C++ as a GDExtension addon**; works with official Godot builds;
  callable from GDScript/C#. Description: "A high performance, editable terrain
  system for Godot 4." Actively developed (last push 2026-12-28; 97 open
  issues; ~80k downloads of the v1.0.2 zip).
- **Architecture:** editable *clipmap* terrain (Witcher 3–style geomorphed
  circular LODs) divided into *regions*. Region size 64–2048 m, default 256 m
  (a 1024 m region is legal); each region is a 256×256 height image; up to
  1024 regions (32×32), so up to 32×2048 m = 65,536 m per side. Data since
  v0.9.3 is stored as one `.res` file per region in a data directory
  (`terrain3d_XX-YY.res`), with its own format version, independent of the
  plugin version (current format 1.10).
- **Workflow:** editor-first. Import a heightmap (r16/exr converted from a DEM),
  sculpt or paint in the editor, and the result is stored in the region files,
  which ship with the game. A runtime API exists (`Terrain3DData` — data "can
  be hand edited or manipulated through the API in realtime"), so heights can
  be injected from code, but that is not the documented happy path: the
  heightmap import docs target r16/exr files, and the sample data formats are
  the addon's own control/colour/height textures.
- **Compatibility with our pinned Godot 4.4.1:** the `v1.0.x` line. `v1.0.0`
  (2025-03-30) and `v1.0.1` (2025-06-27) state "Supports Godot 4.4+";
  `v1.0.2-stable` (2026-05-19, latest maintenance release) states "Supports
  Godot 4.4–4.7 (use 1.0.0 for 4.3)" and is the newest release that runs on
  Godot 4.4.x. **`v1.1.0-stable` (2026-10-30) requires Godot 4.5–4.8+ and drops
  Godot 4.4** (release notes, read this session). The `v1.0.2-stable` asset is
  a single 42,312,488-byte zip (Windows/Linux/macOS binaries).
- **DCP1 fit:** none natively. Terrain3D heights live in its per-region `.res`
  storage, not in DCP1 packs. Two ways to make it "work", both fork the spine:
  1. *Build time:* compile the DEM → Terrain3D storage in a tool, commit or
     attach the generated `.res` files, and load them like imported assets.
     Adds a converter, a second on-disk terrain format, and build artifacts
     that are not covered by `verify.py` or the pack manifest. Editing a pack
     means regenerating terrain for that pack outside the pack pipeline.
  2. *Runtime:* push per-region height images into `Terrain3DData` at load
     time from pack heights. Keeps DCP1 as source of truth but turns the addon
     into an unused-feature-rich renderer and still requires choosing
     alignment between DCP1's 128 m tile grid and Terrain3D's region grid
     (legal sizes overlap at 1024 m, but the border conventions differ:
     region borders at multiples of region size vs the pack grid origin at
     `config/region.yaml`'s origin).
- **CI cost:** the preview/test workflow runs headless Godot 4.4.1. The addon
  is a 42 MB native download from the release asset host — the sandbox cannot
  reach that host at all (D-012/D-021/issue #11), and runners would need the
  asset fetched and cached or the binaries committed (binaries in git are out
  of scope for this repo's conventions). D-014 also says new CI workflows need
  a decision; extending existing workflows is allowed but still means a
  platform-specific binary in the capture path.
- **What it is genuinely better at:** 10-level clipmap LOD with geomorphing
  and circular blending, foliage instancing, up to 32 textures with a painted
  control map, holes, wetness, an ocean mesh with shader (v1.1.0), and a
  terrain that streams over tens of kilometres. MIT licence. Active project.

Sizing sanity check for the pilot: the same ~4.7×2 km box on a 1024 m region
grid is 5×2 regions — even the addon would use 10 regions. Everything its LOD
code exists for (65 km worlds, sub-metre density near camera) is unneeded for
a heightfield whose entire pilot domain is ~42k vertices.

## Side by side

| | (a) Chunked ArrayMesh heightfields | (b) Terrain3D (TokisanGames) |
|---|---|---|
| Licence | ours; nothing added | MIT ✓ |
| Godot 4.4.1 | native — same engine, same CI image | v1.0.x only; v1.1.0 requires ≥4.5 (drops 4.4) — version chase on every engine bump |
| New dependencies / binaries | none | 42 MB native GDExtension per platform; asset-host fetch or binaries in git |
| Data source of truth | DCP1 packs (DEM→runner→compile→verify), one spine | import or runtime injection into its own region storage — second spine |
| Alignment | exact by construction (tiles of the pack grid) | region grid (64–2048 m) vs pack grid (128 m) needs reconciling |
| Streaming / floating origin | same per-pack load loop as roads/buildings; origin shift needs no rebuild | designed around one continuous clipmap, camera-centred; per-pack streaming not its model |
| LOD | none (not needed at 42k verts) | 10-level geomorphed clipmap — overkill here |
| Collision | ours to write (arrays already exist) | built in |
| Texturing v1 | height-band vertex colours, flat-shaded (5.4.2) | full paint system (needs art, and editor time) |
| Determinism | byte-deterministic compiles; manifest covers DEM | deterministic only if generation is scripted end-to-end; extra tooling |
| Previews from CI | unchanged workflow | capture path grows the addon download/cache |

## Risks and unknowns (both options)

- SRTM nodata over water (−32768) in the Tidal Basin / Potomac is expected;
  the 5.3.3 compile step plans a recorded `0` fallback with `src` = PROC and a
  printed warning. Option (a) is indifferent to this; option (b) imports
  nodata as −32768 heights unless the converter maps it, so (b) needs the same
  decision plus a converter.
- DEM-derived heights at the pack borders must reproduce the neighbour's
  heights exactly (bilinear at tile edges), or seams appear between pack
  meshes. The 5.2.3 bilinear-across-tile-edges test is designed against this.
- Neither option has been measured yet. The 5.1.2 prototype (option (a) built
  one synthetic chunk in CI) will produce real build-time numbers; if it
  surprises, this spike's conclusion can be revised before 5.1.3.
- The PNG pictures from `shot.sh` cannot be viewed in this sandbox (asset
  host unreachable); height-band visibility (5.4.2) and water-at-edges (5.4.4)
  will be judged from CI pictures or, failing that, logged BLOCKED with the
  CI evidence.

## Recommendation

**Option (a): Godot chunked `ArrayMesh` heightfields, one per pack, built from
DCP1 terrain heights on worker threads, aligned to the 128 m pack tiles.**

Reasons, in order: (1) it is the only option that keeps DCP1 packs as the
single source of terrain truth and reuses the exact worker-thread and
floating-origin machinery already built for roads and buildings; (2) it adds
zero dependencies, zero binaries and zero engine-compatibility risk on the
pinned Godot 4.4.1, whereas Terrain3D already requires the 4.4–4.7 line and
has dropped 4.4 in its current release; (3) the geometry is ~42k vertices —
the addon's clipmap LOD, regions and editor pipeline buy nothing at this
scale; (4) MIT licence removes the licence question but does not change
(1)–(3).

Terrain3D stays the right answer to revisit if the world outgrows ~10–20 km in
side, if continuous LOD/geomorphing becomes a real need, if painted terrain
texture becomes a dedicated asset-pipeline task, or when the project moves to
Godot ≥4.5 anyway (it ships a free ocean mesh from 1.1.0). If that happens,
re-open this spike with the then-current release rather than reusing these
version facts.

**This recommendation is not the decision.** Step 5.1.3 records the decision
(next free D-number, superseding D-009) based on this file and the 5.1.2
prototype numbers, per `backlog/BACKLOG.md`.

Sources read this session (GitHub, read-only API):
`repos/TokisanGames/Terrain3D` (license, default branch, pushed 2026-12-28);
`releases/tags/v1.1.0-stable` (2026-10-30, Godot 4.5–4.8+);
`releases/tags/v1.0.2-stable` (2026-05-19, Godot 4.4–4.7; asset
`Terrain3D_v1.0.2-stable.zip`, 42,312,488 bytes); `releases/tags/v1.0.1-stable`
(2025-06-27, Godot 4.4+); `releases/tags/v1.0.0-stable` (2025-03-30, Godot
4.4+); `doc/docs/introduction.md` (clipmap, regions 64–2048 m, 256×256 height
images, ≤1024 regions, borders at multiples of region size);
`doc/docs/data_format.md` (per-region `.res` since 0.9.3, format v1.10);
`doc/docs/heightmaps.md` (r16/exr import of GIS DEMs).
