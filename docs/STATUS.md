# Status

- Phase: 0 — Foundation (gate 0.5 not yet passable; steps 1.1.x taken because they do not depend on it)
- Last done step: 1.1.1 (region box read: north = 39.4210052)
- Next step: 1.1.2 (create `config/pilot.yaml`) — see `backlog/BACKLOG.md`
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (private, default branch `main`)
- Blockers:
  - 0.3.3 / 0.4.4: no Godot binary and no display in the sandbox, and `tools/ready.sh` requires the branch to be `main` (this session is bound to `arena/65490f38-grand-theft-auto-capital-city`). Issue #3.
  - 1.2.2 onward: `download.geofabrik.de` unreachable, so `data/raw/*.pbf` cannot be fetched here. Issue #4.
- CI: `.github/workflows/ci.yml` added this session; run `52595620718` on the arena branch is green (doctor, parse, main-scene render).
- Latest preview release: none yet — main-scene PNG exists only as the CI artifact of run 52595620718 (preview pending)
