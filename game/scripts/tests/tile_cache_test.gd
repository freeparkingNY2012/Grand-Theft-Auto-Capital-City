extends Node3D
## D-057 step B: the tile cache, checked against a known digest and a temp directory.
##
## Checks: source_hash matches the published SHA-256 of "abc"; tile keys are
## reduced to safe file names; a stored reply loads back byte for byte; a
## different query (source) is a miss; an overwrite replaces the old text; removal
## works. The test directory under user:// is deleted at the end.

const TileCache := preload("res://world/streaming/tile_cache.gd")

const TEST_DIR := "user://tile_cache_test"
const ABC_SHA256 := "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


func _ready() -> void:
	var label: Label = $UI/Label
	var problems: Array = []
	var lines: Array = []

	# 1. the hash is SHA-256 (published test vector) and depends on the query
	var h_abc := TileCache.source_hash("abc")
	var h_q := TileCache.source_hash("[out:json];way[highway];out;")
	var h_q2 := TileCache.source_hash("[out:json];way[building];out;")
	lines.append("sha256(abc) %s" % h_abc.substr(0, 12))
	if h_abc != ABC_SHA256:
		problems.append("source_hash('abc') is not the published SHA-256")
	if h_q == h_q2:
		problems.append("two different queries hashed the same")
	if h_q.length() != 64:
		problems.append("hash is not 64 hex characters")

	# 2. tile keys become safe file names
	var fname := TileCache.file_name("../evil/12_34", h_q)
	if fname.contains("/") or fname.contains(".."):
		problems.append("file name not sanitised: " + fname)
	if not fname.begins_with("___evil_12_34__"):
		problems.append("unexpected file name: " + fname)

	# 3-6. store, load, miss, overwrite, remove
	var cache := TileCache.new()
	cache.cache_dir = TEST_DIR
	var reply := "{\"elements\":[{\"type\":\"node\",\"id\":1}]}"
	var stored := cache.store_tile("tile_12_34", h_q, reply)
	lines.append("stored %s" % str(stored))
	if not stored:
		problems.append("store_tile failed")
	if not cache.has_tile("tile_12_34", h_q):
		problems.append("has_tile false right after store")
	if cache.load_tile("tile_12_34", h_q) != reply:
		problems.append("loaded text differs from stored text")
	if cache.has_tile("tile_12_34", h_q2) or cache.load_tile("tile_12_34", h_q2) != "":
		problems.append("a different query matched the cached tile")
	cache.store_tile("tile_12_34", h_q, "{\"elements\":[]}")
	if cache.load_tile("tile_12_34", h_q) != "{\"elements\":[]}":
		problems.append("overwrite did not replace the stored text")
	if not cache.remove_tile("tile_12_34", h_q) or cache.has_tile("tile_12_34", h_q):
		problems.append("remove_tile did not remove the entry")
	lines.append("miss ok, overwrite ok, removed ok")

	_cleanup()
	_report(label, problems, lines)


func _cleanup() -> void:
	var dir := DirAccess.open(TEST_DIR)
	if dir == null:
		return
	for f in dir.get_files():
		dir.remove(f)
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_DIR))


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
