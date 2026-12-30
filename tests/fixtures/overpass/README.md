# Recorded Overpass responses

Tests for live-fetch code run against these files, never against the network.

- `pilot_tile_sample.json`: a **hand-written** reply in the Overpass `out body; >; out skel qt;` JSON shape,
  for a small box in downtown DC (south 38.8920, west -77.0400, north 38.8950, east -77.0350).
  It is NOT a recording of overpass-api.de. The agent sandbox cannot reach it.
  Status: UNVERIFIED against the live service.
- To replace it with a real recording: run the request from `game/world/streaming/osm_client.gd`
  (`OsmClient.build_query(38.8920, -77.0400, 38.8950, -77.0350)`) on a machine with network access,
  save the reply body unchanged, and note the date and the sha256 here.

## pilot_mall_box.json

- Area: 38.8880 to 38.8920 N, -77.0400 to -77.0340 E (about 0.4 km by 0.5 km, around the National Mall, inside the pilot box in config/pilot.yaml).
- Query: `pilot_mall_box.query.txt` (ways with `highway`, `building` or `natural=water`, plus member nodes, `out body; >; out skel qt;`).
- Endpoint: https://overpass.kumi.systems/api/interpreter (POST), HTTP 200.
- Fetched: 2026-12-30T06:55:44Z (UTC, sandbox clock). OSM base timestamp in the response: 2026-12-30T06:54:34Z.
- Size: 123461 bytes.
- Element counts (recounted with python3 json, this session): 113 ways, 944 nodes; 96 ways with `highway`, 13 with `building`, 4 with `natural=water`.
- sha256: 57c4f4dfae69daa8bb3fc920b7d3cef0c1c3a5f653edc1e2bb51758417efea20
- Overpass copyright string, as returned: The data included in this document is from www.openstreetmap.org. The data is made available under ODbL.

## Attribution (ODbL)

Map data © OpenStreetMap contributors, available under the Open Database License. https://www.openstreetmap.org/copyright

This file is a copy of OSM data. The licence applies to it, and the game must show the attribution wherever this data is shown.

## Notes

- One request was made. No rate limit beyond that was used.
- Overpass is a shared service. The public main instance (overpass-api.de) did not respond from this sandbox (HTTP 000); this mirror did.
- Status: VERIFIED for the fetch in this session (command and output above). The live client against this data is not built yet.
