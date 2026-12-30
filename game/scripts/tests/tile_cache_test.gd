extends Node3D
## D-057 step B: the disk tile cache. Uses a scratch directory under user://,
## checks a store/load round trip, a source-hash miss, a tampered reply, a missing
## sidecar, and removal. No network.

const TileCache := preload("res://world/streaming/tile_cache.gd")
const OsmClient := preload("res://world/streaming/osm_client.gd")

const FIXTURE_RELATIVE := "../tests/fixtures/overpass/pilot_tile_sample.json"
const DIR := "user://cache_test/"
const KEY := "pilot_tile"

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
	var reply := f.get_as_text()
	f.close()

	var src := TileCache.source_hash(OsmClient.build_query(38.892, -77.04, 38.895, -77.035))
	_clear()

	# 1. empty cache misses
	var miss0 := TileCache.load_entry(DIR, KEY, src)
	if bool(miss0["hit"]):
		problems.append("hit on an empty cache")

	# 2. store, then load returns the same bytes
	var err := TileCache.store(DIR, KEY, src, reply, 1767100000)
	if err != OK:
		problems.append("store failed: %d" % err)
	var hit := TileCache.load_entry(DIR, KEY, src)
	lines.append("round trip hit=%s" % str(hit["hit"]))
	if not bool(hit["hit"]) or String(hit["text"]) != reply:
		problems.append("round trip did not return the stored reply (%s)" % String(hit["reason"]))

	# 3. the parsed reply is still valid after the round trip
	var parsed := OsmClient.parse(String(hit["text"]))
	if not bool(parsed["ok"]) or parsed["nodes"].size() != 5:
		problems.append("cached reply no longer parses to 5 nodes")

	# 4. a different query (source hash) misses
	var other := TileCache.load_entry(DIR, KEY, TileCache.source_hash("changed query"))
	if bool(other["hit"]):
		problems.append("hit for a different source hash")
	lines.append("other source: %s" % String(other["reason"]))

	# 5. a tampered reply is a miss, not data
	var tile_file := DIR.path_join(TileCache.entry_name(KEY, src)) + ".json"
	var w := FileAccess.open(ProjectSettings.globalize_path(tile_file), FileAccess.WRITE)
	w.store_string(reply + " ")
	w.close()
	var tampered := TileCache.load_entry(DIR, KEY, src)
	lines.append("tampered: %s" % String(tampered["reason"]))
	if bool(tampered["hit"]) or String(tampered["reason"]) != "hash mismatch":
		problems.append("tampered reply was not rejected by hash")

	# 6. a missing sidecar is a miss
	TileCache.store(DIR, KEY, src, reply, 1767100000)
	DirAccess.remove_absolute(ProjectSettings.globalize_path(DIR.path_join(TileCache.entry_name(KEY, src)) + ".meta.json"))
	var no_meta := TileCache.load_entry(DIR, KEY, src)
	if bool(no_meta["hit"]):
		problems.append("hit with the sidecar missing")

	# 7. remove clears the entry
	TileCache.store(DIR, KEY, src, reply, 1767100000)
	var removed := TileCache.remove_entry(DIR, KEY, src)
	if not removed or bool(TileCache.load_entry(DIR, KEY, src)["hit"]):
		problems.append("remove_entry left the entry behind")

	_clear()
	_report(label, problems, lines)


func _clear() -> void:
	var d := DirAccess.open(DIR)
	if d == null:
		return
	for name in d.get_files():
		DirAccess.remove_absolute(ProjectSettings.globalize_path(DIR.path_join(name)))


func _report(label: Label, problems: Array, lines: Array) -> void:
	var text := ""
	for line in lines:
		text += String(line) + "\n"
	if problems.is_empty():
		print("PASS: TILE CACHE %s" % "; ".join(PackedStringArray(lines)))
		label.text = "PASS  TILE CACHE\n" + text
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var joined := ""
		for p in problems:
			joined += String(p) + "\n"
		print("FAIL: TILE CACHE %s" % joined.strip_edges())
		label.text = "FAIL  TILE CACHE\n" + joined + "\n" + text
		label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
		get_tree().quit(2)
