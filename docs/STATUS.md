# Status

- Phase: 1 — Pilot data (downtown DC)
- Last done step: 1.4.3 (pilot map published: release data-report-8, pilot_map.png 163,118 B; looked at a 900 px copy)
- Next step: 1.2.2 (download the DC extract) — the only unticked phase-1 step, BLOCKED in the sandbox (issue #4). 1.5 PHASE 1 GATE cannot pass until it is ticked
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main, at d6d9ca5 with ci green)
- Blockers: 1.2.2 (local extract download) blocks 1.5 and every later phase. The data pipeline itself runs on a GitHub runner (D-012) and produces numbers and a map there
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data)
