# Status

- Phase: 3 — The offline compiler (synthetic runs). Phase 2 gate (2.7) passed: grep prints 0 after CI run 52601527775 ticked 2.5.1/2.5.2/2.6.1 on exact head `2cb5ac3`. Phase 1 gate (1.5) passed on main (`de322f3`).
- Last done step: 4.3.1 (CI run 52601527775 annotation PASS FLOATING ORIGIN, worst error 0 mm, exact head `2cb5ac3`); 2.7 gate and 4.1.1/4.2.1 ticked from the same run.
- Next step: 3.5.2 needs real pilot packs (BLOCKED, synthetic leaves 4/8 cells empty); next free step after that is 4.4.1 (road ribbons). See backlog.
- Blockers: Godot/xvfb absent in sandbox (all Godot Checks verified through CI annotations instead, D-017); 3.5.2 waits for real pilot packs (synthetic packs leave 4 of 8 cells empty); local DC extract download blocked (issue #4, runner route D-012/D-021).
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data). This transplant adds no new preview release yet: `pilot_packs.png` is synthetic and 3.5.2 is BLOCKED pending real packs.

## Notes (2026-12-29 session, arena/cd4a25e8)

- `main` (`de322f3`) is an orphan root commit, so PR #21 and PR #23 share no ancestor with main and are CONFLICTING. Per D-025 (renumbered from D-023 after main took D-023/D-024 in PR #24) their new files were transplanted onto this branch; files already on main were kept (no deletions). PR #21/PR #23 are superseded by this session's PR when it merges.
- Verified this session: 30 unittest tests OK (1 skipped); `tools/pack/grid.py` → 9 lines; `tools/fuse/check_rules.py` → `rules OK`; synthetic pipeline fuse `--twice` → `identical`, compile → `8 packs OK`, second compile → `0 rebuilt`; `tools/ready.sh` → READY (render skipped, no Godot).
- Not verified in this sandbox: any Godot run (no binary/xvfb here). PR #21's CI run 52601176319 on its head `81a0fb2` proved parity, reader PASS, `8 packs OK`, PackIndex PASS, KeepNear PASS — and OriginTest FAIL (`9750000 mm`), whose test bug is fixed on this branch (FIX 4.3.1 in LOG). This branch's CI run 52601527775 on exact head `2cb5ac3` then proved PARITY OK, reader PASS, PackIndex/KeepNear PASS and OriginTest PASS (worst error 0 mm), ticking 2.5.1, 2.5.2, 2.6.1, 2.7, 4.1.1, 4.2.1, 4.3.1.
- Merged main `98160dc` (PR #24/#29) into this branch 2026-12-29: `sources.yaml` auto-merged (main header wording + transplant sha comment); DECISIONS/LOG/STATUS conflicts resolved keeping both sides; transplant decision renumbered D-023 → D-025.
- Deliberately not done: no new CI workflow (existing `ci.yml` expanded by PR #21 was kept); no real pilot packs (extract unreachable here, D-012); step 4.4.x geometry not started.
