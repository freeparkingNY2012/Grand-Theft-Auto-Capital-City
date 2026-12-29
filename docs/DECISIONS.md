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

**D-012 — `tools/ready.sh` branch check accepts pinned `arena/*` sessions.** Accepted (owner decision, issue #1; substance landed on canonical `fa5ac21`). `ready.sh` [1/5] accepts `main`, `arena/*`, or a detached HEAD (CI checkout). Reason: Arena agent sessions are pinned to `arena/*` branches and must not switch branches, so a main-only check could never print READY in-session. This is the D-012 kept per owner instruction this session; the runner-data decision also numbered D-012 on merged main is renumbered to D-017 below.

**D-013 — CI workflows are canonical; do not write new ones.** Accepted (owner decision, issue #2). `.github/workflows/ci.yml` and `.github/workflows/preview-release.yml` already exist in the canonical repo history; bring them in with the PR instead of authoring duplicates. No workflow files were created by this session. Real renders come from CI; the sandbox cannot render.

**D-014 — Steps that need a PR merged to `main` first stay `pending merge`.** Accepted (owner instruction, 2026-12-29). A step whose proof only exists after merge (e.g. CI green on `main`, gate checks on merged state) is recorded as pending merge instead of being waited on: work continues on the arena branch, the PR is kept current, and the step is ticked only on evidence from the exact commit. Gate 0.5 was closed on canonical main by the session that merged PR #10/#8 line (grep prints 0 there); on this branch the same facts arrive via merge, not via a fresh claim.

**D-016 — Synthetic test data, not the pilot extract; used only to exercise the pipeline and the Godot reader.** Accepted (owner instruction, 2026-12-29). `tools/make_test_pack.py` generates small synthetic records (not real pilot data, not DCP1 packs). Phase 3.2-3.4 and the 4.1 pack index are exercised on this synthetic data so the pipeline code can be tested in the sandbox; every DONE line for those steps names the synthetic data. No synthetic output may be presented as pilot data, and steps that need the real extract stay unticked until the runner-produced data is used.

**D-017 — Phase-1 data is built by a GitHub runner, and results come back as text.** (Renumbered from D-012 this session per owner instruction; text otherwise as merged on canonical main.) Proposed (agent decision on 2026-12-29; the owner confirms or rejects). Reason: the Arena sandbox reaches only `github.com`, `codeload.github.com`, `api.github.com`, `pypi.org`, `files.pythonhosted.org` and `registry.npmjs.org`. `download.geofabrik.de` returns HTTP 000 there (issue #4), and release assets, Actions artifacts and job logs are served from `release-assets.githubusercontent.com`, `productionresultssa*.blob.core.windows.net` and `objects.githubusercontent.com`, which are also unreachable. So `.github/workflows/data-pilot.yml` downloads the extract and runs the pipeline on a runner, and reports back through channels that are text on `api.github.com`: the body of a `data-report-<run>` pre-release (counts, extract sha256, output of any failed step) and, on pull requests, comment text including a base64 copy of the map. Data itself still never enters git. Rejected alternative: allow-listing the data and asset hosts for the sandbox.
