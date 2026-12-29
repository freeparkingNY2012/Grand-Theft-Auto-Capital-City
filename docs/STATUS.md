# Status

- Phase: 4 — Streaming and the first real city. Phase 3 gate (3.6) passed this session.
- Last done step: 3.6 (PHASE 3 GATE passed: grep for unticked 3.1–3.5 steps prints 0 this session; Phase 3 ran on SYNTHETIC data per D-016)
- Next step: 4.1.1 (pack index) — see `backlog/BACKLOG.md`
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main, green on `ready`)
- Blockers: render check only (see below). The Phase 1 data download (1.2.2) is resolved via the runner route (D-012/D-017).

- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-26 (pilot map data, this session's runner run)

## Blockers (exact, as of 2026-12-29 session)

1. **Render check blocked (0.3.3 render sub-check).** `tools/get_godot.sh` → `curl (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to release-assets.githubusercontent.com:443`. No `tools/bin/godot`, so `tools/ready.sh` step [4/5] prints "skipped". Renders come from CI (`ci.yml`). Issues #3, #11. Steps that need Godot (2.5.1, 2.5.2, 2.6.1, 2.7, and all of Phase 4: 4.1.1–4.6.1, 4.6) write their files and log `BLOCKED` with this exact error; nothing that needs a render is ticked. Phase 3 gate (3.6) passed on SYNTHETIC data (D-016); Phase 4 gate (4.6) is BLOCKED because every Phase 4 Check needs Godot (printed 8, not 0).
2. **Phase 1 data download (1.2.2) — RESOLVED.** The sandbox cannot reach `download.geofabrik.de` (issue #4), but per D-017 the download runs as a CI step on a runner. Run 52602332023 (data-pilot.yml, dispatched this session on the session branch) succeeded; the extract sha256 `d20944f7…b8a508d6` was read back from the `data-report-26` release body and matches `config/sources.yaml`. 1.2.2 ticked; gate 1.5 passed.
3. **Phases 2–4** no longer wait on gate 1.5 (passed). Phase 2 steps that need only config and pure Python are free to start.

## Not done, and why

- Phase 1 steps 1.1.x, 1.2.1, 1.3.x, 1.4.x, D-011/D-012 were already on `main` before this session. They were re-checked, not rewritten. The "write stub" instruction for `tools/data/*.py` was not carried out: real implementations exist on `main`, and a stub would have deleted them (D-020).
- `tools/data/coverage.py` and `tools/data/plot_pilot.py` have no unit tests in the repo (only `tools/tests/test_extract_pilot.py` exists). They ran on the runner (1.4.1, 1.4.2), not here.
- `tools/ready.sh` on `main` prints `READY`; it does not print the suffix `READY (render check skipped, not verified this run)`. Not changed (canonical file).
- Decisions D-013 to D-020 cited in the session instruction: D-013, D-014, D-015 do not exist in `docs/DECISIONS.md`. D-016 (synthetic data), D-017 (runner download), D-018 (gate 0.5 Check), D-019 (pilot grid 10 packs), D-020 (keep main's pipeline files) are applied this session and logged.
