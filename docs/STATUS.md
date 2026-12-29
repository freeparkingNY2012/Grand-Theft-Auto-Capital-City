- Phase: 3 — The offline compiler, in progress on synthetic data. Phase 1 gate (1.5) and Phase 2 gate (2.7) passed; Phase 3 gate (3.6) NOT passed (3.5.2 open). Phase 4 steps 4.1.1–4.3.1 are ticked on synthetic packs via CI evidence (D-016, D-027).
- Last done steps: 3.4.1, 3.4.2, 3.5.1 (synthetic compile/verify/preview re-run this session on the merged tree) and 4.1.1, 4.2.1, 4.3.1 (CI run 52601531892 on commit 7d537c8; game/pack code byte-identical in the merged tree).
- Next steps: 3.5.2 with real pilot packs from the runner (preview pending, see Blockers), then 4.4.1 (road ribbons).
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main). PR #9 is merged (`d49e594`) and PR #32 (`9d51a82`); PR #31 (`arena/1d331cf8`) is reconciled onto that main and adds only its unique pieces (D-033).
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU.
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (pre-existing game-render pre-release; not created by this session).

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

## Session f69bd247 (2026-12-29) — what changed, what is blocked

- Merged to main: PR #35 (merge commit c8536b6). CI green on its exact head 54c443e (`ci` and `data-pilot` success; `ready` job annotations read via api.github.com: OriginTest, KeepNearTest, PackIndexTest PASS; reader test PASS; parity OK). A later head 5057e11 and 27b8be1 also had `ci` and `data-pilot` success.
- Step 1.2.2 evidence: data-pilot run 52601416915 on commit 3364bc5 (`data-report-20`): sha256 `d20944f7…508d6`, 21155355 bytes (D-033). The byte line is still only on this branch's workflow edit, merged in c8536b6.
- Issues closed with evidence: #2 (workflows exist), #6 (PR flow works), #12 (`ready.sh` accepts `arena/*`). Comments left on #3, #11 (render still not local; CI annotations show Godot tests PASS) and #19.
- Link/path check over `docs/` and `backlog/`: 0 broken markdown links. 23 backtick paths do not exist: generated (`out/`, `data/`, `reports/`, `tools/bin/`), planned (`game/render/`, `game/play/`), or created by CI (`out/packs/test/P_2_1.dcp`). Nothing fixed because nothing was broken.

## Blocked steps (exact reason, not ticked)

- **3.5.2** look at the real pilot pack preview and publish: needs pack files built from the real pilot data. Only the runner has that data, and `data-pilot.yml` does not compile packs. Log: `BLOCKED 3.5.2`.
- **4.4.1, 4.4.2** roads and buildings render: the Check is a Godot render, and no local Godot exists (curl 35). CI renders the scene but the PNG is not readable from here. Log: `BLOCKED 4.4.1`, `BLOCKED 4.4.2`.
- **4.5.1** frame check file: needs a Godot run of 300 frames; no Godot here. Log: `BLOCKED 4.5.1`.
- **4.6.1** publish the streamed city: needs 4.4.x first, then a preview tag (owner-only per D-014/D-015). Log: `BLOCKED 4.6.1`.
- Gates 3.6, 4.6: open until the steps above are ticked.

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
