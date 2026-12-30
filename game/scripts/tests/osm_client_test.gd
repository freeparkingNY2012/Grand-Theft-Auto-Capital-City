extends Node3D
## D-057 step A: the OSM client, tested against a recorded Overpass reply.
##
## No network: the transport returns tests/fixtures/overpass/pilot_tile_sample.json
## (hand-written, labelled UNVERIFIED in tests/fixtures/overpass/README.md).
## Checks: the query has the bbox, the reply parses to 5 nodes and 3 ways, a second
## call for the same tile is served from the cache (one request in total), and an
## HTTP error is returned as an error and is not cached.

const OsmClient := preload("res://world/streaming/osm_client.gd")

const FIXTURE_RELATIVE := "../tests/fixtures/overpass/pilot_tile_sample.json"
const SOUTH := 38.8920
const WEST := -77.0400
const NORTH := 38.8950
const EAST := -77.0350

var _requests := 0
var _reply_code := 200
var _reply_text := ""


func _ready() -> void:
	var label: Label = $UI/Label
	var problems: Array = []
	var lines: Array = []

	var path := ProjectSettings.globalize_path("res://").path_join(FIXTURE_RELATIVE).simplify_path()
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		problems.append("fixture not found: " + path)
		_report(label, problems, lines)
		return
	var fixture_text := f.get_as_text()

	# 1. the query carries the bbox and the four kinds
	var q := OsmClient.build_query(SOUTH, WEST, NORTH, EAST)
	if not q.contains("38.892000,-77.040000,38.895000,-77.035000"):
		problems.append("query does not carry the bbox")
	for kind in ["highway", "building", "waterway", "water", "landuse"]:
		if not q.contains(kind):
			problems.append("query lacks " + kind)

	# 2. the recorded reply parses
	var parsed := OsmClient.parse(fixture_text)
	lines.append("nodes %d, ways %d" % [parsed["nodes"].size(), parsed["ways"].size()])
	if not bool(parsed["ok"]):
		problems.append("fixture did not parse: " + String(parsed["error"]))
	elif parsed["nodes"].size() != 5 or parsed["ways"].size() != 3:
		problems.append("expected 5 nodes and 3 ways, got %d and %d" % [parsed["nodes"].size(), parsed["ways"].size()])

	# 3. one request, then a cache hit
	var client := OsmClient.new()
	_reply_code = 200
	_reply_text = fixture_text
	_requests = 0
	var first := client.fetch_now("pilot_tile", SOUTH, WEST, NORTH, EAST, Callable(self, "_recorded"))
	var second := client.fetch_now("pilot_tile", SOUTH, WEST, NORTH, EAST, Callable(self, "_recorded"))
	lines.append("requests %d, cached %s" % [_requests, str(client.has_tile("pilot_tile"))])
	if not bool(first.get("ok", false)) or not bool(second.get("ok", false)):
		problems.append("the recorded reply was not accepted")
	if _requests != 1:
		problems.append("expected 1 request for the tile, made %d" % _requests)
	if not client.has_tile("pilot_tile"):
		problems.append("the parsed tile was not cached")
	if client.is_busy():
		problems.append("client still marked busy after a synchronous fetch")

	# 4. an HTTP error is an error and is not cached
	var errs := OsmClient.new()
	_reply_code = 503
	_reply_text = "server busy"
	_requests = 0
	var bad := errs.fetch_now("error_tile", SOUTH, WEST, NORTH, EAST, Callable(self, "_recorded"))
	lines.append("503: ok=%s cached=%s" % [str(bad.get("ok", true)), str(errs.has_tile("error_tile"))])
	if bool(bad.get("ok", true)):
		problems.append("an HTTP 503 was accepted as a tile")
	if errs.has_tile("error_tile"):
		problems.append("an HTTP 503 was cached")

	# 5. a 200 reply that is not Overpass JSON is an error
	_reply_code = 200
	_reply_text = "<html>not json</html>"
	var junk := OsmClient.parse(_reply_text)
	if bool(junk["ok"]):
		problems.append("non-JSON reply parsed as OK")

	_report(label, problems, lines)


## The recorded transport. Counts calls and returns the recorded reply.
func _recorded(_url: String, _query: String) -> Dictionary:
	_requests += 1
	return {"code": _reply_code, "text": _reply_text}


func _report(label: Label, problems: Array, lines: Array) -> void:
	var text := ""
	for line in lines:
		text += String(line) + "\n"
	if problems.is_empty():
		var summary := "; ".join(PackedStringArray(lines))
		print("PASS: OSM CLIENT %s" % summary)
		label.text = "PASS  OSM CLIENT\n" + text
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var joined := ""
		for p in problems:
			joined += String(p) + "\n"
		print("FAIL: OSM CLIENT %s" % joined.strip_edges())
		label.text = "FAIL  OSM CLIENT\n" + joined + "\n" + text
		label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
		get_tree().quit(2)
