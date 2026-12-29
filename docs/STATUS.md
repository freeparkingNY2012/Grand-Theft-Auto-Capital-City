# Status

- Phase: 2 — The pack format (DCP1). Gate 2.7 open (blocked: 2.2.1 grid Check, 2.5.1, 2.5.2, 2.6.1 need Godot). Phase 3 synthetic steps run under D-026.
- Last done step: 1.4.3 (pilot map published: release `data-report-8`, pilot_map.png 163,118 B; looked at a 900 px copy).
- Next step: 2.2.1 decision (D-025), 2.5.1/2.5.2/2.6.1 need Godot, 3.2.1/3.3.1/3.4.x need runner data. Phase 4: all Godot.
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main, green on `ready`)
<<<<<<< HEAD
- Blockers (exact): 2.2.1: Check expects 9 lines, grid gives 16 (D-025). 2.5.1/2.5.2/2.6.1: tools/bin/godot missing, download blocked. 3.2.1/3.3.1: data/clean only on runner (D-012). 3.5.1 picture: layout bug (NOTE in LOG). Phase 4: Godot.
- Blockers: 1.2.2 (local extract download) blocks 1.5 and every later phase. The data pipeline itself runs on a GitHub runner (D-012) and produces the numbers and the map there.
=======
- Blockers: local data download and Godot rendering remain unavailable in this sandbox. The Phase 1 gate is ticked; Phase 2 work overlaps open PR #26, which GitHub reports as conflicting.
>>>>>>> origin/main

- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data)

## Blockers (exact, as of 2026-12-29 session)

1. **1.2.2 download blocked.** `curl -L ... https://download.geofabrik.de/north-america/us/district-of-columbia-latest.osm.pbf` → `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to download.geofabrik.de:443` (exit 35). Issue #4 records earlier attempts. The runner route was used for the ticked step; see `docs/SANDBOX.md` and the 1.2.2 log.
2. **Render check blocked (0.3.3 render sub-check).** `tools/get_godot.sh` → `curl (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to release-assets.githubusercontent.com:443`. No `tools/bin/godot`, so `tools/ready.sh` step [4/5] prints "skipped". Renders come from CI (`ci.yml`). Issues #3, #11.
3. **Phase 2 integration.** PR #26 reports `CONFLICTING`; on 2026-12-29, `git merge-base HEAD origin/arena/cd4a25e8-grand-theft-auto-capital-city` exited 1 against main `837e78ec4a9a81a40eb44a714c3d666e66b03522`. Its Phase 2 work overlaps the first unticked steps. Phase 3 remains gated by Phase 2.

## Not done, and why

- Phase 1 steps 1.1.x, 1.2.1, 1.3.x, 1.4.x, D-011 were already on `main` before this session. They were re-checked, not rewritten. The "write stub" instruction for `tools/data/*.py` was not carried out: real implementations exist on `main`, and a stub would have deleted them.
- `tools/data/coverage.py` and `tools/data/plot_pilot.py` have no unit tests in the repo (only `tools/tests/test_extract_pilot.py` exists). They ran on the runner (1.4.1, 1.4.2), not here.
- `tools/ready.sh` on `main` prints `READY`; it does not print the suffix `READY (render check skipped, not verified this run)`. Not changed (canonical file).
- Decisions D-012 to D-014 cited in the session instruction: D-012 exists on `main`. D-013 and D-014 do not exist in `docs/DECISIONS.md`.

## Pending, needs the platform

- Provide access to the Godot release asset host and `xvfb-run` for local render checks; `tools/get_godot.sh` fails with the SSL error above and `tools/doctor.sh` reports both missing.
