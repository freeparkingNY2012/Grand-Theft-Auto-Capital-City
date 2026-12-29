# Status

- Phase: 1 — Pilot data (downtown DC); Phase 2 started early per D-015 while the Phase 1 gate waits
- Last done step: 2.5.1 (GDScript DCP1 reader written and file re-read/confirmed; Godot syntax unverified in sandbox)
- Next step: 2.5.2 (Godot test scene; BLOCKED in sandbox, no Godot) — see `backlog/BACKLOG.md`
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch `main`)
- Blockers: 1.2.2 (download the DC extract into the sandbox) — `download.geofabrik.de` unreachable from this sandbox (issue #4); 1.5 PHASE 1 GATE cannot pass until 1.2.2 is ticked. Rendering not verified in this sandbox (no Godot binary, no xvfb-run; CI renders instead). Godot steps 2.5.2/2.6.1 cannot run here.
- Latest preview release: Preview 0001 https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); data-report-8 https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data, per main STATUS)
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU. PR #13 stays open; do not merge it from this session.
