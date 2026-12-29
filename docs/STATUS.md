- Phase: 4 complete — PHASE 4 GATE (4.6) passed this session. Phases 1 (1.5), 2 (2.7), 3 (3.6) and 4 (4.6) are all ticked. Phase 5 (terrain and water) is not broken down in backlog/BACKLOG.md yet; writing that breakdown is the next work, per the backlog's own note that a phase is written when the phase before it passes its gate.
- Last done steps: 4.6.1 (streamed city published) and 4.6 (PHASE 4 GATE). Earlier this session: 3.5.2 (pack picture), 3.6 (PHASE 3 GATE), 2.1.1-2.7 (adopted onto the main line, then superseded by PR #9's identical copies, D-030/D-031).
- Next step: write the Phase 5 breakdown in `backlog/BACKLOG.md` (terrain and water, subphases, steps, checks) — the backlog has no Phase 5 step to take yet.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main). PR #43 (`arena/b5a81c9e`) carries the 3.5.2 runner pipeline (D-037 after merge with main; earlier D-035/D-036) onto main.
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU.
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0005 (this session, from main `347c30b`: main.png, reader_test.png, pilot_packs.png, roads.png, buildings.png, preview-bundle.zip)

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

## Pending, needs the platform

- Sandbox host access to `release-assets.githubusercontent.com` (Godot download) and `xvfb-run`: both unreachable/missing here (issues #3, #11; `tools/get_godot.sh` this session: `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL`), so Godot renders run only on CI and come back as text/PASS lines. No owner action on GitHub can change this; recorded here so it is not lost.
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

## Pending, needs the platform

- Godot 4.4.1 binary in this sandbox: `release-assets.githubusercontent.com:443` fails SSL (curl 35). Needed for local renders. Issues #3, #11. Recorded in `docs/SANDBOX.md` (main).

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


## Session note — 2026-12-29, `arena/0272ff8c` (merge-main reconciliation)

- Sandbox HEAD had been reset to base `83b7f59` with this branch's files uncommitted; tree matched pushed branch tip `0b3269e` exactly, so HEAD was restored to that pushed commit (no history change vs remote).
- Merged `origin/main` (tip `5aaad4f` at merge time) into this branch: main's canonical copies kept for every overlapping file (add/add conflicts resolved --theirs, D-030 precedent), LOG unioned, STATUS taken from main. This branch's duplicate `test_pack_manifest.py` was dropped (main's `test_pack_bounds.py` covers manifest bounds; main manifest format differs). Canonical synthetic route re-ran OK here: `tools/synthetic/clean_geojson.py` -> fuse -> compile -> verify "8 packs OK".
- Decision numbers: main's D-012..D-041+ are canonical; this branch's D-012/D-013/D-014/D-017 map onto main D-013/D-014/D-015/D-012 (logged earlier), D-016 synthetic topic already exists on main as D-016. No decision text added by this merge.
- Phase 5 breakdown deliberately NOT written here: open PRs #67, #68, #69, #70, #72 already carry claimed Phase 5 breakdowns (claim rule — do not duplicate).
- PR #5: left open unless CI is green on its exact head and it is mergeable (checked this session after push); see LOG NOTE 0.4.3 lines.

## Update — 2026-12-29 late, `arena/0272ff8c` (PR #5 state)

- Merged main twice this session (to `5aaad4f`, then `a148572`); overlapping files resolved to main canonical copies, duplicate test scripts dropped. PR #5 diff vs main was down to LOG + STATUS only and temporarily MERGEABLE.
- CI on exact head `2468fb7`: run 52608365092 completed success (`ready` green). Before merging, main advanced to `8ab5a4c` (PR #74: Phase 5 already progressing, 5.1.1 ticked) and PR #5 flipped to CONFLICTING. Left OPEN per instruction (merge only on green exact head + mergeable); this note's commit is a new head, so the green run above does not cover it.
- Next session: merge current `origin/main` (LOG union, main backlog/STATUS win), rerun `tools/ready.sh`, push, wait for CI green on that exact head + MERGEABLE, then `gh pr merge 5 --merge`. Phase 5 breakdown itself is already on main (PR #67) and 5.1.1 ticked (PR #74) — take the next unticked Phase 5 step from merged backlog after checking remote START claims.
