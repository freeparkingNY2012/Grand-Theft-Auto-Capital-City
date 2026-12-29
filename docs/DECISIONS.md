# Decisions

Format: number, status, decision, and why. Changing a decision means a new entry that supersedes the old one.

**D-001 — Godot 4.4.1 native, Forward+ as the quality target.** Accepted. Reason: the target is a high visual bar on a personal desktop; native gives the best renderer and threading. The sandbox uses the Compatibility renderer under a virtual display for smoke tests and screenshots.

**D-002 — Region is the Baltimore–DC corridor box in `config/region.yaml`.** Accepted. The east edge is Baltimore City for now; Baltimore County is the alternative.

**D-003 — UTM 18N (EPSG:32618).** Accepted. Keeps distances in metres across the 75 km box.

**D-004 — Own pack format DCP1.** Accepted. We design our own format so we can version it and test it. The method (tiles, packs, streaming) follows the BikeNYC world-building approach; no code or format is copied.

**D-005 — Pilot area is downtown DC (National Mall and Capitol).** Proposed. Confirmed when the owner reviews the first preview. Size superseded by D-011.

**D-006 — Sandbox does data, tests and software screenshots. The owner's GPU machine signs off visuals.** Accepted.

**D-007 — Previews are pre-releases built from tags in CI.** Accepted. See RELEASES.md.

**D-008 — DCP1 compression: zlib first; zstd only if measured to be needed.** Proposed.

**D-009 — Terrain approach: Godot chunked meshes first; Terrain3D only after a spike.** Proposed.

**D-010 — Global illumination: SDFGI first, VoxelGI as the fallback.** Proposed. Decided on the GPU machine.

**D-012 — `tools/ready.sh` branch check accepts pinned `arena/*` session branches.** Accepted (answers issue #1). `ready.sh` [1/5] accepts `main`, `arena/*`, or a detached HEAD (CI checkout). Reason: Arena agent sessions are pinned to `arena/*` branches and must not switch branches, so a main-only check could never print READY in-session. Brought in by merging canonical `origin/main` (`fa5ac21`, merge of PR #8) into the session branch.

**D-013 — Renders happen in CI; the sandbox does not render.** Accepted (issue #3). The `ci` and `preview-release` workflows are canonical and arrive with the merge of `origin/main`; do not author duplicates. When Godot is missing in the sandbox, `ready.sh` skips the render sub-check and exits READY — log lines must then say the render check was skipped and is not verified, and no render may be claimed.

**D-014 — Phase 0 can close as `pending merge`; Phase 1 can start on the session branch.** Accepted. Reason: parallel sessions would otherwise idle behind merges they cannot perform. Steps 0.4.3 and 0.4.4 are marked `pending merge` at the Phase 0 gate rather than verified on `main` in-session.

**D-015 — `.gitignore` data pattern anchored to the repo root (`/data/`).** Accepted. Reason: the unanchored `data/` pattern also ignored `tools/data/*.py` (verified with `git check-ignore` this session), which would have kept the Phase 1 data scripts out of git. Root `data/` stays ignored, so step 1.3.4 still passes.
