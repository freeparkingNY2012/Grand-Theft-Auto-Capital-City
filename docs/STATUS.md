# Status

- Phase: 1 — Pilot data (downtown DC), with Phase 2 opened under D-015: 2.1.1-2.5.1 are ticked on this branch, 2.5.2 and 2.6.1 are BLOCKED on Godot
- Last done step: 2.5.1 (Godot DCP1 reader landed and confirmed by file, signature and gdparse; 2.5.2 and 2.6.1 blocked on the engine). Phase 1 last done: 1.4.3
- Next step: 1.2.2 (download the DC extract) stays BLOCKED (issue #4); 2.5.2 and 2.6.1 are BLOCKED on Godot (issue #3); 2.7 gate open until both run
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU. `python3 tools/check_docs.py` must print `docs: OK` before you push a doc change. `python3 -m unittest discover -s tools/tests -t .` (14 + 8 tests) runs here without data or an engine
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch main)
- Blockers: (a) 1.2.2 local extract download -> 1.5 (issue #4); the data pipeline itself runs on a runner (D-012); (b) 2.5.2/2.6.1 need a Godot engine and a display, neither exists in the sandbox (issue #3) — their files are written and parse, only the run is missing; (c) the rest of phase 2 (2.1.1-2.5.1) is ticked here with Python checks run in this session
- Latest preview release: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data)
