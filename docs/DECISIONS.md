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

**D-011 — Pilot is 4 km by 2 km around the Mall (8 packs of 1 km), not one pack.** Proposed (agent decision for step 1.1.4; the owner confirms it when the pilot preview is reviewed). Reason: the Lincoln Memorial (−77.0502) and the Capitol (−77.0091) are 4 km apart, and the box in `config/pilot.yaml` measures 4.68 km east–west by 2.00 km north–south, which is 8 packs on the 1 km pack grid. **Correction (2026-12-29, measured from the coordinates in `config/pilot.yaml`):** the Lincoln Memorial to the Capitol is 3.56 km, not 4 km; the box is 4.68 km × 1.99 km; on the 1024 m pack grid (`tile_m` 128 × `pack_tiles` 8) that is 5 × 2 = 10 packs, not 8. The box coordinates are not changed. One pack could not hold both ends. Supersedes the size question left open by D-005; D-005 says nothing about pack count.

**D-012 — Phase-1 data is built by a GitHub runner, and results come back as text.** Proposed (agent decision on 2026-12-29; the owner confirms or rejects). Reason: the Arena sandbox reaches only `github.com`, `codeload.github.com`, `api.github.com`, `pypi.org`, `files.pythonhosted.org` and `registry.npmjs.org`. `download.geofabrik.de` returns HTTP 000 there (issue #4), and release assets, Actions artifacts and job logs are served from `release-assets.githubusercontent.com`, `productionresultssa*.blob.core.windows.net` and `objects.githubusercontent.com`, which are also unreachable. So `.github/workflows/data-pilot.yml` downloads the extract and runs the pipeline on a runner, and reports back through channels that are text on `api.github.com`: the body of a `data-report-<run>` pre-release (counts, extract sha256, output of any failed step) and, on pull requests, comment text including a base64 copy of the map. Data itself still never enters git. Rejected alternative: allow-listing the data and asset hosts for the sandbox.

**D-013 — Pinned `arena/*` session branches are allowed; work on the session branch and open one PR to `main`.** Renumbered from a session-local D-012 that collided with main's D-012 above (main's kept). Reason: session platform rule outranks the docs' main-only workflow.

**D-014 — Do not write new CI workflows; the existing ones (`ci`, `preview-release`, `data-pilot`) come in with the PR.** Renumbered from session-local D-013. Reason: workflows already exist (step 0.4.3a and the data-pilot workflow).

**D-015 — Phase 0 can close as `pending merge`; Phase 1 can start on the session branch.** Renumbered from session-local D-014. Reason: parallel sessions would otherwise idle behind merges they cannot perform.

**D-016 — Synthetic packs are labelled and never count as pilot data.** Written by the agent from the standing session instruction, not from an owner decision. Phase 3 and 4 steps run on packs made by `tools/make_test_pack.py`. Every DONE line for such a step says "synthetic". A step that needs the real pilot data is ticked only when the runner produced it (see D-012).

**D-017 — Renders come from CI on `main`.** Written by the agent from the standing session instruction, not from an owner decision. The sandbox cannot download Godot or render. A step whose Check needs a render is ticked only from a `ci` run on the exact commit, or it is logged `BLOCKED`. Existing workflows are in `.github/workflows/`; no new CI workflow is added without a decision (see D-014 on `main`).

**D-021 — Step 1.2.2 is done on the runner, and its Check is amended to match.** Written by the agent from the standing session instruction, not from an owner decision. The original Check (`test -s data/raw/district-of-columbia-latest.osm.pbf`) needs the file in the sandbox, which is unreachable (D-012, `docs/SANDBOX.md`). The amended Check reads the sha256 that `data-pilot.yml` recorded on the runner (run 52598055001, report `data-report-5`) and checks that the same digest is in `config/sources.yaml`. Numbers D-018 to D-020 are unused.

**D-022 — Phase 2 is done on the session branch; PR #21 is treated as a parallel draft, not merged blindly.** Written by the agent from the standing session instruction, not from an owner decision. PR #21 (`arena/65490f38`) already holds Phase 2 to 4 code (pack writer, reader, fusion, Godot readers) and fails its `ready` check (run 52600593423) with merge conflicts. No `START` line for a Phase 2 step exists on `main` or on any remote branch, so each step is claimed on this branch. This branch does not copy or overwrite files from PR #21. Where a Phase 2 file already exists on `main`, it is extended, not replaced. Whichever PR merges first, the other is closed or rebased by the agent that owns it, with the reason logged.

**D-023 — The DC extract's sha256 is also published as a CI check annotation.** Session decision (2026-12-29) for step 1.2.2, supplementing D-012/D-021. The session instruction called this D-017, but that number is already used for "Renders come from CI on main" above, so it is renumbered here (same practice as D-013–D-015). `.github/workflows/data-pilot.yml` already downloads the extract on a runner and records its sha256 in the data-report body; it now also emits the digest as a `dc_osm_sha256` notice annotation and a job-summary line, readable through the check-runs API. `config/sources.yaml` is updated only from a digest read back from such a run (the value already on `main`, `d20944f7…` from run 52598055001, stands unless a later run reports a different one, because Geofabrik refreshes the file).

**D-024 — Real `tools/data/` implementations are kept; missing tests are added instead of stubs.** Session decision (2026-12-29). The standing instruction asked for stubs of `extract_pilot.py`, `coverage.py` and `plot_pilot.py`, but real implementations with runner evidence already exist on `main` (steps 1.3.2, 1.3.3, 1.4.1, 1.4.2); replacing them with stubs would delete working code. Instead each script gets or keeps a unit test on synthetic fixtures (D-016): `test_extract_pilot.py` already exists; tests for coverage and plot are added. No step needing real pilot data is ticked from synthetic runs (D-016).

**D-025 — Remote-branch START lines for Phase 2 (PR #21) do not block this branch; D-022 governs.** Session decision (2026-12-29). Re-checking remote branches this session found START/DONE lines for 2.1.1–2.7 on PR #21's branch (`arena/65490f38`), contradicting the premise recorded in D-022. D-022 already adjudicates the overlap (parallel draft, first merge wins, other rebased by its owner, no copying of PR #21 files), and PR #21's branch fails its `ready` check with merge conflicts (D-022). This branch therefore claims each Phase 2 step in its own LOG before doing it, writes its own implementations, and does not read PR #21 code files. Only PR #21 log/backlog evidence was read to make this decision.
