# Status

- Phase: 1 — Pilot data (downtown DC); Phase 2 started early per D-015 while the Phase 1 gate waits
- Last done step: 1.4.3 on `main` (pilot map published, data-report-8; merged into this branch) — this branch then merges `main` at d6d9ca5
- Next step: 2.1.1 (write the DCP1 format document) — see `backlog/BACKLOG.md`
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch `main`)
- Blockers: 1.2.2 (download the DC extract into the sandbox) — `download.geofabrik.de` unreachable from this sandbox (issue #4); 1.5 PHASE 1 GATE cannot pass until 1.2.2 is ticked. Rendering not verified in this sandbox (no Godot binary, no xvfb-run; CI renders instead). Godot steps 2.5.2/2.6.1 cannot run here.
- Latest preview release: Preview 0001 https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (game render); data-report-8 https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/data-report-8 (pilot map data, per main STATUS)
- Notes: read `docs/SANDBOX.md` before planning a step that needs the network, a display or a GPU. PR #13 stays open; do not merge it from this session.
