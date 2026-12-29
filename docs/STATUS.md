# Status

- Phase: 1 — Pilot data (downtown DC). Phase 1 gate (1.5) NOT passed.
- Last done step: 1.4.3 (pilot map published: release `data-report-8`, pilot_map.png 163,118 B; looked at a 900 px copy).
- Next step: 1.2.2 (download the DC extract) — BLOCKED in the sandbox (issue #4). 1.5 cannot be ticked until 1.2.2 is ticked.
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main, green on `ready`)
- Blockers: 1.2.2 (local extract download) blocks 1.5 and every later phase. The data pipeline itself runs on a GitHub runner (D-012) and produces the numbers and the map there.


- Phase: 2 — The pack format (DCP1). Phase 2 gate (2.7) passed. Phase 1 gate (1.5) is still blocked by 1.2.2.
- Last done step: 3.1.2 (fusion priority file and its validator), 2.7 (DCP1 gate) — see `docs/LOG.md`
- Next step: 3.2.1 (fuse the records) on synthetic test data, per D-016 — then 3.3.x, 3.4.x, 4.1, 4.2, 4.3
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main)
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data)

## Blockers (exact, this session)

1. **1.2.2 download blocked.** `curl -L ... https://download.geofabrik.de/north-america/us/district-of-columbia-latest.osm.pbf` → `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to download.geofabrik.de:443` (exit 35). Issue #4. Retried once this session, no more. Gate 1.5 cannot be ticked, so 1.5 and every step whose Done-when needs the real pilot extract stay open.
2. **Local render blocked.** `tools/get_godot.sh` → `curl: (35) OpenSSL SSL_connect: SSL_ERROR_SYSCALL in connection to release-assets.githubusercontent.com:443`; no `tools/bin/godot`, no display. `tools/ready.sh` [4/5] therefore prints "skipped". Renders and Godot checks run on a runner (D-012, D-014).
3. **CI logs and artifacts unreadable here.** `productionresultssa*.blob.core.windows.net` and the artifact host are unreachable, so run results are read through the check-run and annotation API, and release bodies.
