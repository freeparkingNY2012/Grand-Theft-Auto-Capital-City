# Status

- Phase: 1 — Pilot data (downtown DC)
- Last done step: 1.3.1 (osmium installed; `python3 -c "import osmium; print('osmium ok')"` printed osmium ok exit 0)
- Next step: 1.2.2 (download the DC map extract; blocked in sandbox, issue #4) — see `backlog/BACKLOG.md`
- Remote: https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City (default branch `main`; verified via `gh repo view` this session)
- Blockers: rendering not verified in this sandbox (no Godot binary, no xvfb-run; CI renders the main scene instead); 1.2.2-1.3.3 need data/raw/district-of-columbia-latest.osm.pbf, download.geofabrik.de unreachable from sandbox (curl 35 this session, issue #4)
- Latest preview release: Preview 0001 — https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0001 (pre-release, tag preview-0001 on main fa5ac21; assets main.png + preview-bundle.zip per `gh release view` this session; PNG not opened in this sandbox, asset download host blocked)
