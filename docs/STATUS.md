# Status

- Phase: 1 — Pilot data (gates 0.5 and 1.5 are blocked by the sandbox, see Blockers; steps with no dependency on them are being taken)
- Last done step: 1.3.4 (data/ ignored by git)
- Next step: 2.1.1 (write the DCP1 format document) — see `backlog/BACKLOG.md`
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (private, default branch `main`)
- Blockers:
  - 0.3.3 / 0.4.4: no Godot binary and no display in the sandbox, and `tools/ready.sh` requires the branch to be `main` (this session is bound to `arena/65490f38-grand-theft-auto-capital-city`). Issue #3.
  - 1.2.2, 1.2.3, 1.3.2, 1.3.3, 1.4.1–1.4.3: `download.geofabrik.de` unreachable, so `data/raw/*.pbf` cannot be fetched here. Issue #4.
- CI: `.github/workflows/ci.yml` added; run `52595620718` on the arena branch is green (doctor, parse, main-scene render).
- Sandbox python deps (not in git, reinstall after a reset): `pyyaml`, `osmium` via `python3 -m pip install --break-system-packages --user …`.
- Latest preview release: none yet — the main-scene PNG exists only as the CI artifact of run 52595620718 (preview pending)
