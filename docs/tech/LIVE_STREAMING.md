# Live streaming from OpenStreetMap — direction (D-057)

Status: **direction decided by the owner**, implementation not started. Written by the head agent.

## What changes
The game no longer depends on a pre-built region. When the player moves, the game asks public services for the data around them, builds it, and keeps a local cache. The pre-built packs (DCP1, DCP2, the offline compiler) stay in the repo and come back later as a performance layer, not as the source of the world.

## Order of work
1. **Fetch.** A runtime client asks for the data near the camera: OpenStreetMap through Overpass (or OSM vector tiles, if they are faster), for roads, buildings, water, and landuse. It returns JSON or vector tiles, not packs.
2. **Cache.** Every response is stored on disk under `user://cache/`, keyed by tile and by source version. A cached tile is used before any network call.
3. **Build.** The existing mesh code (`road_mesh.gd`, `water_mesh.gd`, terrain) is fed from the fetched records. The records keep the same `src` provenance the packs used (OSM, PROC, UNKNOWN), per `VISION.md` pillar 1.
4. **Fallbacks.** When a service is down, slow, or rate-limited, the game shows the cached tile, or a flat placeholder marked `src=PROC`. It never blocks the frame.
5. **Packs later.** Once live streaming works, the compiler produces packs from the same records. The game reads a pack when one exists and falls back to live fetch when it does not. The pack path is a speed-up, and it is measured against the live path with `tools/bench.sh`.

## Constraints that shape the work
- **Attribution.** OpenStreetMap data is ODbL. The game shows "© OpenStreetMap contributors" on screen and in every export. This is a release requirement, not optional.
- **Rate limits.** Overpass is a shared public service. Use one request per tile, a cache, and a single outstanding request per client. Never query per frame.
- **Sandbox cannot reach these services.** The agent sandbox allows only github.com, npm, and pypi, so live fetches cannot run there. Tests use recorded responses (fixtures under `tests/fixtures/overpass/`). A live check runs on the owner's machine, or on a runner with network access, and its result is reported with a run ID or a file hash, labelled VERIFIED or UNVERIFIED.
- **Determinism is weaker.** Live data changes over time, so every build stores the response hash and the time it was fetched. Two runs can differ; that is recorded, not hidden.

## First steps for the team (to be ticked as they land)
- A: `game/world/streaming/osm_client.gd`: one tile request, parsed, cached, with a recorded-response test.
- B: `game/world/streaming/tile_cache.gd`: disk cache keyed by tile and source hash.
- C: wire the client into `keep_near.gd`, so tiles load on approach and unload beyond 520 m (the existing rule).
- D: fallback placeholder, marked `src=PROC`, with a visible label in the capture.
- E: attribution text on screen and in exports.
