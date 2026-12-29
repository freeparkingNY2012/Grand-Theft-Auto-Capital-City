- Phase: 5 — Terrain and water (to be written when we get there). Phase 4 gate (4.6) passed 2026-12-29. Phase 1 gate (1.5), Phase 2 gate (2.7) and Phase 3 gate (3.6) passed (3.6 ticked right after 3.5.2 in the same PR #43). Phase 4 steps 4.1.1–4.6.1 are ticked (synthetic packs via CI evidence, D-016/D-027; 4.6.1 by preview-0004 release read-back).
- Last done steps: 3.5.2 (real pilot packs compiled on the data-pilot runner, run 52603741209 on `0907a97`; picture opened, every pack non-empty; data-report-39) and 4.4.1 (PR #42, CI run 52603433858 on `00c360c`, `PASS: ROADS packs=2 roads=2 vertices=12`).
- Next steps: Phase 5 (Terrain and water) — not yet broken down; per the backlog it is written when the previous gate passes, which is now. No Phase 4 work remains open.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main). PR #43 (`arena/b5a81c9e`) carries the 3.5.2 runner pipeline (D-037 after merge with main; earlier D-035/D-036) onto main.
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU.
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0002 (pre-existing game-render pre-release; not created by this session). Latest data report: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-39 (carries the real `pilot_packs.png` and pack manifest).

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

## Session note — 2026-12-29, `arena/d84f2f50` (sync to 259ff39; 4.5.1 frame check)

- Synced to `main` `259ff39` (PRs #36/#47/#48): main's DECISIONS/STATUS/BACKLOG/code kept canonical, LOG union-merged (both sides' lines kept); this branch's D-035 renumbered **D-037** because main took D-035/D-036 meanwhile. PR #10 remains open; merge attempted only with CI green on an exact head that contains current main, else logged and work continues.
- 4.5.1 in progress here: `BenchFrames` measures 300 steady frames of `PilotStreamed` (synthetic packs, D-016) after the build reports PASS, in CI at the documented `--resolution 640x360` sandbox config. Ticked only from the CI `frame_check` annotation on the exact head (worst measured frame < 50 ms).
- Blockers: no Godot/xvfb-run in this sandbox (all renders via CI annotations, D-017/D-027); 3.5.2 still open (real pilot packs from the runner; `preview-0003` exists but its picture was not viewed here); 4.4.2 previous claims' branches are gone from the remote — next after 4.5.1, with a fresh START claim.
- Update (same session): 4.4.2 ticked from CI run 162782921068 on `40064da` (`PASS: BUILDINGS packs=2 buildings=2 vertices=51`; `building_mesh.gd` north fixed to −Z to match `road_mesh.gd`, extruded on worker threads via new `buildings_node.gd`). 4.5.1 ticked from the same run's `frame_check` annotation (`worst_ms=34 avg_ms=22.19 frames=300`, 640x360) per D-038; the earlier 66 ms sample (`4c7a5e8`) stays recorded in `docs/LOG.md`. Next: 4.6.1.
- Sync (same session, to main `98663e3`, PRs #52/#56): main ticked 3.5.2 + gate 3.6 (PR #43, runner real packs) — the "3.5.2 open" wording in my earlier note is superseded. Main also landed its own 4.4.2/4.5.1 implementations and the 4.6.1 preview prep (PR #52); this branch's parallel BenchFrames/buildings_node copies are dropped, main's kept canonical (D-030 precedent). Kept from this branch: LOG lines (union), D-040/D-041 (renumbered), STATUS notes, `test_plot_writes_real_png`. Next: 4.6.1 — a `preview-0004` tag exists on the remote (per the PR #52 session's 20:17 START, to be made after its merge); verifying its target and release next, tick only from read-back.
- Update (same session): 4.6.1 ticked from read-back of the `preview-0004` release (tag on `c02aa47`, prep `d4fea4b` landed via PR #52; assets include `roads.png` + `buildings.png`). PNG contents not opened in this sandbox (asset host unreachable); existence and asset list verified via the Releases API.
- Update (same session): **PHASE 4 GATE (4.6) passed** — 4.1.1–4.6.1 ticked (synthetic packs via CI evidence, D-016/D-027, plus 4.6.1 by preview-0004 release read-back); STATUS head moved to Phase 5. Next backlog work: break down Phase 5 (Terrain and water), which the backlog says is written when the previous gate passes.
