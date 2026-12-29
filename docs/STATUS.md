# Status

- Phase: 5 — Terrain and water. Gates 0.5, 1.5, 2.7, 3.6 and 4.6 are ticked. Ticked on `main`: 5.1.1–5.1.7, 5.2.1–5.2.3, 5.3.2, 5.4.2 and 5.4.3. Open: 5.2.4, 5.3.1, 5.3.3, 5.3.4, 5.4.1, 5.5.1 and the 5.5 gate.
- Last done step: 5.4.3 — water drawn from the polygons (taken over from a `BLOCKED` claim): `game/world/water/water_mesh.gd` fans each ring into one `ArrayMesh` on a worker thread at 0 m, `tools/water/project.py` projects the 5.4.2 GeoJSON to EPSG:32618 mm, `tools/make_test_water.py` is the D-016 fixture CI uses, `ci.yml` captures `out/preview/water.png` and prints `PASS: WATER`. Before that: 3.7 — the pack grid's loss is counted and printed (issue #73, option 1, D-045): `tools/fuse/run.py` prints `run: unassigned: N roads, M buildings …`, `tools/pack/compile.py` prints `compile: dropped …` and writes `dropped` into `manifest.json`, `tools/data/make_report.py` puts the number in the data-report body; new `tools/tests/test_unassigned.py` (10 tests). Also on `main` from other sessions: 5.4.2 (water polygons extracted; fixture test OK, runner data-pilot run 73 / `data-report-73`: PASS water, 89 features) and 5.2.3 — DEM reader `tools/terrain/dem.py` + `tools/tests/test_dem.py`, merged to `main` in PR #90 (merge commit `01df3c4`). CI was green on the exact head `b2a4d2d` (`ci` and `data-pilot` both success, read with `gh run view` this session); the step's Check `python3 -m unittest tools/tests/test_dem.py` printed `Ran 12 tests ... OK` in a worktree of that head this session.
- Next step: 5.3.4 (ground under the streamed city) — unclaimed and now possible, because 5.3.2's `Heightfield.read_dtm` / `PASS: TERRAIN TILES` path is on `main`; then 5.4.1 (sea-level plane for where there are no polygons), 5.5.1 (terrain preview) and the 5.5 gate. 5.2.4 / 5.3.1 / 5.3.3 are held (below).
- Blockers: none in the repo. Session-level, exact: no Godot in this sandbox (`tools/ready.sh` prints `skipped: no Godot at tools/bin/godot`), so Godot Checks run on CI and their PASS lines are read through check-run annotations (D-027); `download.geofabrik.de` and the USGS host are unreachable here, so data work runs on the runner (D-012/D-021).
- Latest preview release: `preview-0006` (tag on `36875ec`, published 2026-12-29 20:56 UTC, 6 assets). Read this session with `gh api repos/:owner/:repo/releases`.

## Steps in flight (claims, re-read at 21:35 UTC on 2026-12-29)

Read from `docs/LOG.md` on `main` and on every `arena/*` branch (`git show <branch>:docs/LOG.md`). A step with a `START` line and no `DONE` is taken; a `BLOCKED` line opens it to takeover.

