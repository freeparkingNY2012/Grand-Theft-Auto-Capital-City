extends Node3D

## Recorded-response test for OsmClient (LIVE_STREAMING.md step A).
##
## Loads a recorded Overpass JSON fixture and verifies that parse_response()
## produces records with OSM / PROC / UNKNOWN src provenance. Runs without
## network. The fixture is embedded inline so the test needs no file access.

const OsmClient := preload("res://world/streaming/osm_client.gd")

## Small recorded Overpass response (two nodes, one building way, one road way,
## one water way). Coordinates near the White House, Washington DC.
const FIXTURE_JSON = """{
  "version": 0.6,
  "generator": "Overpass API",
  "elements": [
    { "type": "node", "id": 1001, "lat": 38.8959399, "lon": -77.0196338 },
    { "type": "node", "id": 1002, "lat": 38.8959899, "lon": -77.0195838 },
    { "type": "node", "id": 1003, "lat": 38.8959899, "lon": -77.0196338 },
    { "type": "node", "id": 1004, "lat": 38.8959399, "lon": -77.0195838 },
    {
      "type": "way",
      "id": 910111213,
      "nodes": [1001, 1002, 1003, 1004, 1001],
      "tags": {
        "building": "yes",
        "name": "Example Building",
        "building:levels": "5"
      }
    },
    {
      "type": "way",
      "id": 910111215,
      "nodes": [1001, 1002],
      "tags": {
        "highway": "residential",
        "name": "5th Street NW",
        "lanes": "2",
        "oneway": "no",
        "maxspeed": "25 mph",
        "surface": "asphalt"
      }
    },
    {
      "type": "way",
      "id": 910111214,
      "nodes": [1001, 1002, 1003, 1004, 1001],
      "tags": {
        "natural": "water",
        "waterway": "riverbank"
      }
    }
  ]
}"""

var client := null
var problems := []
var lines := []

func _ready() -> void:
	client = OsmClient.new()
	var result := client.parse_response(FIXTURE_JSON)

	if result.is_empty():
		problems.append("parse_response returned empty dictionary")
		_report("FAIL")
		return

	# --- roads ---
	var roads := result.get("roads", [])
	if roads.size() != 1:
		problems.append("expected 1 road, got %d" % roads.size())
	else:
		var r := roads[0]
		if int(r.get("osm_id", -1)) != 910111215:
			problems.append("road osm_id mismatch: %d" % int(r.get("osm_id", -1)))
		if String(r.get("highway", "")) != "residential":
			problems.append("road highway mismatch: %s" % String(r.get("highway", "")))
		if String(r.get("src_highway", "")) != "OSM":
			problems.append("road src_highway not OSM: %s" % String(r.get("src_highway", "")))
		var xy := r.get("xy", [])
		if xy.size() < 2:
			problems.append("road xy has %d points, expected >= 2" % xy.size())
		lines.append("road: %s %s lanes=%d oneway=%d maxspeed=%d src=%s" % [
			int(r.get("osm_id", -1)), String(r.get("name", "")),
			int(r.get("lanes", 0)), int(r.get("oneway", 0)), int(r.get("maxspeed_kmh", 0)),
			String(r.get("src_highway", ""))])

	# --- buildings ---
	var buildings := result.get("buildings", [])
	if buildings.size() != 1:
		problems.append("expected 1 building, got %d" % buildings.size())
	else:
		var b := buildings[0]
		if int(b.get("osm_id", -1)) != 910111213:
			problems.append("building osm_id mismatch: %d" % int(b.get("osm_id", -1)))
		if int(b.get("levels", -1)) != 5:
			problems.append("building levels mismatch: %d" % int(b.get("levels", -1)))
		if int(b.get("height_mm", -1)) != 5 * 3200:
			problems.append("building height_mm mismatch: %d (expected %d)" % [
				int(b.get("height_mm", -1)), 5 * 3200])
		if String(b.get("src_height", "")) != "PROC":
			problems.append("building src_height not PROC: %s" % String(b.get("src_height", "")))
		if String(b.get("src_levels", "")) != "OSM":
			problems.append("building src_levels not OSM: %s" % String(b.get("src_levels", "")))
		lines.append("building: %s levels=%d height_mm=%d src_height=%s" % [
			int(b.get("osm_id", -1)), int(b.get("levels", 0)), int(b.get("height_mm", 0)),
			String(b.get("src_height", ""))])

	# --- water ---
	var water := result.get("water", [])
	if water.size() != 1:
		problems.append("expected 1 water feature, got %d" % water.size())
	else:
		var w := water[0]
		if int(w.get("osm_id", -1)) != 910111214:
			problems.append("water osm_id mismatch: %d" % int(w.get("osm_id", -1)))
		if String(w.get("src_type", "")) != "OSM":
			problems.append("water src_type not OSM: %s" % String(w.get("src_type", "")))
		lines.append("water: %s natural=%s src=%s" % [
			int(w.get("osm_id", -1)), String(w.get("natural", "")), String(w.get("src_type", ""))])

	# --- all xy are int64 millimetres in DC range ---
	for rtype in ["roads", "buildings", "water"]:
		var arr := result.get(rtype, [])
		for rec in arr:
			var xy := rec.get("xy", [])
			for pt in xy:
				if pt.size() < 2:
					problems.append("xy point has %d coordinates" % pt.size())
					continue
				var x := int(pt[0])
				var y := int(pt[1])
				if x < 200_000_000 or x > 500_000_000:
					problems.append("easting out of DC range: %d" % x)
				if y < 4_000_000_000 or y > 4_600_000_000:
					problems.append("northing out of DC range: %d" % y)

	# --- no UNKNOWN src for OSM fixture data ---
	for rtype in ["roads", "buildings", "water"]:
		var arr := result.get(rtype, [])
		for rec in arr:
			for key in rec.keys():
				if key.startswith("src_"):
					var v := String(rec.get(key, ""))
					if v == "UNKNOWN":
						problems.append("%s.%s is UNKNOWN for OSM fixture data" % [rtype, key])

	if problems.is_empty():
		print("PASS: OSM client recorded-response test")
		print("  " + lines.join("\n  "))
	else:
		var joined := ""
		for p in problems:
			joined += str(p) + "\n"
		print("FAIL: " + joined.strip_edges())
		get_tree().quit(2)
