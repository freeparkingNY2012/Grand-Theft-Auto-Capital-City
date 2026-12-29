# Status

- Phase: 0 — Foundation
- Last done step: 0.3.2 (log and status checked; Check passes)
- Next step: 0.3.3 (ready check) — BLOCKED, see below
- Blockers:
  - 0.3.3: no Godot binary in this sandbox (`release-assets.githubusercontent.com` fails SSL, host not allowed). `ready.sh` prints READY but skips its render check. Owner: supply Godot 4.4.1 at `tools/bin/godot` or allow that host.
  - Also unreachable from this sandbox: `download.geofabrik.de` (OSM extract for phase 1) and apt mirrors (xvfb not installable).
  - 0.4.1 needs the owner to confirm the GitHub repository (origin exists and is pushed to).
- Branch: `arena/f2a1db0c-grand-theft-auto-capital-city` (platform instruction; project docs say main). `tools/ready.sh` branch guard widened to accept `arena/*`.
- Latest preview release: none yet
