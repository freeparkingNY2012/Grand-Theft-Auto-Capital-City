# Decisions

Format: number, status, decision, and why. Changing a decision means a new entry that supersedes the old one.

**D-001 — Godot 4.4.1 native, Forward+ as the quality target.** Accepted. Reason: the target is a high visual bar on a personal desktop; native gives the best renderer and threading. The sandbox uses the Compatibility renderer under a virtual display for smoke tests and screenshots.

**D-002 — Region is the Baltimore–DC corridor box in `config/region.yaml`.** Accepted. The east edge is Baltimore City for now; Baltimore County is the alternative.

**D-003 — UTM 18N (EPSG:32618).** Accepted. Keeps distances in metres across the 75 km box.

**D-004 — Own pack format DCP1.** Accepted. We design our own format so we can version it and test it. The method (tiles, packs, streaming) follows the BikeNYC world-building approach; no code or format is copied.

**D-005 — Pilot area is downtown DC (National Mall and Capitol).** Proposed. Confirmed when the owner reviews the first preview.

**D-006 — Sandbox does data, tests and software screenshots. The owner's GPU machine signs off visuals.** Accepted.

**D-007 — Previews are pre-releases built from tags in CI.** Accepted. See RELEASES.md.

**D-008 — DCP1 compression: zlib first; zstd only if measured to be needed.** Proposed.

**D-009 — Terrain approach: Godot chunked meshes first; Terrain3D only after a spike.** Proposed.

**D-010 — Global illumination: SDFGI first, VoxelGI as the fallback.** Proposed. Decided on the GPU machine.

**D-011 — Pilot is about 4 km by 2 km around the Mall (8 packs of 1 km), not one pack.** Accepted (step 1.1.4). Reason: the Lincoln Memorial and the Capitol are far apart, so one 1 km pack cannot hold both. Measured from `config/pilot.yaml` this session (haversine): the box is 4.67 km wide and 2.0 km high; Lincoln Memorial to Capitol is 3.56 km (the "4 km" in the step is rounded). Pack count is fixed when packs are cut in phase 2 (a 1 km grid over 4.67 km × 2.0 km needs 5 × 2 = 10 cells, so "8 packs" is approximate and unverified). D-005 has no "one pack" line, so nothing in D-005 was replaced.

**D-012 — Session branches.** Recorded from the owner's instruction in this session (not previously in this file). Agents work on their assigned `arena/<id>-grand-theft-auto-capital-city` branch and push only to it. One PR to `main` is opened at the end of a session. The PR is not merged by the agent. `tools/ready.sh` accepts `main`, `arena/*` and detached CI checkouts for its branch check. Status: proposed; the owner decides on issue #6.

**D-013 — Renders are checked in CI.** Recorded from the owner's instruction in this session. Sandboxes without Godot or a display log the render check as skipped, and say "not verified". The CI `ready` job on `main` runs `tools/ready.sh` with Godot and renders the main scene. Status: proposed; see issue #3.

**D-014 — Phase 0 gate handling.** Recorded from the owner's instruction in this session. 0.4.1 is marked done (repo exists). 0.4.3 and 0.4.4 are marked `pending merge` until their PR is merged. Gate 0.5 is ticked only when its own Check prints 0. Status: proposed.
