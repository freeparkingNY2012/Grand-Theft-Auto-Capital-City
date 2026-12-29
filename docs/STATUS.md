# Current session update — 5.3.4 (retained alongside main)
- Phase: 5 — Terrain and water, in progress. Phases 1 (1.5), 2 (2.7), 3 (3.6) and 4 (4.6) are ticked. Phase 5 is done for 5.1.1–5.1.7, 5.2.1–5.2.3, 5.3.1–5.3.4, 5.4.2 and 5.5.1. Open: 5.2.4, 5.4.1, 5.4.3 and the 5.5 gate.
- Last done step: 5.3.4, ground under the streamed city. Implementation head `450b514451e129d76cdb3ebbac6a18018225062d` passed CI runs 52619047178 and 52619055269; the runner printed `PASS: TERRAIN tiles=26 vertices=28314 road_samples=12`, `PASS: ROADS packs=2 roads=2 vertices=12`, and `PASS: BUILDINGS packs=2 buildings=2`. The capture used the labelled synthetic DTM1 grid in `out/terrain/test/pilot`; real pilot DTM tiles were not exercised in this session. The PNG was decoded from an earlier identical implementation run and inspected.
- Remaining Phase 5 work: 5.2.4, the visual Check for 5.4.1, 5.4.3 and the 5.5 gate. Preview 0007 already publishes the separate 5.5.1 terrain-tile capture.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main). PR #108 carries the 5.3.4 implementation and this status update. PR #43 (`arena/b5a81c9e`) carries the 3.5.2 runner pipeline (D-037 after merge with main; earlier D-035/D-036) onto main.

## Main status at merge b5dc99e (retained)
# Status

