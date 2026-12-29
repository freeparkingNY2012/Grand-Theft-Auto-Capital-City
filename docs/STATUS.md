# Status

- Phase: 2 — The pack format (DCP1). Phase 1 gate (1.5) passed this session (gate grep prints 0).
- Last done step: 2.1.2 (DCP1 field tables added to `docs/tech/DCP1.md` — `road` and `building` record types with name/type/unit/src per field, a provenance pairing table, and the road class enum; Check `grep -c "| " docs/tech/DCP1.md` prints 53).
- Next step: 2.2.1 (pack grid: `tools/pack/grid.py` → `config/pack_grid.csv`, 8 cells 4x2) — see backlog.
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main, green on `ready`)
- Blockers: local data download and Godot rendering remain unavailable in this sandbox. The Phase 1 gate is ticked; Phase 2 work overlaps open PR #26, which GitHub reports as conflicting.

- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data)

## Blockers (exact, as of 2026-12-29 session)

1. **1.2.2 download blocked.** `curl -L ... https://download.geofabrik.de/north-america/us/district-of-columbia-latest.osm.pbf` → `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to download.geofabrik.de:443` (exit 35). Issue #4 records earlier attempts. The runner route was used for the ticked step; see `docs/SANDBOX.md` and the 1.2.2 log.
2. **Render check blocked (0.3.3 render sub-check).** `tools/get_godot.sh` → `curl (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to release-assets.githubusercontent.com:443`. No `tools/bin/godot`, so `tools/ready.sh` step [4/5] prints "skipped". Renders come from CI (`ci.yml`). Issues #3, #11.
3. **Phase 2 integration.** Phase 2 is being implemented across several open PRs (#21, #23, #26, #27, #30, #31, #32) doing overlapping work; none are merged to `main`. This session owns 2.1.1+ on `arena/91231518-grand-theft-auto-capital-city` and does not copy or overwrite files from those PRs (D-022). The first unticked step on `main` is now 2.2.1. Phase 3 remains gated by Phase 2.

## Not done, and why

- Phase 1 steps 1.1.x, 1.2.1, 1.3.x, 1.4.x, D-011 were already on `main` before this session. They were re-checked, not rewritten. The "write stub" instruction for `tools/data/*.py` was not carried out: real implementations exist on `main`, and a stub would have deleted them.
- `tools/data/coverage.py` and `tools/data/plot_pilot.py` have no unit tests in the repo (only `tools/tests/test_extract_pilot.py` exists). They ran on the runner (1.4.1, 1.4.2), not here.
- `tools/ready.sh` on `main` prints `READY`; it does not print the suffix `READY (render check skipped, not verified this run)`. Not changed (canonical file).
- Decisions D-012 to D-014 cited in the session instruction: D-012 exists on `main`. D-013 and D-014 do not exist in `docs/DECISIONS.md`.

## Pending, needs the platform

- Provide access to the Godot release asset host and `xvfb-run` for local render checks; `tools/get_godot.sh` fails with the SSL error above and `tools/doctor.sh` reports both missing.
