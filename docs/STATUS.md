# Status

- Phase: 1 — Pilot data (downtown DC)
- Last done step: 1.4.3 (pilot map published: release data-report-8, pilot_map.png 163,118 B; looked at a 900 px copy)
- Next step: 1.2.2 (download the DC extract) — BLOCKED in this sandbox (download.geofabrik.de unreachable, see LOG). 1.5 PHASE 1 GATE waits on it. No other unblocked step.
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main)
- Open decisions (owner): D-013 and D-014 are cited in session instructions but do not exist in DECISIONS.md; D-015 corrects D-011 measurements (10 packs, not 8; Lincoln–Capitol 3.56 km)
- Blockers: 1.2.2 (local extract download) blocks 1.5 and every later phase. The data pipeline itself runs on a GitHub runner (D-012) and produces numbers and a map there
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data)
