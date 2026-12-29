# Terrain spike (step 5.1.1)

Question: how is the ground under the streamed city built: (a) Godot's own chunked `ArrayMesh` heightfields, or (b) the Terrain3D addon?

Written by the agent (session 08053fc1) from the project's own rules and from Terrain3D's public project page and release notes read this session. Nothing here has been run in the sandbox: there is no Godot binary (`tools/bin/godot` is absent, D-017), so the numbers in 5.1.2 come from CI only.

## Fixed constraints (from the repo, not from this spike)

- The project pins **Godot 4.4.1** (`tools/get_godot.sh`, CI "Download Godot 4.4.1").
- Pack data is streamed: 1 km packs of 8×8 tiles of 128 m (`docs/TECHNIQUES.md`, DCP1 in `docs/tech/DCP1.md`). Keep-near loads and drops packs by distance (4.2.1), and the floating origin moves the world (4.3.1). Terrain has to follow that model.
- Heights come from a DEM compiled into the packs (5.3.x), so terrain is data built from the pack, not hand-sculpted in an editor.
- Python tools are standard library only; no new CI workflow without a decision (D-014).
- The DEM is SRTM 1-arc-second (`config/sources.yaml` after 5.2.1), 9×9 corner heights per 128 m tile.

## Option A: Godot chunked `ArrayMesh` heightfields (one per pack or per tile)

- **What it is:** each pack's terrain heights become one heightfield `ArrayMesh`, built on a worker thread from the pack's arrays and added as a `MeshInstance3D` on the main thread. This is the `road_mesh.gd` pattern already in `game/world/roads/`.
- **Fit with streaming:** strong. A pack loads, its terrain mesh is built, and it is freed with the pack. Keep-near and floating origin already work for meshes built this way.
- **Licence:** Godot's own code (MIT). Nothing to add to `docs/ASSETS.md` beyond the DEM.
- **Godot 4.4.1 compatibility:** built in. No addon version to match.
- **Cost:** we write the LOD, the seams between packs and the collision ourselves. For the pilot (a few packs, no LOD) this is small.
- **Risk:** the Godot engine's `ArrayMesh` rejects empty surfaces (CI run 52605282437 on this branch). The builder must skip empty height sets. That is already the rule for roads and buildings.

## Option B: Terrain3D addon (GDExtension)

Facts from Terrain3D's project page and release notes (read this session):

- **Licence:** MIT. The notice must be kept with the build.
- **Godot versions:** version 1.0.x supports Godot 4.4 to 4.7 (1.0.2 notes: "works on Godot 4.4-4.6+"). Version 1.1.0 supports Godot 4.5 to 4.8. For this project (pinned 4.4.1) the only usable line is **1.0.x**. Moving to 1.1 would need a Godot upgrade first, which is its own decision.
- **Data model:** regions of 64 m to 65.5 km with separate storage files per region, and a data conversion on upgrade. This is an editor-first model: the terrain is authored in the editor and saved as region files.
- **Fit with DCP1 streaming:** weak. Terrain3D keeps its own region files and its own loading. Driving it from DCP1 packs means writing a converter from packs to its region format and keeping the two in sync. Its clipmap renders the whole loaded area through its own LOD, which we would not control per pack.
- **API churn:** 1.1 changes the API (e.g. `get_height()` no longer interpolates; `uv_projection` renamed). Pinning 1.0.x avoids that for now but ties us to an older line.
- **Extras we do not need yet:** foliage instancer, painting, ocean mesh (1.1). Water is a flat plane in step 5.4.4, so the ocean mesh is not needed.
- **Mobile and web:** marked experimental by the project. Not a target here (`docs/PERFORMANCE.md` tiers come later, phase 14).

## Recommendation

**Option A: Godot chunked `ArrayMesh` heightfields, built per pack from DCP1 terrain heights, following `road_mesh.gd`.**

Why:
1. It is the only option that matches the pack streaming model without a converter.
2. It runs on the pinned Godot 4.4.1 without an addon version choice.
3. The pilot needs flat-shaded height bands (5.4.2) and a sea-level plane (5.4.4), both simple on our own mesh.
4. The cost (LOD, seams, collision) is deferred until the gate needs it. Terrain3D stays a later option, to be reconsidered in phase 14 (performance tiers) or when Godot 4.5+ is adopted, and would then need its own decision.

What would change this: if the pilot shows the mesh builder cannot keep up with keep-near loads (measured in 4.5.1 style frame checks), or if Godot 4.5+ is adopted and a per-pack converter to Terrain3D's region format becomes simple.

## What 5.1.2 must prove (for the decision in 5.1.3)

- One heightfield chunk from a synthetic ramp and pit builds on a worker thread without error on CI (the CI run is the proof, D-017).
- Its vertex and triangle counts are printed. These feed the decision: 9×9 corners per 128 m tile gives 81 vertices and 128 triangles per tile before any LOD.

Decision: record it in `docs/DECISIONS.md` in 5.1.3 (the next free number, superseding D-009).
