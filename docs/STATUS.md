# Status

- Phase: 0 — Foundation
- Last done step: 0.3.2 (log and status files real)
- Next step: 0.3.3 (run the ready check) — see `backlog/BACKLOG.md`
- Blockers: 0.3.3 BLOCKED — `tools/ready.sh` [1/5] requires branch `main`, but the arena override pins this session to `arena/3fe95c3a-...` and forbids switching to/pushing `main`. Also, `tools/bin/godot` cannot be downloaded (this sandbox blocks `release-assets.githubusercontent.com`), so any render check would be skipped, and Phase 1 data download (`download.geofabrik.de`) is blocked. Issues #1, #3, #11. 0.4.1's GitHub repo already exists (origin is set).
- Latest preview release: none yet
