# Decisions

Format: number, status, decision, and why. Changing a decision means a new entry that supersedes the old one.

**D-001 — Godot 4.4.1 native, Forward+ as the quality target.** Accepted. Reason: the target is a high visual bar on a personal desktop; native gives the best renderer and threading. The sandbox uses the Compatibility renderer under a virtual display for smoke tests and screenshots.

**D-002 — Region is the Baltimore–DC corridor box in `config/region.yaml`.** Accepted. The east edge is Baltimore City for now; Baltimore County is the alternative.

**D-003 — UTM 18N (EPSG:32618).** Accepted. Keeps distances in metres across the 75 km box.

**D-004 — Own pack format DCP1.** Accepted. We design our own format so we can version it and test it. The method (tiles, packs, streaming) follows the BikeNYC world-building approach; no code or format is copied.

**D-005 — Pilot area is downtown DC (National Mall and Capitol).** Proposed. Confirmed when the owner reviews the first preview. Superseded for the pilot **size** by D-011; the area itself still stands.

**D-006 — Sandbox does data, tests and software screenshots. The owner's GPU machine signs off visuals.** Accepted.

**D-007 — Previews are pre-releases built from tags in CI.** Accepted. See RELEASES.md.

**D-008 — DCP1 compression: zlib first; zstd only if measured to be needed.** Proposed.

**D-009 — Terrain approach: Godot chunked meshes first; Terrain3D only after a spike.** Proposed.

**D-010 — Global illumination: SDFGI first, VoxelGI as the fallback.** Proposed. Decided on the GPU machine.

**D-011 — Pilot box is the whole downtown DC box in `config/pilot.yaml`, eight 1 km packs, not one pack.** Accepted (agent decision, logged for the owner). Reason: the Lincoln Memorial and the Capitol are about 4 km apart, so one pack cannot hold both.
- The box in `config/pilot.yaml` (west −77.0530, east −76.9990, south 38.8830, north 38.9010) measures about 4.68 km east–west and 2.00 km north–south on the ground.
- It is cut into 4 columns × 2 rows = 8 packs, so each cell is about 1.17 km × 1.00 km. Cutting into 1.000 km cells instead would need 5 columns and leave a narrow unused strip in the fifth.
- This replaces "one pack" as the pilot size in D-005.
