# Recorded Overpass responses

Tests for live-fetch code run against these files, never against the network.

- `pilot_tile_sample.json`: a **hand-written** reply in the Overpass `out body; >; out skel qt;` JSON shape,
  for a small box in downtown DC (south 38.8920, west -77.0400, north 38.8950, east -77.0350).
  It is NOT a recording of overpass-api.de. The agent sandbox cannot reach it.
  Status: UNVERIFIED against the live service.
- To replace it with a real recording: run the request from `game/world/streaming/osm_client.gd`
  (`OsmClient.build_query(38.8920, -77.0400, 38.8950, -77.0350)`) on a machine with network access,
  save the reply body unchanged, and note the date and the sha256 here.
