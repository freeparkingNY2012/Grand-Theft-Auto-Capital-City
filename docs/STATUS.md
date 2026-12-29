# Status

- Phase: 4 — Streaming and the first real city. Phase 1 gate (1.5) and Phase 2 gate (2.7) passed; 3.4.1/3.4.2/3.5.1 and 4.1.1/4.2.1/4.3.1 ticked from checks run this session (synthetic data D-016, Godot on CI D-017).
- Last done step: 4.3.1 (floating origin PASS on CI run 52601896533, exact commit 1a429b1; worst error 0 mm).
- Next step: 4.4.1 (road ribbons) then 4.4.2 (buildings) — PilotStreamed scene does not exist yet. 3.5.2/3.6 stay open: 4 of 8 synthetic packs empty.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main, green on `ready`)
- Blockers: sandbox cannot download Godot (`release-assets.githubusercontent.com`, curl 35) or the extract (`download.geofabrik.de`, curl 35); Godot/data checks run on CI/runners (D-012, D-016, D-017). See `docs/SANDBOX.md`.
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data)

## Blockers (exact)

1. **Godot download blocked here.** `bash tools/get_godot.sh` → `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to release-assets.githubusercontent.com:443` (this session). No `tools/bin/godot`, so `tools/ready.sh` [4/5] prints "skipped" locally; Godot checks run on CI (D-017). Issues #3, #11.
2. **Extract download blocked here.** `download.geofabrik.de` curl (35), issues #4; runner evidence per D-021/D-024. Real (non-synthetic) pilot packs wait on the runner-produced extract.
3. **CI job logs unreadable here** (`results-receiver actions host: EOF` this session); CI results are read via check-run conclusions and `::notice::`/`::error::` annotations.
4. **Parallel Phase 2 PRs.** PRs #21, #23, #25, #26, #28, #30, #31, #32, #33 overlap this adoption; whichever merges second must be closed/rebased with the reason logged (D-022). This branch adopted PR #21 verbatim plus re-verification ticks.

## Not done, and why

- 3.5.2 not ticked: 4 of 8 synthetic packs are empty (P_0_1, P_2_0, P_3_0, P_3_1), so "every pack has something" fails on synthetic data; real pilot data would fill them (runner, D-012).
- `tools/data/coverage.py` and `tools/data/plot_pilot.py` have no unit tests in the repo (only `tools/tests/test_extract_pilot.py` on main). They ran on the runner (1.4.1, 1.4.2), not here.
- Real pilot packs (not synthetic, D-016) still need the runner-produced extract data; synthetic packs are labelled and never counted as pilot data.
- D-011 correction on main says 10 packs on the 1024 m grid; `tools/pack/grid.py` implements the backlog's 4×2 = 8 cells. Not changed here (backlog 2.2.1/3.4.1 Checks expect 8/9 lines); recorded for a future decision.

## Pending, needs the platform

- Provide access to the Godot release asset host and `xvfb-run` for local render checks; `tools/get_godot.sh` fails with the SSL error above and `tools/doctor.sh` reports both missing.
