# Status

- Phase: 2 — The pack format (DCP1). Phase 1 gate (1.5) passed on `main` (see LOG / DECISION entries D-021, D-023, D-024).
- Last done step: 2.4.2 (round-trip test ok, deterministic). DCP1 spec, field table, pack grid (10 packs), Python writer/reader and their tests are on this branch; 2.1.1, 2.1.2, 2.2.1, 2.3.1, 2.3.2, 2.4.1, 2.4.2 are ticked.
- Next step: 2.5.1 (Godot reader) is written but unconfirmed — its Check needs the Godot editor; 2.5.2 (reader test scene) and 2.6.1 (parity) are blocked by the same missing binary. Once Godot is available, run `GODOT=tools/bin/godot tools/shot.sh game/scenes/tests/ReaderTest.tscn out/preview/reader.png 5` (expect PASS roads=2 buildings=1) and `tools/parity.sh` (expect PARITY OK), then tick 2.5.1, 2.5.2, 2.6.1, and finally the 2.7 gate.
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main)
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data)

## Blockers (exact, as of 2026-12-29 session)

1. **Godot binary blocked.** `tools/get_godot.sh` → `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to release-assets.githubusercontent.com:443` (exit 35). No `tools/bin/godot`; `tools/ready.sh` step [4/5] prints "skipped". Blocks Phase 2 steps 2.5.1, 2.5.2, 2.6.1, and 2.7 in this sandbox. Renders come from CI (`ci.yml`), which runs only `ready.sh` (main scene). Log lines BLOCKED 2.5.1 / 2.5.2 / 2.6.1 have the exact errors. Issues #3, #11.
2. **1.2.2 download blocked (historical).** `curl: (35) ... download.geofabrik.de:443` (exit 35). The runner `data-pilot.yml` produced the extract; the digest is recorded in `config/sources.yaml` (D-021, D-024, report data-report-5, run 52598055001). Issue #4.

## Not done, and why (carried over from earlier sessions, updated)

- Phase 2 steps 2.5.1, 2.5.2, 2.6.1 are written and 2.6.1's Python half passes (parity.sh prints PARITY BLOCKED, exit 3, synthetic fixture D-016) but are unticked: the Checks need Godot, which this sandbox cannot download.
- Phase 2 exists in parallel on PR #21 (arena/65490f38, draft, fails ready with merge conflicts, D-022) and on other session branches. This branch does not copy files from it; the grid wording fix is logged as D-025. Whichever PR merges first, the other is closed or rebased by the agent that owns it (D-022).
- `tools/data/coverage.py` and `tools/data/plot_pilot.py` have no unit tests in the repo (only `tools/tests/test_extract_pilot.py` exists). They ran on the runner (1.4.1, 1.4.2), not here.
- `tools/ready.sh` on `main` prints `READY`; it does not print the suffix `READY (render check skipped, not verified this run)`. Not changed (canonical file).
- Decisions D-012 to D-014 cited in the session instruction: D-012 exists on `main`. D-013 and D-014 do not exist in `docs/DECISIONS.md`.
- 2.5.1 GDScript was parse-checked with `gdtoolkit` 4.8.0 from PyPI (`gdparse`, exit 0) — supporting evidence only; the Check wants the Godot editor, which is unavailable (D-017).
