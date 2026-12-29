# Decisions

Format: number, status, decision, and why. Changing a decision means a new entry that supersedes the old one.

**D-001 — Godot 4.4.1 native, Forward+ as the quality target.** Accepted. Reason: the target is a high visual bar on a personal desktop; native gives the best renderer and threading. The sandbox uses the Compatibility renderer under a virtual display for smoke tests and screenshots.

**D-002 — Region is the Baltimore–DC corridor box in `config/region.yaml`.** Accepted. The east edge is Baltimore City for now; Baltimore County is the alternative.

**D-003 — UTM 18N (EPSG:32618).** Accepted. Keeps distances in metres across the 75 km box.

**D-004 — Own pack format DCP1.** Accepted. We design our own format so we can version it and test it. The method (tiles, packs, streaming) follows the BikeNYC world-building approach; no code or format is copied.

**D-005 — Pilot area is downtown DC (National Mall and Capitol).** Proposed. Confirmed when the owner reviews the first preview. Size and pack count: see D-011 (10 packs, per D-019).

**D-006 — Sandbox does data, tests and software screenshots. The owner's GPU machine signs off visuals.** Accepted.

**D-007 — Previews are pre-releases built from tags in CI.** Accepted. See RELEASES.md.

**D-008 — DCP1 compression: zlib first; zstd only if measured to be needed.** Proposed.

**D-009 — Terrain approach: Godot chunked meshes first; Terrain3D only after a spike.** Proposed.

**D-010 — Global illumination: SDFGI first, VoxelGI as the fallback.** Proposed. Decided on the GPU machine.

**D-011 — Pilot is 4 km by 2 km around the Mall (10 packs of 1 km: 5 across, 2 up), not one pack.** Proposed (agent decision for step 1.1.4; the owner confirms it when the pilot preview is reviewed). Reason: the Lincoln Memorial (−77.0502) and the Capitol (−77.0091) are 4 km apart, and the box in `config/pilot.yaml` measures 4.68 km east–west by 2.00 km north–south, which is 10 packs on the 1 km pack grid. One pack could not hold both ends. Supersedes the size question left open by D-005; D-005 says nothing about pack count. Corrected by D-019 (session f0ca2010): 4.68 × 2.00 km on a 1 km grid is 5 × 2 = 10 cells, not 8.

**D-012 — Phase-1 data is built by a GitHub runner, and results come back as text.** Proposed (agent decision on 2026-12-29; the owner confirms or rejects). Reason: the Arena sandbox reaches only `github.com`, `codeload.github.com`, `api.github.com`, `pypi.org`, `files.pythonhosted.org` and `registry.npmjs.org`. `download.geofabrik.de` returns HTTP 000 there (issue #4), and release assets, Actions artifacts and job logs are served from `release-assets.githubusercontent.com`, `productionresultssa*.blob.core.windows.net` and `objects.githubusercontent.com`, which are also unreachable. So `.github/workflows/data-pilot.yml` downloads the extract and runs the pipeline on a runner, and reports back through channels that are text on `api.github.com`: the body of a `data-report-<run>` pre-release (counts, extract sha256, output of any failed step) and, on pull requests, comment text including a base64 copy of the map. Data itself still never enters git. Rejected alternative: allow-listing the data and asset hosts for the sandbox.

**D-013 — Pinned `arena/*` session branches are allowed; work on the session branch and open one PR to `main`.** Renumbered from a session-local D-012 that collided with main's D-012 above (main's kept). Reason: session platform rule outranks the docs' main-only workflow.

**D-014 — Do not write new CI workflows; the existing ones (`ci`, `preview-release`, `data-pilot`) come in with the PR.** Renumbered from session-local D-013. Reason: workflows already exist (step 0.4.3a and the data-pilot workflow).

**D-015 — Phase 0 can close as `pending merge`; Phase 1 can start on the session branch.** Renumbered from session-local D-014. Reason: parallel sessions would otherwise idle behind merges they cannot perform.

**D-021 — Renders are checked in CI.** Recorded from the owner's instruction in this session. Number D-013 was already taken on main, so this is D-021. Sandboxes without Godot or a display log the render check as skipped, and say "not verified". The CI `ready` job on `main` runs `tools/ready.sh` with Godot and renders the main scene. Status: proposed; see issue #3.

**D-016 — Synthetic test data for pipeline checks, not the pilot extract.** Accepted (owner instruction, session f0ca2010). Packs built from synthetic records by `tools/make_test_pack.py` are used to test the offline compiler (phase 3) and the pack index (4.1.1). Every log line that uses them says "synthetic". A step whose Check needs the real pilot data (`--pilot` on `data/clean/`, `out/packs/pilot/`) is NOT ticked on synthetic data. Phase 3 and 4 steps that run before gate 2.7 are an explicit owner exception for this synthetic-only work; no gate is ticked by them.

**D-017 — The Geofabrik download is tried once on a CI runner, with a sha256 check and an annotation.** Accepted (owner instruction). The sandbox cannot reach download.geofabrik.de (issue #4). The runner downloads it in `.github/workflows/data-pilot.yml`, compares the digest with `config/sources.yaml`, and posts a `::notice` / `::error` annotation with the result. Result recorded in the log and in STATUS.

**D-018 — Gate check counts only unticked steps not marked `pending merge`.** Accepted (owner instruction). Gate 0.5's Check is changed to `grep "\[ \] \*\*0\.[1-4]" backlog/BACKLOG.md | grep -vc "pending merge"`, which must print 0. Reason: 0.4.3 and 0.4.4 wait for a merge; a gate that waits for a merge stays open for no work reason.

**D-019 — Pilot grid is 10 packs (5 × 2).** Accepted (owner instruction). See D-011. Step 2.2.1 Check now expects `11` lines (10 packs plus a header). Step 3.4.1 still says `8 packs OK`; it is a stale number and is corrected when 3.4.1 is run on the pilot.

**D-020 — Duplicate Phase 1 files: main's copy is kept.** Accepted (owner instruction). When two session branches add the same file name, the one already on main wins. Session f0ca2010 dropped its `config/sources.yaml`, `tools/check_pilot.py`, `tools/data/{coverage,extract_pilot,plot_pilot}.py` stubs in favour of main's files. Its own `tools/data/test_stubs.py` now tests main's code.


**D-022 — DCP1 header carries `payload_len`.** Accepted (session f0ca2010 decision, recorded in the file). The header gains `payload_len`, the byte length of the body after decompression. The reader checks it after inflating and refuses the pack on a mismatch. Reason: a corrupt or truncated body can inflate to the wrong size, and that must be caught before any column is read. Status: in docs/tech/DCP1.md, tools/pack/dcp1.py and its tests.

**D-023 — Road records carry `centreline`.** Accepted (session f0ca2010 decision, recorded in the file). Each road record has a `centreline` field: its polyline in pack-local metres, written as `x y;x y;...`. Reason: the packs must draw roads from their geometry, and the drawing step (3.5.1) and the Godot loader need the line itself. Status: in docs/tech/DCP1.md and the road field list of tools/pack/dcp1.py.