- Phase: 5 — Terrain and water, in progress. Phases 1 (1.5), 2 (2.7), 3 (3.6) and 4 (4.6) are ticked. Phase 5 runs 5.1 to 5.5; ticked on `main`: 5.1.1-5.1.7 (DTM1 spec, grid, writer/reader, round trip, terrain approach notes, heightfield chunk prototype, D-043), 5.2.1-5.2.3 (DEM source, DEM downloaded and clipped on the runner, DEM reader), 5.3.3 (terrain material v1: single-colour rough shaded `StandardMaterial3D` over gradient normals; verified by code read this session, CI step `Terrain material (5.3.3)` green on run 52617987317; picture not viewed) and 5.4.2 (water polygons extracted).
- Last done steps on `main`: 5.3.3 (CI run 52617987317, head 0bd9d9a; scene already carried the material; ci.yml capture step added), 5.4.2 (`tools/data/extract_water.py` + 6 tests; runner run 73 / data-report-73: PASS water, 89 features — PR #89), 5.2.3 (`tools/terrain/dem.py`, 12 tests OK), 5.2.2 (DEM digest on the runner: run 52613191976 / data-report-54, 579x195 = 112905 samples at `post_m=9.13`, heights -5.64..31.63 m, D-044) and 5.1.3-5.1.7. Earlier: 5.1.1-5.2.1, the Phase 5 breakdown, 4.6.1 and 4.6, 3.5.2 and 3.6.
- Next step: 5.2.4 (draw and count the pilot elevation; claimed on PR #79), then 5.3.1 and 5.3.2 (claimed on PR #77), 5.3.3, 5.3.4, 5.4.1, 5.4.3 (draw water from polygons; unblocked by 5.4.2), 5.5.1 and gate 5.5. Godot and DEM-tile Checks come from a runner (D-027/D-039).
- Blockers (exact): see "Blockers" below. No Godot and no display in the sandbox; CI logs, artifacts and release assets are unreadable from here; `download.geofabrik.de` and the NASA Earthdata host are outside the sandbox allowlist.
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0007 (prerelease, cut by session `arena/65490f38` with the terrain tile capture attached; 5.5.1 ticked there).

## Session note — 2026-12-29, `arena/65490f38` (5.5.1 and the terrain capture)

- 5.5.1 was this session's step: `tools/preview_scenes.txt` now lists `scenes/tests/TerrainTest.tscn terrain_tiles`, `tools/capture_previews.sh` builds the DTM1 fixture with `tools/make_test_terrain.py` before capturing and gives the terrain scene 10 frames, and `preview-0007` was tagged on `main` `34b9c75` and verified with `gh release view` (prerelease, seven assets including `terrain_tiles.10.png` at 43001 B and the two 118391 B city captures). The terrain scene's own evidence is the ci run on the same commit: `PASS: TERRAIN TILES tile=T_0_0 vertices=1089 triangles=2048 post_m=14.606` and `PASS: TERRAIN CHUNK … height_m=5.6..23.7`.
- The asset name carries a `.10` because the scene list briefly had a third column and `capture_previews.sh` reads two fields; the column is gone and the release was not deleted (releases are never removed to hide a mistake).
- Earlier in the same session, before `main` finished Phase 4: the DCP1 reader no longer errors on a pack with an empty body (a zero-length body is a valid empty result, PR #98), and the runner measurements behind 4.1.1/4.2.1/4.3.1/4.4.1/4.4.2 and the two rendering faults they exposed are recorded in `docs/LOG.md`.

## Blockers (exact, this session)

1. **Local render impossible.** `tools/get_godot.sh` fails on the asset host, so there is no `tools/bin/godot`, no display and no GPU here; `tools/ready.sh` skips its render sub-check. Every Godot check runs on a runner and is read through check-run annotations (D-012, D-017).
2. **CI logs, artifacts and release assets are unreadable from here.** Results come back through `api.github.com`: check-run annotations, release bodies, PR comments. `tools/data/post_png.py` uses that last channel to bring a rendered PNG back as base64 text, which is how renders are now judged from a session.
3. **The data host is unreachable.** `download.geofabrik.de` returns 000; step 1.2.2 is closed on the runner's measurement (D-021).

## Pending, needs the platform
- Pending, needs the platform (5.3.1): run `python3 tools/terrain/compile.py --pilot` on the data runner after `data/clean/pilot_dem.json` exists; the sandbox cannot fetch the run artifact (blob host not on allowlist).


- Godot 4.4.1 binary in this sandbox: `release-assets.githubusercontent.com:443` fails SSL (curl 35). Needed for local renders. Issues #3, #11. Recorded in `docs/SANDBOX.md` (main).
- Pending, needs the platform: the GitHub Actions API returned HTTP 403 (rate limit, user 275679738) from about 20:45 UTC on 2026-12-29. PR #16 (`arena/f0ca2010`, LOG-only diff vs main) cannot be merged until its CI run for head `31327a1` can be read. Request: lift the rate limit for the Actions runs endpoint, or re-run `gh run list --branch arena/f0ca2010-grand-theft-auto-capital-city`.

## Session f69bd247 (2026-12-29) — what changed, what is blocked

- Merged to main: PR #35 (merge commit c8536b6). CI green on its exact head 54c443e (`ci` and `data-pilot` success; `ready` job annotations read via api.github.com: OriginTest, KeepNearTest, PackIndexTest PASS; reader test PASS; parity OK). A later head 5057e11 and 27b8be1 also had `ci` and `data-pilot` success.
- Step 1.2.2 evidence: data-pilot run 52601416915 on commit 3364bc5 (`data-report-20`): sha256 `d20944f7…508d6`, 21155355 bytes (D-033). The byte line is still only on this branch's workflow edit, merged in c8536b6.
- Issues closed with evidence: #2 (workflows exist), #6 (PR flow works), #12 (`ready.sh` accepts `arena/*`). Comments left on #3, #11 (render still not local; CI annotations show Godot tests PASS) and #19.
- Link/path check over `docs/` and `backlog/`: 0 broken markdown links. 23 backtick paths do not exist: generated (`out/`, `data/`, `reports/`, `tools/bin/`), planned (`game/render/`, `game/play/`), or created by CI (`out/packs/test/P_2_1.dcp`). Nothing fixed because nothing was broken.

## Blocked steps (exact reason, not ticked)

- **4.4.2** buildings render: the Check is a Godot render, and no local Godot exists (curl 35); CI PASS lines are the evidence route (D-027). 4.4.1 ticked that way via PR #42.
- **4.5.1** frame check file: needs a Godot run of 300 frames; no Godot here.
- **4.6.1** publish the streamed city: needs 4.4.2 first, then a preview tag on main.
- Gate 4.6: open until 4.4.2–4.6.1 are ticked. (3.5.2 and 4.4.1, previously listed here, are done: 3.5.2 on real runner packs in PR #43, 4.4.1 in PR #42; gate 3.6 passed.)

## Session note — 2026-12-29, `arena/ac761902` (log and blocker record)

- This session: 0.3.2, 0.3.3, 0.4.1, 0.4.4 re-checked; 1.2.2 closed through the runner (D-021, run 52598055001); 1.5 gate ticked; 2.x and 3.x work here duplicated main's canonical files, so this branch's copies were dropped and its LOG lines kept (see the NOTE lines in `docs/LOG.md`). PRs #22, #30, #41 and #45 merged; each CI run was read on its exact head.
- Pending, needs the platform (not the owner): Godot 4.4.1 cannot be downloaded in the sandbox (`release-assets.githubusercontent.com` and `objects.githubusercontent.com` refuse TLS). Any render, Godot test scene or parity run must come from CI on `main`.
- Open, not fixed: the layout bug in the first synthetic preview (content in the top-left of the canvas) was in a file this branch dropped; main's `tools/pack/preview.py` has not been checked for the same issue.
- On the record, no change made: the grid method. Main's 2.2.1 grid is 8 cells (lon/lat-aligned 4 by 2). A UTM-aligned 1 km grid that keeps every cell touching the box gives 15 cells (measured here: box area 9.36 km², clipped overlaps sum to the box area).

## Session note — 2026-12-29, `arena/eb19f094` (3.5.2 and gate 3.6)

- 3.5.2: drew `out/preview/pilot_packs.png` here with the four pipeline commands (compile: 8 packs, 3 roads, 3 buildings, synthetic D-016), opened it (8 cells, blue road polylines, three salmon building squares, four empty cells), read the real per-cell counts from release `data-report-22` (roads 577-1707, buildings 86-1389, `empty cells: none (0 of 8)`), and published `preview-0003` from main `012865d` (preview-release run 52604256330, success; assets main.png 96981 B, reader_test.png 32837 B, pilot_packs.png 4542 B, preview-bundle.zip 195865 B).
- Gate 3.6 ticked on `grep -c "\[ \] \*\*3\.[1-5]" backlog/BACKLOG.md` = 0. STATUS says Phase 4 in progress, not Phase 5: the gate text was written before any Phase 4 work existed, and 4.4.2, 4.5.1, 4.6.1 and gate 4.6 are still open (D-035).
- The picture in the release was not re-downloaded here (release-assets host EOF); the asset is 4542 B, the same size as the file opened in this session.

## Session note — 2026-12-29, `arena/eb19f094` (4.6.1 and gate 4.6)

- 4.6.1: `tools/preview_scenes.txt` lists `scenes/PilotStreamed.tscn` twice (`roads`, `buildings`). Published `preview-0005` from main `347c30b` (preview-release run 52606488232, success): roads.png 80938 B, buildings.png 80938 B, pilot_packs.png 4542 B, reader_test.png 32837 B, main.png 96981 B, preview-bundle.zip 210689 B. Both PNGs are the same scene captured twice, so they are the same view; the file says so.
- 4.6: gate grep `grep -c "\[ \] \*\*4\.[1-6]" backlog/BACKLOG.md` printed 1 before the gate box was ticked and 0 after; both runs are in this session.
- Not verified: the release PNGs were never downloaded in the sandbox (release-assets host EOF, docs/SANDBOX.md). The picture contents are unchecked here; `ci` on this branch does report `PASS: ROADS` and `PASS: BUILDINGS` for the same scene on the runner.

## Session note — 2026-12-29, `arena/eb19f094` (Phase 5 breakdown and 5.1.1-5.1.4)

- Wrote the Phase 5 breakdown (terrain and water) in `backlog/BACKLOG.md`: 5.1 the height tile format, 5.2 elevation from real data, 5.3 the ground mesh, 5.4 water, 5.5 the gate. The backlog's own rule is that a phase is written when the phase before it passes its gate, and gate 4.6 passed.
- 5.1.1 `docs/tech/TERRAIN.md` (DTM1: 512 m tiles, 33 x 33 int16 decimetre samples, zlib body, JSON header). 5.1.2 `tools/terrain/grid.py` -> `config/terrain_grid.csv`, 40 tiles at 467.9 m x 497.6 m. 5.1.3 `tools/terrain/dtm.py` (writer and reader). 5.1.4 `tools/tests/test_dtm.py`: 6 tests OK here.
- Untouched on purpose: the height source download (5.2.2) needs the network and belongs on the runner; no terrain mesh exists yet, so nothing here is viewable and no preview was published for Phase 5.

Nothing that the owner must do on GitHub: sessions own merges. Two platform asks are recorded so they are not lost: allow-list `download.geofabrik.de`, `release-assets.githubusercontent.com` and the Actions artifact host; and a GPU or a display on the machine that runs `tools/ready.sh` so Forward+ look decisions (D-010) can be judged rather than smoke-tested.

## Session note — 2026-12-29, `arena/d84f2f50` (Phase 5 v2 sync, D-042 supersession)

## Session note — 2026-12-29, `arena/eb19f094` (Phase 2 adoption, D-030, D-031)
- This session worked the Phase 2 steps (2.1.1 to 2.7) on its own branch, adopting the DCP1 files PR #21/#26 held. Their Checks were run here (Python) or on `ci` run 52601836202 at head `41052f2` (`PARITY OK`, `GODOT READER: PARITY OK`, `reader test: PASS`, negative control rejected a corrupted expectation).
- While that branch was open, PR #9 merged the same files to `main` (`d49e594`). A `git diff` of the twelve Phase 2 paths showed identical content and only file-mode differences, so `main`'s copies are kept and this branch adds only what `main` does not have: the reader scene in `tools/preview_scenes.txt` and the DCP1 fixture build in `tools/capture_previews.sh` (D-030, D-031).
- Effect: a pack preview built from a `preview-NNNN` tag now carries `reader_test.png` next to `main.png`. The picture itself has not been opened in the sandbox (workflow artifacts and release assets are unreachable, `docs/SANDBOX.md`).
- Decision numbering: this branch's D-025/D-026 collided with main's after the PR #9 merge and are renumbered D-030/D-031, with the renumbering logged (`tools/log.sh DECISION`).
## Session note — 2026-12-29, `arena/1d331cf8` (PR #31 reconciliation, D-033)
- This session adopted PR #25 through its own branch, re-ran the Phase 2/3 Python checks here (writer/round-trip/fusion/compile/preview OK; pack picture looked at — 4 of 8 synthetic cells empty, so 3.5.2 stays unticked), and fixed the PackIndexTest centre gap and OriginTest placement on its branch (CI run 52602214550 at `1df6bb0`: all three streaming tests PASS).
- While PR #31 was open, main merged PR #9 and PR #32 with the same work (including equivalent bounds and OriginTest fixes). PR #31 is therefore reconciled onto the new main: main's copies stay canonical (D-030 precedent, D-033); this branch keeps only `tools/data/largest.py` + `cell_counts.py` diagnostics and their `data-pilot.yml` steps, the synthetic pack plot in `preview-release.yml`, the extra `source_downloads.md` row, the `0.4.3a` backlog placement in the Phase 0 section, and `BOUNDS_VERSION` + `test_pack_bounds.py` in the pack compiler.
- Blockers carried from above still apply: no local Godot/render in the sandbox (CI evidence only), and real pilot packs are not compiled anywhere yet (3.5.2, gate 3.6 open). Next step remains 4.4.1 after 3.5.2, in backlog order.
## Session note — 2026-12-29, `arena/91231518` (Phase 2 spec, superseded by main)
- This session wrote 2.1.1 and 2.1.2 (`docs/tech/DCP1.md`) on its own branch. Before the PR (#37) could merge, main merged PR #9/#23/#30/#31/#40 which carry the canonical `docs/tech/DCP1.md` (section 4 road/building field tables; `grep -c "| " docs/tech/DCP1.md` prints 50) plus `tools/pack/*`, `game/world/streaming/*` and ticks for all of 2.1.1–2.7.
- Resolution: main's copies are kept canonical (same precedent as D-030/D-033); both sides' LOG lines are kept. This branch's DCP1.md text is not carried over.
## Session cd4a25e8 note (4.4.1, PR #42)
- Main (`c8536b6`, PR #35/#37) landed its own PilotStreamed/road_mesh copies, but its `pilot_streamed.gd` calls `PackIndex.pack_ids()` and `PackIndex.pack_path()`, which do not exist in main's `pack_index.gd` (only `packs`, `ids_at`, `ids_near`, `distance_to_pack_mm`, `load_manifest`), and its scene was not exercised by CI. PR #42 therefore keeps this session's CI-proven versions of `road_mesh.gd`, `pilot_streamed.gd`, `PilotStreamed.tscn` (CI run 52603433858 on `00c360c`: `PASS: ROADS packs=2 roads=2 vertices=12`), plus main's new `building_mesh.gd` for step 4.4.2. The roads.png picture itself was not viewed by this session (release-asset host unreachable here); PASS/screenshot-saved lines are the CI evidence.
## Session note — 2026-12-29, `arena/b5a81c9e` (3.5.2 real packs, D-036)
- `data-pilot.yml` now also fuses, compiles, verifies and draws the real pilot packs on the runner. Run 39 (run id 52603741209, head `0907a97`, PR #43): all steps PASS; fuse 10739 roads / 3927 buildings; compile 8 packs, 10554 roads, 3841 buildings, synthetic false; verify "8 packs OK"; preview "empty cells: none". Release body (data-report-39) carries per-pack counts: every pack has roads and buildings (fewest: P_0_0 543 roads, P_1_0 84 buildings).
- The pack picture came back as base64 PR-comment chunks, was decoded (78875 bytes, matching the release asset size) and opened this session: a dense grey road network across all 8 cells, beige (OSM-height) and red (PROC-height) building footprints, the south-west parkland cell mostly open with road/path outlines and few buildings. That is a description of the Python-drawn `preview.py` picture, not a Godot render.
- Counts note: compile counts are 185 roads / 86 buildings below the fuse counts. In the code read this session, `pack_for()` returns `UNASSIGNED` for a centroid outside the grid and the compiler only writes grid packs, so edge features can be dropped from packs; not investigated further in this step.
- While this PR was open, main merged PR #42 (4.4.1 ticked from its CI PASS lines) and PR #41; this branch merged main `f2f17fd` in and kept both sides' LOG lines. D-034 is main's 1.2.2 byte-count entry (PR #35); this session's decision is D-035.
## Session note — 2026-12-29, `arena/d84f2f50` (Phase 5 elevation pipeline, reconciled)
- Sync (same session, to main `98663e3`, PRs #52/#56): main ticked 3.5.2 + gate 3.6 (PR #43, runner real packs) — the "3.5.2 open" wording in my earlier note is superseded. Main also landed its own 4.4.2/4.5.1 implementations and the 4.6.1 preview prep (PR #52); this branch's parallel BenchFrames/buildings_node copies are dropped, main's kept canonical (D-030 precedent). Kept from this branch: LOG lines (union), D-040/D-041 (renumbered), STATUS notes, `test_plot_writes_real_png`. Next: 4.6.1 — a `preview-0004` tag exists on the remote (per the PR #52 session's 20:17 START, to be made after its merge); verifying its target and release next, tick only from read-back.
- Update (same session): 4.6.1 ticked from read-back of the `preview-0004` release (tag on `c02aa47`, prep `d4fea4b` landed via PR #52; assets include `roads.png` + `buildings.png`). PNG contents not opened in this sandbox (asset host unreachable); existence and asset list verified via the Releases API.
- Update (same session): **PHASE 4 GATE (4.6) passed** — 4.1.1–4.6.1 ticked (synthetic packs via CI evidence, D-016/D-027, plus 4.6.1 by preview-0004 release read-back); STATUS head moved to Phase 5. Next backlog work: break down Phase 5 (Terrain and water), which the backlog says is written when the previous gate passes.
- Sync (same session, to main `d075fa3`, PR #49): LOG union-merged (0 lines lost either side); STATUS head kept main's text with this session's Phase 5 edits re-applied; 4.6.1/4.6 ticks from this branch preserved for PR #10.
- Update (same session): Phase 5 broken down in `backlog/BACKLOG.md` (step 5.0): 5.1 elevation data (source pick, runner checksum, sampling, DCP1 schema bump), 5.2 terrain mesh (D-009 spike, chunked mesh, triplanar material), 5.3 water records + mesh, 5.4 preview + gate. Every step traces to `docs/ARCHITECTURE.md`, D-009, `docs/tech/DCP1.md` section 6, or `docs/TECHNIQUES.md` on main. Next: 5.1.1.
- Sync (same session, to main `ea5f096`): this branch's Phase 5 ran under its own step numbering (source/download/sampling/DCP1 schema 2, commits b5926d8..b927616); reconciled onto main's canonical breakdown (PR #67): main's backlog/DECISIONS/STATUS taken, branch decisions renumbered D-042–D-045, D-046 records dc_dem filling 5.2.1/5.2.2 in place of the SRTM prescription, D-047 decides 5.3.1 (DCP1 elevation records over sidecar). Ticks added with substitution notes: 5.2.1, 5.2.2, 5.2.3, 5.3.1, 5.3.2, 5.3.3. Still open: 5.1.2 (prototype chunk in CI), 5.1.3 (decide builder, supersedes D-009), 5.2.4 (draw/count pilot elevation). Next step: 5.1.2.
- Sync to main `36875ec` (PR #69 Phase 5 v2, D-042/D-043): main's DTM1 decision supersedes this branch's DCP1 schema-2 elevation (branch D-048/D-049 marked superseded); pack cluster (dcp1.py/compile.py/reader/ci.yml) reverted to main's schema-1 versions, backlog/DECISIONS/STATUS take main's structure, LOG sorted-union (0 lost). Kept from this branch: tools/data/elevation.py DEM reader core (LZW+TN3, ground-truth-fixture tested) + tests, the dc_dem tile digest folded into `usgs_dem` (tile corrected n39w078 -> n38w077), test_plot_writes_real_png.
- DEM reader saga (same session): first real-tile read failed on data-pilot run 52609544613 (data-report-48) - the tile is LZW (compression 5); reader gained a TIFF LZW decoder and the canonical TN3 predictor-3 (cumulative over concatenated MSB planes), validated against tifffile/imagecodecs fixtures. First successful real-tile read still pending a runner run that can be read back (GitHub API rate limit hit 2026-12-29 ~20:54 UTC). Next step: 5.2.2 (runner download already recorded; clip via tools/terrain/extract_dem.py).

## Session note — 2026-12-29, `arena/d84f2f50` (sync to main c2b9c74, Phase 5 v3)

- Sync to main `c2b9c74`: main's sessions landed the whole v2 5.2.x chain (extract_dem/dem/plot_dem, rasterio on runner) and 5.3.x/5.4.x while this branch was on 5.2.2 - main's versions taken canonical (same usgs_dem digest 8c67738d..., recorded independently from run#54), this branch's parallel extract_dem.py superseded. Kept: tools/data/elevation.py (stdlib TIFF reader: LZW + tiled TN3, ground-truth fixtures), renumbered decisions D-046–D-051, LOG union (0 lost). Remaining open on main: 5.4.3 tick (implementation merged, needs CI PASS: WATER on exact head) and the 5.5 gate.
