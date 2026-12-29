# Decisions

Format: number, status, decision, and why. Changing a decision means a new entry that supersedes the old one.

**D-001 — Godot 4.4.1 native, Forward+ as the quality target.** Accepted. Reason: the target is a high visual bar on a personal desktop; native gives the best renderer and threading. The sandbox uses the Compatibility renderer under a virtual display for smoke tests and screenshots.

**D-002 — Region is the Baltimore–DC corridor box in `config/region.yaml`.** Accepted. The east edge is Baltimore City for now; Baltimore County is the alternative.

**D-003 — UTM 18N (EPSG:32618).** Accepted. Keeps distances in metres across the 75 km box.

**D-004 — Own pack format DCP1.** Accepted. We design our own format so we can version it and test it. The method (tiles, packs, streaming) follows the BikeNYC world-building approach; no code or format is copied.

**D-005 — Pilot area is downtown DC (National Mall and Capitol).** Proposed. Confirmed when the owner reviews the first preview. Size and pack count: see D-011.

**D-006 — Sandbox does data, tests and software screenshots. The owner's GPU machine signs off visuals.** Accepted.

**D-007 — Previews are pre-releases built from tags in CI.** Accepted. See RELEASES.md.

**D-008 — DCP1 compression: zlib first; zstd only if measured to be needed.** Proposed.

**D-009 — Terrain approach: Godot chunked meshes first; Terrain3D only after a spike.** Proposed.

**D-010 — Global illumination: SDFGI first, VoxelGI as the fallback.** Proposed. Decided on the GPU machine.

**D-011 — Pilot is 4 km by 2 km around the Mall (8 packs of 1 km), not one pack.** Proposed (agent decision for step 1.1.4; the owner confirms it when the pilot preview is reviewed). Reason: the Lincoln Memorial (−77.0502) and the Capitol (−77.0091) are 4 km apart, and the box in `config/pilot.yaml` measures 4.68 km east–west by 2.00 km north–south, which is 8 packs on the 1 km pack grid. One pack could not hold both ends. Supersedes the size question left open by D-005; D-005 says nothing about pack count.

**D-012 — Phase-1 data is built by a GitHub runner, and results come back as text.** Proposed (agent decision on 2026-12-29; the owner confirms or rejects). Reason: the Arena sandbox reaches only `github.com`, `codeload.github.com`, `api.github.com`, `pypi.org`, `files.pythonhosted.org` and `registry.npmjs.org`. `download.geofabrik.de` returns HTTP 000 there (issue #4), and release assets, Actions artifacts and job logs are served from `release-assets.githubusercontent.com`, `productionresultssa*.blob.core.windows.net` and `objects.githubusercontent.com`, which are also unreachable. So `.github/workflows/data-pilot.yml` downloads the extract and runs the pipeline on a runner, and reports back through channels that are text on `api.github.com`: the body of a `data-report-<run>` pre-release (counts, extract sha256, output of any failed step) and, on pull requests, comment text including a base64 copy of the map. Data itself still never enters git. Rejected alternative: allow-listing the data and asset hosts for the sandbox.

**D-013 — Renders (Godot screenshots) happen in CI, not in the sandbox.** Accepted (owner decision 2026-12-29). Reason: the Arena sandbox cannot reach `release-assets.githubusercontent.com`, so `tools/get_godot.sh` fails with `curl (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL` and no Godot binary exists locally; `xvfb-run` is also absent. `tools/ready.sh` [4/5] therefore skips the render sub-check and prints `READY (render check skipped, not verified this run)`. No render is claimed in the sandbox. Screenshots are produced by the `preview-release` workflow on a GitHub runner and published as pre-release assets (see docs/RELEASES.md). Supersedes the assumption that the sandbox runs the render check.

**D-014 — Phase 0 gate on a session branch.** Accepted (owner decision 2026-12-29). On the `arena/*` session branch, the Phase 0 gate (0.5) is ticked on work carried from `main`: 0.4.1 is done (the GitHub repo exists, verified with `git ls-remote origin main`); 0.4.3 (CI green) and 0.4.4 (first preview) are marked `pending merge` — they were completed and verified on `main` by a parallel session and are carried into this branch by merge, not re-run this session. Gate 0.5 is ticked because every Phase 0 step is ticked. The gate's `grep -c '\[ \] \*\*0\.[1-4]'` prints 0 because 0.4.3/0.4.4 stay ticked (unticking them would make the gate print 2 and fail).

**D-015 — Phase 2 (the DCP1 pack format) may start on the session branch.** Accepted (owner decision 2026-12-29). Reason: Phase 2's spec (2.1), pack grid (2.2), writer (2.3), Python reader (2.4) and parity (2.6) need only `config/` and pure Python — no network, no Godot, no display. The Phase 1 gate (1.5) is blocked only by the 1.2.2 local download, which does not block Phase 2's pure-Python work. So Phase 2 starts on this branch while 1.2.2 stays BLOCKED and the data scripts stay as the runner-verified implementations from D-012 (not replaced by stubs).
