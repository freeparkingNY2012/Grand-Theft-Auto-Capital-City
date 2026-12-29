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

**D-014 — Phase 0 gate handling: 0.4.3 and 0.4.4 count as `pending merge` at the gate.** Accepted (owner instruction, 2026-12-29). The gate's job is to say the phase works; the last two steps of the phase are verified in CI and on a session branch before their merge, and parallel sessions must not idle behind a merge they cannot perform. Gate 0.5 was ticked on `main` at commit d6d9ca5 with 0.4.3 (ci workflow green) and 0.4.4 (Preview 0001 is a pre-release with `main.png` and `preview-bundle.zip` attached) ticked there; this branch records the same state. Numbering note: D-013 is skipped because another session's branch holds it, and every number after this one is taken as the next free number across `main` and all `arena/*` branches.

**D-015 — Phase 2 may start while the Phase 1 gate waits for the OSM download.** Accepted (owner instruction, 2026-12-29). Phase 2 (the DCP1 spec, the pack grid, the writer, the reader and their tests) needs only `config/` and pure Python, not the data files, so it proceeds on this branch while step 1.2.2 stays BLOCKED in the sandbox (issue #4). The Phase 1 gate (1.5) is ticked only after its data steps have run; the data steps other than the sandbox-local download already ran on a GitHub runner under D-012.

**D-016 — Previews are rendered on GitHub runners, not in the agent sandbox; every render is also posted as text on its commit.** Accepted. Reason: the 2026-12-29 session measured the sandbox: no Godot build can be downloaded (curl fails with `SSL_ERROR_SYSCALL` to `objects.githubusercontent.com` / `release-assets.githubusercontent.com`), no `xvfb-run`, no OpenGL libraries, no GPU. A GitHub runner has network, Xvfb and Mesa, so `.github/workflows/preview-release.yml` renders there and attaches the PNGs to the pre-release. The same sandbox cannot download workflow artifacts or release assets, so the workflow runs `tools/png_stats.py` and posts the statistics plus a coarse ASCII luminance map on the rendered commit: `gh api repos/<owner>/<repo>/commits/<sha>/comments --jq '.[].body'`. That is decoded render statistics, not a visual inspection, and reports must say so.

**D-017 — Do not fork the DCP1 format: adopt the phase-2 implementation that already exists on a parallel branch.** Accepted (agent decision, 2026-12-29). `arena/65490f38` finished steps 2.1.1 to 2.7 with the writer, reader, spec, grid, parity script and a Godot reader verified in CI (commits 6610b36, 192b5b3, 5eb3891, e09725c, 980ba8f, b797e0c). Writing a second DCP1 implementation in this session would have produced two files claiming to be the reference implementation of the same on-disk format, which is exactly the divergence `docs/tech/DCP1.md` forbids. This session therefore takes those files unchanged, names their origin in every log line, and re-runs the Python checks here. The Godot half cannot be run here (no Godot, no display) and is not claimed.
