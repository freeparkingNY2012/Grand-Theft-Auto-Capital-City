# Status

- Phase: 2 — The pack format (DCP1). PHASE 2 GATE (2.7) ticked; phase 3 cannot start until the map data exists (issue #4).
- Last done step: 3.1.2 (fusion priority file and its validator)
- Next step: 3.2.1 (fuse the records) — blocked: it reads `data/clean/*.geojson`, which needs 1.2.2. Then 1.2.3, 1.3.2, 1.3.3, 1.4.1–1.4.3, 1.5
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (private, default branch `main`)
- Open steps that are not blocked: none in phase 0/1/2/3 as far as the backlog goes (3.2.1 needs the extract). 0.3.3 and 0.4.4 need a Godot binary and a `main` branch (issue #3); everything from 1.2.2 on needs the extract (issue #4).
- Blockers:
  - 0.3.3 / 0.4.4: no Godot binary and no display in the sandbox, and `tools/ready.sh` requires the branch to be `main` (this session is bound to `arena/65490f38-grand-theft-auto-capital-city`). Issue #3.
  - 1.2.2, 1.2.3, 1.3.2, 1.3.3, 1.4.1–1.4.3, 1.5, all of phase 3: `download.geofabrik.de` unreachable, so `data/raw/*.pbf` cannot be fetched here. Issue #4.
- CI: `.github/workflows/ci.yml` (added this session) runs the doctor, the parse checks, the main-scene render, the DCP1 python tests, `tools/parity.sh`, a negative control for the parity check, and the reader test scene. Latest green run on the arena branch: `52597286174` at commit `980ba8f`. It uploads `out/preview/*.png` as the artifact `preview-pngs`.
- Sandbox python deps (not in git, reinstall after a reset): `pyyaml`, `osmium` via `python3 -m pip install --break-system-packages --user …`.
- Latest preview release: none yet. `out/preview/reader.png` and `main.png` exist only inside CI run `52597286174` (preview pending: this sandbox cannot download artifacts, and preview tags are only made on `main`).
