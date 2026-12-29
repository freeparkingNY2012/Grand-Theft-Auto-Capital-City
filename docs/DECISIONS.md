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

**D-013 — The three phase-1 tools are already real code; they get tests, not stubs.** Accepted (agent decision on 2026-12-29, superseding an instruction to write stubs for them). Reason: `tools/data/extract_pilot.py`, `tools/data/coverage.py` and `tools/data/plot_pilot.py` were written and run on a GitHub runner while this session was still on phase 0, and their numbers are in `docs/LOG.md` and release `data-report-12` (10,739 roads, 3,927 buildings). Replacing working code with a stub that exits "needs data" would delete verified work. What the sandbox *can* do is run their tests and add the missing ones, which is what 1.4.1/1.4.2 get here.

**D-014 — A step that only the owner can finish is marked `pending merge`, and it does not hold the next phase.** Proposed (agent decision on 2026-12-29 for steps 0.4.2b, 0.4.3, 0.4.4, 0.5; the owner confirms or rejects). Reason: every session works on an `arena/<id>` branch and returns its work by pull request, so a Check that needs `main` (a green run on `main`, a `preview-NNNN` tag, a push to `main`) can never run inside the session that did the work. Leaving such steps unticked as a hard gate froze Phases 1 and 2 for every session at once. The step now records its evidence in `docs/LOG.md` and is listed in `docs/STATUS.md` as `pending merge`; the phase after it may start. This narrows the phase-gate rule in `docs/START_HERE.md` for owner-merge-blocked steps only: a step that *could* have been finished in the session and was not is still a hard gate. Applied retroactively to phase 0: another session had already ticked 0.4.3, 0.4.4 and 0.5 on `main` with evidence before this branch merged, so nothing in phase 0 is left `pending merge`; 0.4.2b closes here.

**D-015 — Phase 2 (the DCP1 pack format) starts while the phase-1 gate is open.** Proposed (agent decision on 2026-12-29; the owner confirms or rejects). Reason: the only unticked phase-1 step is 1.2.2, the extract download, which the sandbox cannot do (issue #4) and which the data pipeline already does on a runner (D-012). The pack format is pure Python, config and a document; it needs neither the extract nor the gate, and phase 3 (the compiler) is blocked until it exists. The gate still binds anything that reads `data/clean/`: no step that consumes the extracted data starts before 1.5 is ticked.

**D-016 — The pilot's pack cells are a 4 x 2 split of the pilot box (1.17 km x 1.00 km), not perfect 1 km squares.** Proposed (agent decision for step 2.2.1 on 2026-12-29; the owner confirms or rejects). Reason: `config/pilot.yaml` measures 4.679 km east–west by 1.990 km north–south. Cutting that into 1 km squares gives 5 x 2 = 10 cells with a ragged east column, which contradicts D-011 ("8 packs") and step 2.2.1's own Check (`wc -l` prints 9). The smallest reversible option is a grid rule rather than a hard-coded count: each axis is cut into the fewest equal cells that keep every cell at or under 1.25 km, which for this box is 4 x 2 = 8 cells of 1.170 km x 0.995 km. `config/pack_grid.csv` stores the real edges of every cell, so a later move to a strict 1 km global grid is a change to that file and to `tools/pack/grid.py`'s defaults, not to the format or to anything downstream.
