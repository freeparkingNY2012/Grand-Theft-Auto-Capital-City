# Status

- Phase: 2 — The pack format (DCP1). Gate 2.7 open (blocked: 2.2.1 grid Check, 2.5.1, 2.5.2, 2.6.1 need Godot). Phase 3 synthetic steps run under D-024.
- Last done step: 1.4.3 (pilot map published: release `data-report-8`, pilot_map.png 163,118 B; looked at a 900 px copy).
- Next step: 2.2.1 decision (D-023), 2.5.1/2.5.2/2.6.1 need Godot, 3.2.1/3.3.1/3.4.x need runner data. Phase 4: all Godot.
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main, green on `ready`)
- Blockers (exact): 2.2.1: Check expects 9 lines, grid gives 16 (D-023). 2.5.1/2.5.2/2.6.1: tools/bin/godot missing, download blocked. 3.2.1/3.3.1: data/clean only on runner (D-012). 3.5.1 picture: layout bug (NOTE in LOG). Phase 4: Godot.
- Blockers: 1.2.2 (local extract download) blocks 1.5 and every later phase. The data pipeline itself runs on a GitHub runner (D-012) and produces the numbers and the map there.

- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data)

## Blockers (exact, as of 2026-12-29 session)

1. **1.2.2 download blocked.** `curl -L ... https://download.geofabrik.de/north-america/us/district-of-columbia-latest.osm.pbf` → `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to download.geofabrik.de:443` (exit 35). Issue #4. Blocks gate 1.5 and phases 2–4 in this sandbox. The runner (`data-pilot.yml`) has the data; see `docs/SANDBOX.md`.
2. **Render check blocked (0.3.3 render sub-check).** `tools/get_godot.sh` → `curl (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to release-assets.githubusercontent.com:443`. No `tools/bin/godot`, so `tools/ready.sh` step [4/5] prints "skipped". Renders come from CI (`ci.yml`). Issues #3, #11.
3. **Phase 1 gate 1.5 Check.** `grep -c "\[ \] \*\*1\.[1-4]" backlog/BACKLOG.md` prints `1` (only 1.2.2). Fails until 1.2.2 is ticked.
4. **Phases 2–4** wait on gate 1.5 (rule: nothing in the next phase starts until the gate is ticked). Not started.

## Not done, and why

- Phase 1 steps 1.1.x, 1.2.1, 1.3.x, 1.4.x, D-011 were already on `main` before this session. They were re-checked, not rewritten. The "write stub" instruction for `tools/data/*.py` was not carried out: real implementations exist on `main`, and a stub would have deleted them.
- `tools/data/coverage.py` and `tools/data/plot_pilot.py` have no unit tests in the repo (only `tools/tests/test_extract_pilot.py` exists). They ran on the runner (1.4.1, 1.4.2), not here.
- `tools/ready.sh` on `main` prints `READY`; it does not print the suffix `READY (render check skipped, not verified this run)`. Not changed (canonical file).
- Decisions D-012 to D-014 cited in the session instruction: D-012 exists on `main`. D-013 and D-014 do not exist in `docs/DECISIONS.md`.
