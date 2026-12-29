# Status

- Phase: 3 — The offline compiler (started on this branch per D-015)
- Last done step: 3.1.2 (fusion priority file and rules checker)
- Next step: 3.2.1 (build records from cleaned data) — BLOCKED: needs `data/clean/*.geojson`, which requires the 1.2.2 local download (blocked in the sandbox, runs on a runner per D-012)
- Phase 2 status: 2.1.1 to 2.5.1 done (spec, field table, pack grid, writer, reader, round-trip tests, Godot reader file). 2.5.2 and 2.6.1 BLOCKED (need Godot, D-013). 2.7 gate cannot pass until they are ticked.
- Notes: 1.2.2 (local DC download) stays BLOCKED; the data pipeline runs on a runner (D-012). Renders/Godot run in CI (D-013).
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main)
- Blockers: 1.2.2 (local extract download) blocks 3.2.x and 1.5. 2.5.2/2.6.1 need Godot (D-013). 2.7 and 3.6 gates cannot pass while those are unticked.
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data)
