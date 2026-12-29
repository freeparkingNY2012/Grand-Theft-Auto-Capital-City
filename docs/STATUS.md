- Phase: 3 — The offline compiler, in progress on synthetic data. Phase 1 gate (1.5) and Phase 2 gate (2.7) passed; Phase 3 gate (3.6) NOT passed (3.5.2 open). Phase 4 steps 4.1.1–4.3.1 are ticked on synthetic packs via CI evidence (D-016, D-027).
- Last done steps: 3.4.1, 3.4.2, 3.5.1 (synthetic compile/verify/preview re-run this session on the merged tree) and 4.1.1, 4.2.1, 4.3.1 (CI run 52601531892 on commit 7d537c8; game/pack code byte-identical in the merged tree).
- Next steps: 3.5.2 with real pilot packs from the runner (preview pending, see Blockers), then 4.4.1 (road ribbons).
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main). PR #9 is merged (`d49e594`); the open session branch `arena/eb19f094` merges to main by PR #32.
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU.
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (pre-existing game-render pre-release; not created by this session).

## Session note — 2026-12-29, `arena/eb19f094` (Phase 2 adoption, D-030, D-031)

- This session worked the Phase 2 steps (2.1.1 to 2.7) on its own branch, adopting the DCP1 files PR #21/#26 held. Their Checks were run here (Python) or on `ci` run 52601836202 at head `41052f2` (`PARITY OK`, `GODOT READER: PARITY OK`, `reader test: PASS`, negative control rejected a corrupted expectation).
- While that branch was open, PR #9 merged the same files to `main` (`d49e594`). A `git diff` of the twelve Phase 2 paths showed identical content and only file-mode differences, so `main`'s copies are kept and this branch adds only what `main` does not have: the reader scene in `tools/preview_scenes.txt` and the DCP1 fixture build in `tools/capture_previews.sh` (D-030, D-031).
- Effect: a pack preview built from a `preview-NNNN` tag now carries `reader_test.png` next to `main.png`. The picture itself has not been opened in the sandbox (workflow artifacts and release assets are unreachable, `docs/SANDBOX.md`).
- Decision numbering: this branch's D-025/D-026 collided with main's after the PR #9 merge and are renumbered D-030/D-031, with the renumbering logged (`tools/log.sh DECISION`).

## Session cd4a25e8 (PR #26 delta over `9d51a82`)

- Independently transplanted the same PR #21 files and proved them on branch CI run 52601527775 (exact head `2cb5ac3`: PARITY OK, OriginTest PASS 0 mm) before PR #9/PR #32 merged equivalents to main. Main's versions kept; PR #26 delta is docs + sha-notice lines only (D-032).
