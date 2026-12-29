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

**D-012 — `tools/ready.sh` branch check accepts pinned `arena/*` sessions.** Accepted (owner decision, issue #1). `ready.sh` [1/5] accepts `main`, `arena/*`, or a detached HEAD (CI checkout). Reason: Arena agent sessions are pinned to `arena/*` branches and must not switch branches, so a main-only check could never print READY in-session. Note for whoever merges: an unmerged parallel branch (`arena/9a10b227-…`, checked this session) also used the number D-012 for a different topic (render text on runners); if both land, renumber one — the decisions themselves do not conflict.

**D-013 — CI workflows are canonical; do not write new ones.** Accepted (owner decision, issue #2). `.github/workflows/ci.yml` and `.github/workflows/preview-release.yml` already exist in the canonical repo history; bring them in with the PR instead of authoring duplicates. On this branch they arrived by merging canonical `origin/main` (`fa5ac21`, merge of PR #8) — no workflow files were created by this session. Real renders come from CI; the sandbox cannot render.
