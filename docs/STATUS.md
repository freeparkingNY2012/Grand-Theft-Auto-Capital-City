# Status

- Phase: 2 — The pack format (DCP1), adopted from PR #21 and being re-verified on this branch; Phase 1 gate (1.5) passed on main (gate grep prints 0).
- Last done step: 1.5 (Phase 1 gate, on main via PR #24). Phase 2/3/4 steps adopted here are being re-checked this session before ticking.
- Next step: 4.1.1-4.3.1 verification on CI (pack index, keep-near, floating origin), then 4.4.1 road ribbons. 3.5.2/3.6 stay open: 4 of 8 synthetic packs empty.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main)
- Blockers: sandbox cannot download Godot (`release-assets.githubusercontent.com`, curl 35) or the extract (`download.geofabrik.de`, curl 35); Godot/data checks run on CI/runners (D-012, D-016, D-017). See `docs/SANDBOX.md`.
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data)

## Blockers (exact)

1. **Godot download blocked here.** `bash tools/get_godot.sh` → `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to release-assets.githubusercontent.com:443` (this session). No `tools/bin/godot`, so `tools/ready.sh` [4/5] prints "skipped" locally; Godot checks run on CI (D-017). Issues #3, #11.
2. **Extract download blocked here.** `download.geofabrik.de` curl (35), issues #4; runner evidence per D-021/D-024.
3. **CI job logs unreadable here** (`results-receiver actions host: EOF` this session); CI results are read via check-run conclusions and `::notice::`/`::error::` annotations.

## Not done, and why

- Steps 3.4.1 onward were unticked on PR #21 at adoption time; they are ticked here only after their Check runs this session (locally for Python, on CI for Godot).
- Real pilot packs (not synthetic, D-016) still need the runner-produced extract data; synthetic packs are labelled and never counted as pilot data.
