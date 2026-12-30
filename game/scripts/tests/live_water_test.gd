extends Node3D
## D-057 step C (water part): live water records to rings, tested on a SYNTHETIC
## parsed tile. The tile is built in code, stringified to JSON and parsed by
## osm_client.gd, so node ids arrive as floats, the case that needs the int cast.
## Checks: the closed natural=water way becomes one 4-point ring of about 87 m by
## 122 m; an open waterway line is skipped; a closed building is skipped; a water
## way with a missing node is skipped; the ring sits near the origin.

const OsmClient := preload("res://world/streaming/osm_client.gd")
const LiveWater := preload("res://world/streaming/live_water.gd")
const WaterMesh := preload("res://world/water/water_mesh.gd")
const LiveWaterFeed := preload("res://world/streaming/live_water_feed.gd")

const ORIGIN_LON := -77.0400
const ORIGIN_LAT := 38.8920


func _ready() -> void:
	var label: Label = $UI/Label
	var problems: Array = []
	var lines: Array = []

	var origin := WaterMesh.to_utm18n(ORIGIN_LON, ORIGIN_LAT)
	var elements: Array = []
	# a 0.001 deg square of water, closed (first node repeated)
	var sq := [[1, -77.0400, 38.8920], [2, -77.0390, 38.8920], [3, -77.0390, 38.8931], [4, -77.0400, 38.8931]]
	for n in sq:
		elements.append({"type": "node", "id": n[0], "lat": n[2], "lon": n[1]})
	elements.append({"type": "way", "id": 100, "tags": {"natural": "water"}, "nodes": [1, 2, 3, 4, 1]})
	# an open waterway line: not an area
	elements.append({"type": "node", "id": 11, "lat": 38.8920, "lon": -77.0380})
	elements.append({"type": "node", "id": 12, "lat": 38.8925, "lon": -77.0370})
	elements.append({"type": "way", "id": 101, "tags": {"waterway": "river"}, "nodes": [11, 12]})
	# a closed building: not water
	elements.append({"type": "node", "id": 21, "lat": 38.8910, "lon": -77.0410})
	elements.append({"type": "node", "id": 22, "lat": 38.8910, "lon": -77.0405})
	elements.append({"type": "node", "id": 23, "lat": 38.8915, "lon": -77.0405})
	elements.append({"type": "way", "id": 102, "tags": {"building": "yes"}, "nodes": [21, 22, 23, 21]})
	# a closed water way that names a node the reply does not contain
	elements.append({"type": "way", "id": 103, "tags": {"natural": "water"}, "nodes": [1, 2, 99, 1]})

	var text := JSON.stringify({"elements": elements})
	var parsed := OsmClient.parse(text)
	if not bool(parsed["ok"]):
		problems.append("synthetic tile did not parse: " + String(parsed["error"]))

	var rings := LiveWater.rings_from_tile(parsed, origin)
	lines.append("rings %d" % rings.size())
	if rings.size() != 1:
		problems.append("expected 1 water ring, got %d" % rings.size())
	else:
		var ring: Array = rings[0]
		lines.append("ring points %d" % ring.size())
		if ring.size() != 4:
			problems.append("expected a 4-point ring, got %d" % ring.size())
		else:
			var min_x := INF
			var max_x := -INF
			var min_z := INF
			var max_z := -INF
			for p in ring:
				min_x = minf(min_x, p.x)
				max_x = maxf(max_x, p.x)
				min_z = minf(min_z, p.z)
				max_z = maxf(max_z, p.z)
			var width := max_x - min_x
			var depth := max_z - min_z
			lines.append("size %.0f m x %.0f m" % [width, depth])
			if absf(width - 87.0) > 6.0 or absf(depth - 122.0) > 6.0:
				problems.append("ring size off: %.1f x %.1f m (expected about 87 x 122)" % [width, depth])
			if absf(min_x) > 200.0 or absf(min_z) > 200.0:
				problems.append("ring is not near the origin")

	# 5. the feed: one mesh per tile key, replaced not duplicated, removed on request
	var host := Node3D.new()
	add_child(host)
	var first := LiveWaterFeed.apply_tile(host, "T1", parsed, origin)
	var second := LiveWaterFeed.apply_tile(host, "T1", parsed, origin)
	lines.append("feed children %d" % host.get_child_count())
	if first == null or second == null:
		problems.append("apply_tile returned null for a tile with water")
	elif host.get_child_count() != 1 or host.get_node_or_null("LiveWater_T1") == null:
		problems.append("expected one LiveWater_T1 child after two applies, got %d" % host.get_child_count())
	LiveWaterFeed.remove_tile(host, "T1")
	if host.get_child_count() != 0:
		problems.append("remove_tile left %d children" % host.get_child_count())
	var none := LiveWaterFeed.apply_tile(host, "T2", {"nodes": {}, "ways": []}, origin)
	if none != null or host.get_child_count() != 0:
		problems.append("a tile with no water made a mesh")

	_report(label, problems, lines)


func _report(label: Label, problems: Array, lines: Array) -> void:
	var text := ""
	for line in lines:
		text += String(line) + "\n"
	if problems.is_empty():
		var summary := "; ".join(PackedStringArray(lines))
		print("PASS: LIVE WATER %s" % summary)
		label.text = "PASS  LIVE WATER\n" + text
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var joined := ""
		for p in problems:
			joined += String(p) + "\n"
		print("FAIL: LIVE WATER %s" % joined.strip_edges())
		label.text = "FAIL  LIVE WATER\n" + joined + "\n" + text
		label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
		get_tree().quit(2)
