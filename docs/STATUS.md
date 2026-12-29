# Status

- Phase: 2 — The pack format (DCP1)
- Last done step: 0.5 (PHASE 0 GATE passed, D-014); Phase 1 steps 1.1.1 to 1.4.3 done on a GitHub runner (D-012)
- Next step: 2.1.1 (write the DCP1 format document) — Phase 2 started on this branch per D-015; needs only config and pure Python
- Notes: 1.2.2 (local DC download) stays BLOCKED in the sandbox; the data pipeline runs on a runner (D-012). Renders happen in CI (D-013). Phase 2 is pure Python: spec, grid, writer, reader, parity.
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main)
- Blockers: 1.2.2 (local extract download) blocks 1.5 and Phase 3+. The data pipeline itself runs on a GitHub runner (D-012) and produces numbers and a map there. 1.5 cannot be ticked until 1.2.2 is ticked.
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data)
