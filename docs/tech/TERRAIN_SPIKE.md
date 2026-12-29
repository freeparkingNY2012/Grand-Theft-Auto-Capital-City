# Terrain Spike Notes (5.1.1)

This note compares two approaches for rendering terrain under the streamed city, per **D-009** ("Godot chunked meshes first; Terrain3D only after a spike").

## Option A: Godot Chunked `ArrayMesh` Heightfields

- **How it works:** Each 1 km DCP1 pack (or 128 m tile) carries a sampled elevation grid (e.g. 33×33 floats/int16s). On pack load, a `WorkerThreadPool` task builds an `ArrayMesh` (positions, normals, UVs) and attaches it to the scene on the main thread, matching `road_mesh.gd` and `building_mesh.gd`.
- **Streaming fit:** Fits the DCP1 pack streaming model (`keep_near.gd`) directly. When a pack loads or unloads at 420 m / 520 m, its terrain chunk loads and unloads with it, and floating-origin shifts (`OriginTest`) move the `MeshInstance3D` nodes identically to roads and buildings.
- **Dependencies & CI:** Zero external addons. Works in standard Godot 4.4.1 under both Forward+ and the sandbox Compatibility renderer on CI.
- **Trade-offs:** No built-in clipmap LOD or splatmap painting UI out of the box; LOD or skirts at pack boundaries must be handled in our own mesh builder.

## Option B: Terrain3D Addon

- **Licence:** MIT (open source, GDExtension C++ plugin).
- **Godot 4.4.x compatibility:** Supports Godot 4.3/4.4 via prebuilt GDExtension binaries, which must be downloaded or compiled per platform (Linux/Windows/macOS) and kept in `addons/`.
- **Streaming fit:** Terrain3D is designed around a single global `Terrain3DStorage` / region-file directory (`res://` edit-time or pre-baked `.res` regions) using GPU clipmaps. It does **not** natively load/unload per-DCP1-pack height arrays from our custom binary format at runtime, nor does it align cleanly with our floating-origin shifts without custom workarounds.
- **Edit-time vs runtime data:** Built primarily for editor-authored worlds; runtime procedural/pack-driven updates require fighting its region-storage lifecycle.

## Recommendation

Choose **Option A (Godot chunked `ArrayMesh` heightfields)** for Phase 5. It requires no native GDExtension binaries in git or CI, integrates directly with DCP1 pack streaming and floating-origin shifts, and follows the exact `WorkerThreadPool` pattern already proven in `road_mesh.gd` and `building_mesh.gd`.
