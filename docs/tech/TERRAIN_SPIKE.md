# Terrain spike (step 5.1.5)

Question: how does the game build terrain meshes from DTM1 height tiles — our own
chunked heightfields, or the Terrain3D addon? This note compares the options
and ends with a recommendation. The binding decision is step 5.1.7 (a
D-number entry superseding D-009); this spike is its evidence, not the
decision itself. Revised 2026-12-29 for the merged Phase 5 (D-042) and the
DTM1 height tile format (`docs/tech/TERRAIN.md`, steps 5.1.1-5.1.4, all
ticked).

## What we know about our own constraints

- Packs are 1 km cells of 8×8 tiles of 128 m (`config/region.yaml` grid,
  `config/pack_grid.csv`). Streaming loads and unloads whole packs
  (keep-near, 4.2.1), so terrain data must arrive per pack, or the streamer
  stops being the single source of truth for what is near the camera.
- Geometry building already runs on worker threads producing plain arrays,
  with mesh creation and scene insertion on the main thread
  (`game/world/roads/road_mesh.gd`, proven on CI in 4.4.1). A chunked
  heightfield builder is the same shape of code.
- The height format is text-spec'd, deterministic, and test-covered
  (`docs/tech/TERRAIN.md`, DTM1: 512 m tiles, 33×33 int16 samples at 16 m
  posts, row-major south-to-north zlib body, byte-identical writes,
  corruption refused; `tools/tests/test_dtm.py`, 6 tests OK on main). D-042
  settled the storage question: heights live in DTM1 sidecar tiles, not a
  DCP1 column, because DCP1 is a vector schema, terrain streams at 512 m
  while packs stream at ~1 km, and a tile is one zlib grid with one hash.
- CI runs headless Godot downloaded per run (`tools/get_godot.sh`). Every
  extra binary download or editor import step lands in that path.
- Frame budgets are written in `docs/PERFORMANCE.md` (high tier 16.7 ms,
  6,000 draw calls, 8 M triangles; sandbox numbers are a regression signal
  only). Phase 4's sandbox frame numbers varied a lot between CI runs
  (worst frame 39.856 ms on the ticked run, 144.304 ms on a later merged-tree
  run — see `docs/LOG.md` 4.5.1 notes), so terrain cost must be measured by
  counts (vertices, triangles, draw calls) in the 5.1.6 prototype, not by
  vibes.

## Option A — our own chunked heightfields from pack data

One `ArrayMesh` per DTM1 tile (512 m), vertices at the tile's sample
grid, normals from the height gradient, built by a `terrain_mesh.gd` sibling
of `road_mesh.gd`. Heights arrive in the DTM1 tiles (D-042); the tiles stream
beside the packs (40 tiles for the pilot), so terrain can load, unload and
build independently of pack load/unload.

Strengths:
- Streaming model unchanged in shape: per-tile terrain arrives and unloads
  on the keep-near cadence like packs; the DTM1 grid is fixed and small
  (40 tiles), so residency is simple.
- No new dependency, no binary addon in CI, no import step. Deterministic
  from the same inputs as every other pack field; `src` tags survive.
- The worker-thread pattern is already proven on CI (4.4.1, 4.4.2).

Costs and risks:
- Seams between chunks: neighbouring packs sample the same DEM, so corner
  heights agree, but crack lines can still show at grazing angles. Mitigations
  are known (shared edge samples, skirt vertices) and are our work to write.
- No built-in LOD/clipmap: at 128 m tiles with, say, 16 m posts a pack is
  65×65 samples ≈ 8k triangles per pack — cheap against the budget, but far
  terrain will be full-resolution until a later phase adds LOD (phase 14
  territory in TECHNIQUES.md).
- Triplanar material blending (TECHNIQUES.md, phase 5 proof) is our own
  shader either way; 5.4.2 deliberately scopes v1 to height/slope colour.

## Option B — the Terrain3D addon

Checked this session by cloning `github.com/TokisanGames/Terrain3D`
(shallow, HEAD `2d1bf62`):

- Licence: MIT (`LICENSE.txt` in the clone). Usable under our ASSETS.md rule
  with a row added before first use.
- Form: C++ GDExtension addon for Godot 4, works with official builds,
  accessible from GDScript (README features list).
- Scale: regions from 64×64 m up to 65.5×65.5 km, non-contiguous allowed;
  up to 10 mesh LOD levels; heightmap import from many external tools.
- Releases exist as tags (v1.0.2-stable, v1.1.0-stable seen via
  `git ls-remote --tags` this session).

Strengths:
- Mature terrain: LOD, foliage instancing, texture painting, editor
  sculpting. Far more than phase 5 needs.

Costs and risks:
- Its data lives in addon resources, not in our packs. Feeding it per-pack
  streamed heights at runtime (instead of editor-baked resources committed
  to git, which our rules exclude for generated data) is **unverified**:
  the clone was inspected for licence/README/tags only, not run. Runtime
  height-setting APIs exist in Terrain3D's GDScript surface in recent
  versions (unverified here), but fitting them to pack-by-pack load/unload
  is the spike's open risk, not a solved path.
- A GDExtension binary per platform enters CI: download, pinning to a
  release compatible with our pinned Godot 4.4.1 (which release targets
  4.4.x is **unverified** here), and headless editor/import behaviour in
  the sandbox runner are all new failure modes.
- Editor-centric workflow (sculpting, painting) does not match our
  data-pipeline-first model, where the DEM — not a hand-edited resource —
  is the source of truth.

## Option C — sidecar height tiles feeding Option A builders

Landed as the decided storage anyway: D-042 (2026-12-29) put heights in
DTM1 sidecar tiles (512 m, 16 m posts; `tools/terrain/dtm.py`,
`config/terrain_grid.csv`, 6 round-trip tests on main) rather than a DCP1
column. That is a *storage* variant of Option A, not a third builder: the
mesh code is the same, only the file the heights arrive in differs. Step
5.3.1 compiles the DEM into these tiles; it does not re-litigate storage.

## Recommendation

**Option A first** (own chunked heightfields from DTM1 tiles, storage
decided by D-042), which is also the lean already recorded in D-009.
Reasons: it fits the proven streaming and worker-thread patterns,
keeps terrain deterministic from the same DTM1 bytes the round-trip test
covers, and adds no binary dependency to CI. The 5.1.6 prototype must
publish vertex/triangle/draw-call counts so the choice is re-openable
with numbers.

**Revisit Terrain3D if** the prototype or 5.4.x shows seam artefacts we
cannot close cheaply, triangle/draw-call counts threaten the
`docs/PERFORMANCE.md` budgets, or a later phase needs editor sculpting.
Before any adoption: verify a pinned release runs on Godot 4.4.1 in CI and
that runtime height loading from pack data works without committed binary
resources; add the `docs/ASSETS.md` row first.

## Not verified

- Terrain3D runtime APIs, release-to-Godot-version compatibility, and
  headless import behaviour (clone inspected only; nothing was run).
- Seam visibility and frame cost of Option A (that is 5.1.6's job).
- Which DEM resolution the heights should carry (5.2's source decision
  interacts: SRTM 30 m posts vs 16 m DTM1 posts — 5.2/5.3 may need to
  resample).
