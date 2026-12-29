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

**D-011 — Pilot is the 4 km by 2 km box around the Mall (about 8 packs of 1 km), not one pack.** Proposed; confirmed when the owner reviews the first preview.
Reason: the Lincoln Memorial (-77.0502, 38.8893) and the Capitol (-77.0091, 38.8899) are 4 km apart, so one 1 km pack cannot hold both.
Measured this session with `tools/check_pilot.py`: `config/pilot.yaml` is 4.68 km east-west by 2.00 km north-south, so the box covers 5 by 2 = 10 pack cells if packs are taken at 1 km, not exactly 8. The pack grid (`config/pack_grid.csv`, step 2.1.1) decides which cells are written; the count follows from that alignment, so the "8" in the first line is nominal. D-005 named the area and is unchanged by this; D-005 contains no statement about pack count, so nothing was replaced.

**D-012 — Previews are rendered on GitHub runners, not in the agent sandbox; every render is also posted as text on its commit.** Accepted.
Reason: the 2026-12-29 session measured the sandbox: no Godot build can be downloaded (`curl` fails with `SSL_ERROR_SYSCALL` to `objects.githubusercontent.com` / `release-assets.githubusercontent.com`), no `xvfb-run`, no OpenGL libraries (`/usr/lib/x86_64-linux-gnu/libGL*` absent), no GPU. A GitHub runner has network, Xvfb and Mesa, so `.github/workflows/preview-release.yml` renders there and attaches the PNGs to the pre-release. The same sandbox also cannot download workflow artifacts or release assets (they redirect to `productionresultssa*.blob.core.windows.net`), so the workflow runs `tools/png_stats.py` and posts the statistics plus a coarse ASCII luminance map on the rendered commit: `gh api repos/<owner>/<repo>/commits/<sha>/comments --jq '.[].body'`. That is how an agent describes a picture it cannot open.
This entry is D-012 because D-011 belongs to step 1.1.4 (pilot size), which landed in the same session.
