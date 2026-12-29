# Status

- Phase: 6 — Roads in detail. Gate 5.5 passed 2026-12-29 (all of Phase 5 ticked); the Phase 6 breakdown is now in `backlog/BACKLOG.md`.
- Last done step: 6.1.3 — the six road tags extracted and fused (`bridge`, `tunnel`, `layer`, `surface`, `width`, `sidewalk`) with `OSM`/`PROC`/`UNKNOWN` provenance; `compile` prints `road width from class: 3 of 3 roads` on the synthetic pilot (ci 52632396603).
- Next step: 6.2.1 — replace `lanes * 3.5` in `game/world/roads/road_mesh.gd` with the pack's `width_mm` (tag, then lanes, then class) and a `RoadsTest` scene printing `PASS: ROAD WIDTH`.
- Blockers — pending, needs the platform: GitHub Actions and the API quota work again (2026-12-29, D-051), so runs are the evidence channel; still needed: raw CI logs, artifact and release-asset downloads (the sandbox reads failure text only through annotations and PR comments), a display and GPU for Forward+, and Geofabrik and Earthdata access or data Checks run on the runner, including pilot terrain compilation after DEM clipping. [Exact requests and prior session records](STATUS-history.md).
- Latest preview release: [preview-0007](https://github.com/freeparkingNY2012/Grand-Theft-Auto-Capital-City/releases/tag/preview-0007) — terrain capture asset `terrain_tiles.10.png`.
