# Status

- Phase: 3 — The offline compiler, in progress on synthetic data. Phase 1 gate (1.5) and Phase 2 gate (2.7) passed; Phase 3 gate (3.6) NOT passed (3.5.2 open). Phase 4 steps 4.1.1–4.3.1 are ticked on synthetic packs via CI evidence (D-016, D-027).
- Last done steps: 3.4.1, 3.4.2, 3.5.1 (synthetic compile/verify/preview re-run this session on the merged tree) and 4.1.1, 4.2.1, 4.3.1 (CI run 52601531892 on commit 7d537c8; game/pack code byte-identical in the merged tree).
- Next steps: 3.5.2 with real pilot packs from the runner (preview pending, see Blockers), then 4.4.1 (road ribbons).
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main). This session branch merges to main by PR #9 when CI is green on its exact head.
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU.
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (pre-existing game-render pre-release; not created by this session).

## Blockers (exact)

1. **3.5.2 real pilot pack preview pending.** The synthetic pack picture (`out/preview/pilot_packs.png`, opened this session) has 4 empty packs (P_0_1, P_2_0, P_3_0, P_3_1), so "every pack has something in it" cannot be confirmed for the real pilot. Real pilot packs must come from the runner data pipeline (D-012, D-016); the sandbox cannot fetch the extract (`download.geofabrik.de`, issue #4). Step 3.5.2 is not ticked and gate 3.6 (`grep -c "\[ \] \*\*3\.[1-5]"` prints 1) is not passed.
2. **Local Godot render blocked.** No `tools/bin/godot` in this sandbox (checked this session), so `tools/ready.sh` prints the render sub-check as skipped (D-025); renders and Godot scene checks come from CI (`ci.yml` shot.sh steps). Issues #3, #11.
3. **Branch decision numbering.** Merging main 837e78e renumbered this branch's decisions: ready-wording to D-025, gitignore anchor to D-026, ticking-by-runner to D-027, detailed synthetic entry to D-028, merge note D-029. Main's D-001–D-024 stand as written.

## Not done, and why

- 3.5.2 and gate 3.6: not ticked (blocker 1). No pack preview release was published from synthetic data.
- 4.4.1, 4.4.2, 4.5.1, 4.6.1, gate 4.6: not ticked; geometry and frame-check work has not been run/verified this session (`grep -c "\[ \] \*\*4\.[1-6]"` prints 5).
- `tools/data/coverage.py` and `tools/data/plot_pilot.py` have no unit tests in the repo; they ran on the runner (1.4.1, 1.4.2), not here.
- The pack grid writes 8 cells while the accepted D-011 correction measures 10 packs of 1024 m; coordinates in `config/pilot.yaml` are unchanged and the grid discrepancy is recorded in the 2.2.1 DONE line.

## Pending, needs the platform

- From PR #29 (merged to main 98160dc): provide access to the Godot release asset host and `xvfb-run` for local render checks; `tools/get_godot.sh` fails with SSL error (35) to `release-assets.githubusercontent.com:443` and `tools/doctor.sh` reports Godot and xvfb missing. Until then renders come from CI only.
- Nothing else requested. No build or release deletion, retagging, Latest flip or scope change is asked for.

## Verified state read this session

- Merged 1.2.2 Check prints `runner-download-verified`; `python3 tools/data/check_source.py` prints `source OK` (digest `d20944f7…508d6`, run 52598055001 row).
- Gate greps on the merged tree: Phase 0/1/2 print 0; Phase 3 prints 1 (3.5.2); Phase 4 prints 5.

## Session note — 2026-12-29, `arena/eb19f094` (Phase 2 adoption, D-030, D-031)

- This session worked the Phase 2 steps (2.1.1 to 2.7) on its own branch, adopting the DCP1 files PR #21/#26 held; all their Checks were run here (Python) or on `ci` run 52601836202 at head `41052f2` (`PARITY OK`, `GODOT READER: PARITY OK`, `reader test: PASS`, negative control rejected a corrupted expectation).
- While that branch was open, PR #9 merged the same files to `main` (`d49e594`). A `git diff` of the twelve Phase 2 paths showed identical content and only file-mode differences, so `main`'s copies are kept and this branch adds only what `main` does not have: the reader scene in `tools/preview_scenes.txt` and the DCP1 fixture build in `tools/capture_previews.sh` (D-030, D-031).
- That means each pack preview built from a `preview-NNNN` tag now carries `reader_test.png` next to `main.png`; the picture itself has not been opened in the sandbox (workflow artifacts are unreachable, `docs/SANDBOX.md`).
