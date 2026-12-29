# Status

- Phase: 6 — Roads in detail. Gate 5.5 passed 2026-12-29 (all of Phase 5 ticked); the Phase 6 breakdown is now in `backlog/BACKLOG.md`.
- Last done step: 6.1.2 — `schema 2` carried through the Python writer/reader and the Godot reader; `schema 1` packs still load; parity green (ci 52631599845).
- Next step: 6.1.3 — widen `ROAD_KEYS` in `tools/data/extract_pilot.py` to `bridge`, `tunnel`, `layer`, `surface`, `width`, `sidewalk`, fill `PROC` defaults for the class-derived ones, and print `road width from class:` from `python3 tools/pack/compile.py --pilot`.
- Blockers — pending, needs the platform: GitHub Actions and the API quota work again (2026-12-29, D-051), so runs are the evidence channel; still needed: raw CI logs, artifact and release-asset downloads (the sandbox reads failure text only through annotations and PR comments), a display and GPU for Forward+, and Geofabrik and Earthdata access or data Checks run on the runner, including pilot terrain compilation after DEM clipping. [Exact requests and prior session records](STATUS-history.md).
- Latest preview release: [preview-0007](https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0007) — terrain capture asset `terrain_tiles.10.png`.
