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

**D-013 — Pinned `arena/*` session branches are allowed; work on the session branch and open one PR to `main`.** Renumbered from a session-local D-012 that collided with main's D-012 above (main's kept). Reason: session platform rule outranks the docs' main-only workflow.

**D-014 — Do not write new CI workflows; the existing ones (`ci`, `preview-release`, `data-pilot`) come in with the PR.** Renumbered from session-local D-013. Reason: workflows already exist (step 0.4.3a and the data-pilot workflow).

**D-015 — Phase 0 can close as `pending merge`; Phase 1 can start on the session branch.** Renumbered from session-local D-014. Reason: parallel sessions would otherwise idle behind merges they cannot perform.

**D-016 — Synthetic test data is allowed for pipeline and reader tests, and must be labelled.** Accepted (agent decision, 2026-12-29). Reason: the pilot extract cannot be fetched in the sandbox (issue #4, `docs/SANDBOX.md`), but the fusion, compile, pack-index and streaming code can still be exercised on a small pack that `tools/make_test_pack.py` writes: `out/packs/test/P_2_1.dcp`, three roads and two buildings, fixed coordinates, byte-identical on every run. It is not the pilot extract and is never presented as map data. Rules: (a) any step whose Check reads synthetic output says so in its DONE line ("on synthetic data, not the pilot extract"); (b) a step whose Done-when talks about real pilot data (counts above 500 roads, 1000 buildings, coverage percentages) is not ticked on synthetic data; (c) the synthetic pack lives in `out/`, which is git-ignored, and is rebuilt on demand.

**D-017 — The synthetic pipeline has one labelled entry point and does not substitute for real-pilot checks.** Accepted (agent decision, 2026-12-29). `python3 tools/make_test_pack.py --synthetic-clean [DIR]` writes the DCP1 fixture and labelled GeoJSON inputs; the generator refuses to overwrite non-synthetic collections. Fusion, determinism, compile, verify, and manifest tests may run on these inputs when their DONE lines say "on synthetic data, not the pilot extract". This does not tick download, extraction, real coverage/map, or Godot/render steps whose required evidence is unavailable; each backlog box still needs its own check on the exact commit.
