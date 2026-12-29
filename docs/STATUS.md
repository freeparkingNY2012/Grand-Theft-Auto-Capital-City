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

- **BLOCKED 2026-12-29 21:38 UTC — CI cannot start any job.** Every run after about 21:37 UTC fails in ~5 s on every branch and on `main`. The check-run annotation, read through `api.github.com` on this session's head `33cdb31` and on `main`'s run `52619295938`, reads: "The job was not started because recent account payments have failed or your spending limit needs to be increased. Please check the 'Billing & plans' section in your settings". `main`'s run `52618779595` at 21:35:11Z was `success`, so this is a cliff. Consequences: no Godot render or `PASS:` line can be produced, so no step whose Check needs a runner can be ticked; no `data-pilot` means no OSM/DEM download and no `data-report-<run>`. **PR #99 is open and cannot merge until checks can pass again** (never merge over a failing check). Issue #121. Only the account's billing can clear this; nothing in the repo can.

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

## Session note — 2026-12-29, `arena/590bb173` (steps 3.7 and 5.4.3, picture read-back)

- **3.7** (issue #73, option 1, D-045): `tools/fuse/run.py` and `tools/pack/compile.py` count and print the records the pack grid drops, the counts go into `manifest.json` and the data-report body, and `tools/tests/test_unassigned.py` (10 tests) pins it. Options 2 and 3 (assign by intersection, clip to the cell) stay open.
- **5.4.3** (water from polygons), taken over from session `2ad51e98`'s `BLOCKED` claim: `game/world/water/water_mesh.gd`, `tools/water/project.py`, `tools/make_test_water.py`, a `ci.yml` step that builds the D-016 fixture, and the `Water` node in `PilotStreamed`. Check: `PASS: WATER polygons=3 vertices=12 source=test.json` on CI run 52617164803 (head 1da7e69, success). The picture `out/preview/water.png` was posted back as base64 by `ci.yml`, fetched with `tools/data/get_png.py` (107241 bytes, 1280x720) and opened: two flat dark-navy quads on the blue-grey ground plane, the right one carrying the salmon building patch at its top edge, no transparency or shine visible. Water is at 0 m because the clean polygons carry no height, and hole rings are not subtracted.
- **`tools/data/get_png.py`** (new, with tests) joins the base64 PNG chunks `post_png.py` posts into a pull request back into a file and prints bytes, pixels and sha256; a picture posted again by a later run uses the newest part. This is how a Check that needs a picture can be answered from a session without a GPU.
- **5.3.4 and 5.4.1 landed on `main` while this branch waited** (PR #108): the streamed scene now builds DTM1 terrain under the city and draws a flat sea-level plane. Merging them into this branch (commit `289ed4c`) kept both implementations in `pilot_streamed.gd`: the terrain code and camera as `main` wrote it, the 5.4.3 polygon request as this branch wrote it, and the 5.4.1 plane demoted to a fallback used **only when neither `out/water/pilot.json` nor `out/water/test.json` exists** — the HUD line names which of the two ran, and `PASS: WATER` is still printed only by the polygon path. The union of both is not drawn: whole-area plane plus outlines in the same picture would veil the streets for no gain. `ci.yml` keeps both render steps for now (terrain 5.3.4 and water 5.4.3 each ~1 min of runner time); folding them into one render waits for a green run to compare.
- **PR #99** carries all of this; PR #90 (5.2.3) was merged from this session with `gh pr merge 90` after reading its checks on the exact head `b2a4d2d`.