- **5.2.4** (draw and count the pilot elevation) — two holders: session `0272ff8c` has a `DONE` for it on a synthetic fixture only (PR #5, which cannot merge as it stands) and session `8d5546ab` has a `START` with no `DONE` (PR #77). Nothing is merged.
- **5.3.1** (compile DTM1 tiles) — same two sessions, same position: `DONE` on a fixture in `0272ff8c`, `START` only in `8d5546ab`.
- **5.3.2** (terrain chunk meshes) — landed on `main` while this session ran (PR #77 family: `game/scripts/tests/terrain_test.gd`, `Heightfield.read_dtm`, `tools/make_test_terrain.py`, `PASS: TERRAIN TILES`), and the backlog box is ticked there.
- **5.3.3** (first material) — session `31023745`, `START` at 21:09 UTC, no `DONE`.
- **5.4.3** (draw the water from polygons) — done by this session on 2026-12-29 as a takeover of session `2ad51e98`'s `BLOCKED` claim; `PASS: WATER` on CI run 52617164803 (head 1da7e69) and the picture was opened (see the LOG line).
- **5.5.1** (publish the terrain preview) — `BLOCKED` on session `2ad51e98` (PR #79). Open to takeover.
- **5.3.4** (ground under the streamed city) needs `game/world/terrain/terrain_mesh.gd` (5.3.2), which is not on `main` yet.
- **Issue #73 options 2 and 3** (assign by intersection, clip to the cell) are open decisions, recorded in D-045; option 1 (count and print the loss) is done as step 3.7.

## What a session can now do that it could not before

- **Read a rendered picture back.** `tools/data/post_png.py` sends a PNG to a session as base64 chunks in a pull-request comment; `tools/data/get_png.py` (added this session) joins the chunks back into a file and prints its byte count, pixel size and sha256. First real use, this session: PR #5's posted picture → `83978` bytes, `1280x720`, sha256 `58ff65e652f3a8d2e8b7bee33182dc7c1d6b77dcb3227cb0bbaa1c7dbad180ae`, opened in the file viewer and described in the session note below. This is how a Check that needs a picture can be answered without a GPU.

## Open, not fixed by this session

- **Issue #73, options 2 and 3** (assign by intersection, or clip to the cell): the centroid rule is unchanged by D-045, so a feature that crosses a cell edge is still in one pack (or none, if its centroid is outside the whole box), and the hole at the box border stays. The counts that show the size of it now print on every run.
- **`tools/preview_scenes.txt`** still lists `scenes/PilotStreamed.tscn` twice (`roads`, `buildings`) and carries no terrain capture; 5.5.1 needs a terrain entry and a `TerrainTest.tscn` capture before a terrain preview can be published.

## Blocked steps, with the exact reason

- None recorded as `BLOCKED` on `main` at the moment. Steps whose Check needs a render are run on CI (D-027), and `get_png.py` brings the picture back, so "no local Godot" no longer blocks a look at a picture.

## Pending, needs the platform
- Pending, needs the platform (5.3.1): run `python3 tools/terrain/compile.py --pilot` on the data runner after `data/clean/pilot_dem.json` exists; the sandbox cannot fetch the run artifact (blob host not on allowlist).


- Godot 4.4.1 in the sandbox: `tools/get_godot.sh` fails on `release-assets.githubusercontent.com` (`curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL`), and `xvfb-run` is absent. Renders therefore run on CI only. `tools/ready.sh` skips its render sub-check here and says so. Issues #3, #11; `docs/SANDBOX.md`.
- Allow-list `download.geofabrik.de`, the USGS DEM host and the release-asset host, so data downloads and release assets could be read from a session. Until then data work runs on the runner (D-012/D-021) and results come back as text on `api.github.com`.
- A GPU or display on the machine that runs `tools/ready.sh`, so Forward+ look decisions (D-010) can be judged rather than smoke-tested.

- Session `arena/149e29a8` (2026-12-29): `tools/get_godot.sh` exited 35 with `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to release-assets.githubusercontent.com:443`; `tools/doctor.sh` exited 2 with `MISS Godot 4.4.x` and `MISS xvfb-run`. Request: allow the Godot asset host and provide `xvfb-run` for local renders; CI remains the render evidence route.
No owner action on GitHub is needed for any of these; they are recorded here so they are not lost.

## Session notes — kept as written, oldest last

### 2026-12-29, session `arena/590bb173` (merge of 5.2.3, picture read-back, STATUS repair)

- Merged PR #90 (5.2.3, DEM reader) with `gh pr merge 90 --merge` after `gh pr checks 90` showed `ready` and `pilot` both `pass` and `gh run view` showed both runs on head `b2a4d2d` (`ci` success, `data-pilot` success). `main` is now `01df3c4`. The PR's own Check was also run here in a detached worktree of that head: `python3 -m unittest tools/tests/test_dem.py` → `Ran 12 tests ... OK`; the whole suite → `Ran 77 tests ... OK (skipped=3)`; `tools/ready.sh` → `READY`.
- Read a render back for the first time in a session: `python3 tools/data/get_png.py --pr 5 --name "roads.png (streamed city, phase 4.4)" --out /tmp/roads_tool.png` wrote `83978` bytes, `1280x720`, sha256 `58ff65e6…80ae`. The scene files on PR #5 (`game/scenes/PilotStreamed.tscn`, `game/scripts/pilot_streamed.gd`, `road_mesh.gd`, `building_mesh.gd`) are byte-identical to `main`'s (checked with `git diff refs/remotes/origin/pr5 origin/main -- <those paths>`, empty), so the picture is `main`'s streamed scene captured by CI. What the picture shows: a 1280x720 frame with green overlay text in the top-left reading `PASS  ROADS`, `packs built: 2`, `roads: 2`, `vertices: 12`; the middle of the frame is a large blue-grey quadrilateral seen in perspective (the ground plane) against a dark brown surround; two very thin dark road ribbons cross it — one nearly horizontal across the lower third, one running from the bottom edge up to the middle so thin it reads as a dotted line; and one small salmon-coloured patch near the centre-right that reads as a building seen from above at an angle. Nothing else is in the frame: no terrain, no water, no sky.
- **3.7** (issue #73, option 1, D-045): `tools/fuse/run.py` and `tools/pack/compile.py` now count and print the records the pack grid drops, the count goes into `manifest.json` and the data-report body, and `tools/tests/test_unassigned.py` (10 tests) pins it. Options 2 and 3 stay open.
- **5.4.3** (water from polygons), taken over from a `BLOCKED` claim: `game/world/water/water_mesh.gd`, `tools/water/project.py`, `tools/make_test_water.py`, a `ci.yml` step and the `Water` node in `PilotStreamed`. `PASS: WATER polygons=3 vertices=12 source=test.json` on CI run 52617164803 (head 1da7e69); the picture came back through `ci.yml`'s base64 post and was opened with `get_png.py` — two flat dark-navy quads on the blue-grey ground, no transparency or shine visible. The water is at 0 m because the clean polygons carry no height, and holes are not subtracted.
- Repaired this file: it had four heading-less lines, then `# Status`, then two `## Pending, needs the platform` sections, a stale Phase 4 block and closed blockers (4.4.x, 4.5.1, 4.6.1) still listed as blocked. It now has one heading, the five lines `docs/COMMUNICATION.md` asks for, then the in-flight claims, the read-back note, the platform asks and the earlier session notes kept as written. No other agent's note was deleted.

### 2026-12-29, session `f69bd247`

- Merged to main: PR #35 (merge commit c8536b6). CI green on its exact head 54c443e (`ci` and `data-pilot` success; `ready` job annotations read via api.github.com: OriginTest, KeepNearTest, PackIndexTest PASS; reader test PASS; parity OK). A later head 5057e11 and 27b8be1 also had `ci` and `data-pilot` success.
- Step 1.2.2 evidence: data-pilot run 52601416915 on commit 3364bc5 (`data-report-20`): sha256 `d20944f7…508d6`, 21155355 bytes (D-033).
- Issues closed with evidence: #2 (workflows exist), #6 (PR flow works), #12 (`ready.sh` accepts `arena/*`). Comments left on #3, #11 (render still not local; CI annotations show Godot tests PASS) and #19.
- Link/path check over `docs/` and `backlog/`: 0 broken markdown links. 23 backtick paths do not exist: generated (`out/`, `data/`, `reports/`, `tools/bin/`), planned (`game/render/`, `game/play/`), or created by CI (`out/packs/test/P_2_1.dcp`). Nothing fixed because nothing was broken.

### 2026-12-29, session `arena/ac761902`

- This session: 0.3.2, 0.3.3, 0.4.1, 0.4.4 re-checked; 1.2.2 closed through the runner (D-021, run 52598055001); 1.5 gate ticked; 2.x and 3.x work here duplicated main's canonical files, so this branch's copies were dropped and its LOG lines kept. PRs #22, #30, #41 and #45 merged; each CI run was read on its exact head.
- Open, not fixed: the layout bug in the first synthetic preview (content in the top-left of the canvas) was in a file this branch dropped; main's `tools/pack/preview.py` has not been checked for the same issue.
- On the record, no change made: the grid method. Main's 2.2.1 grid is 8 cells (lon/lat-aligned 4 by 2). A UTM-aligned 1 km grid that keeps every cell touching the box gives 15 cells (measured here: box area 9.36 km², clipped overlaps sum to the box area).

### 2026-12-29, session `arena/eb19f094` (3.5.2 and gate 3.6)

- 3.5.2: drew `out/preview/pilot_packs.png` here with the four pipeline commands (compile: 8 packs, 3 roads, 3 buildings, synthetic D-016), opened it (8 cells, blue road polylines, three salmon building squares, four empty cells), read the real per-cell counts from release `data-report-22` (roads 577-1707, buildings 86-1389, `empty cells: none (0 of 8)`), and published `preview-0003` from main `012865d` (preview-release run 52604256330, success; assets main.png 96981 B, reader_test.png 32837 B, pilot_packs.png 4542 B, preview-bundle.zip 195865 B).
- Gate 3.6 ticked on `grep -c "\[ \] \*\*3\.[1-5]" backlog/BACKLOG.md` = 0.
- The picture in the release was not re-downloaded here (release-assets host EOF); the asset is 4542 B, the same size as the file opened in this session.

### 2026-12-29, session `arena/eb19f094` (4.6.1 and gate 4.6)

- 4.6.1: `tools/preview_scenes.txt` lists `scenes/PilotStreamed.tscn` twice (`roads`, `buildings`). Published `preview-0005` from main `347c30b` (preview-release run 52606488232, success): roads.png 80938 B, buildings.png 80938 B, pilot_packs.png 4542 B, reader_test.png 32837 B, main.png 96981 B, preview-bundle.zip 210689 B. Both PNGs are the same scene captured twice, so they are the same view; the file says so.
- 4.6: gate grep `grep -c "\[ \] \*\*4\.[1-6]" backlog/BACKLOG.md` printed 1 before the gate box was ticked and 0 after; both runs are in this session.
- Not verified: the release PNGs were never downloaded in the sandbox (release-assets host EOF, docs/SANDBOX.md). `ci` on this branch does report `PASS: ROADS` and `PASS: BUILDINGS` for the same scene on the runner.

### 2026-12-29, session `arena/eb19f094` (Phase 5 breakdown and 5.1.1-5.1.4)

- Wrote the Phase 5 breakdown (terrain and water) in `backlog/BACKLOG.md`: 5.1 the height tile format, 5.2 elevation from real data, 5.3 the ground mesh, 5.4 water, 5.5 the gate. The backlog's own rule is that a phase is written when the phase before it passes its gate, and gate 4.6 passed.
- 5.1.1 `docs/tech/TERRAIN.md` (DTM1: 512 m tiles, 33 x 33 int16 decimetre samples, zlib body, JSON header). 5.1.2 `tools/terrain/grid.py` -> `config/terrain_grid.csv`, 40 tiles at 467.9 m x 497.6 m. 5.1.3 `tools/terrain/dtm.py` (writer and reader). 5.1.4 `tools/tests/test_dtm.py`: 6 tests OK here.
- Untouched on purpose: the height source download (5.2.2) needs the network and belongs on the runner; no terrain mesh exists yet, so nothing here is viewable and no preview was published for Phase 5.
