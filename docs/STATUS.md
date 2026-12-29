# Status

- Phase: 2 — The pack format (DCP1), with Phase 3 synthetic steps and Phase 4 streaming test files transplanted and awaiting this branch's CI. Phase 1 gate (1.5) passed on main (`de322f3`).
- Last done step: 3.5.1 (synthetic pack preview drawn and viewed this session; 2.1.1–2.4.2 and 3.1.1–3.4.2 also ticked after re-running their Checks this session).
- Next step: read this branch's CI annotations for 2.5.1, 2.5.2, 2.6.1, 4.1.1, 4.2.1, 4.3.1 on the exact head; tick those the CI proves (D-017), then gate 2.7 if the grep prints 0. See backlog.
- Blockers: Godot/xvfb absent in sandbox (2.5.x/2.6.1/4.x Checks BLOCKED locally, exact errors in LOG); 3.5.2 waits for real pilot packs (synthetic packs leave 4 of 8 cells empty); local DC extract download blocked (issue #4, runner route D-012/D-021).
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data). This transplant adds no new preview release yet: `pilot_packs.png` is synthetic and 3.5.2 is BLOCKED pending real packs.

## Notes (2026-12-29 session, arena/cd4a25e8)

- `main` (`de322f3`) is an orphan root commit, so PR #21 and PR #23 share no ancestor with main and are CONFLICTING. Per D-023 their new files were transplanted onto this branch; files already on main were kept (no deletions). PR #21/PR #23 are superseded by this session's PR when it merges.
- Verified this session: 30 unittest tests OK (1 skipped); `tools/pack/grid.py` → 9 lines; `tools/fuse/check_rules.py` → `rules OK`; synthetic pipeline fuse `--twice` → `identical`, compile → `8 packs OK`, second compile → `0 rebuilt`; `tools/ready.sh` → READY (render skipped, no Godot).
- Not verified this session: any Godot run (no binary/xvfb in sandbox). PR #21's CI run 52601176319 on its head `81a0fb2` proved parity, reader PASS, `8 packs OK`, PackIndex PASS, KeepNear PASS — and OriginTest FAIL (`9750000 mm`), whose test bug is fixed on this branch (FIX 4.3.1 in LOG). This branch's CI must re-prove each on its exact head before ticking.
- Deliberately not done: no new CI workflow (existing `ci.yml` expanded by PR #21 was kept); no real pilot packs (extract unreachable here, D-012); step 4.4.x geometry not started.
