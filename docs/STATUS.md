# Status

- Phase: 0 — Foundation (Phase 2 pack-format work done ahead of the data/render chain)
- Last done step: 3.1.2 (fusion rules checked; verified this session)
- Next step: 3.2.1 (fuse records) — BLOCKED, needs cleaned data from blocked 1.2.2
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch `main`)
- Blockers (all environmental to this sandbox):
  - 0.3.3 — `tools/ready.sh` fails [1/5] arena branch != main and [5/5] Godot missing.
  - 0.4.3 — no `.github/workflows/` directory; no CI run exists to be green.
  - 0.4.4 — nothing renderable: `tools/bin/godot` missing (download host blocked) and `out/preview/` empty.
  - 1.2.2 — `download.geofabrik.de` blocked by sandbox egress; cannot fetch the DC PBF. Blocks 1.2.3, 1.3.2, 1.3.3, 3.2.x, 3.4.x, 3.5.x.
  - 2.5.1, 2.5.2, 2.6.1, and all Phase 4 — need Godot to run/verify.
- Latest preview release: none yet
