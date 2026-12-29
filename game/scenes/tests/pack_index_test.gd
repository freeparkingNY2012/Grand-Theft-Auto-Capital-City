extends Node
## Godot test scene for the pack index (step 4.1.1).
##
## Loads out/packs/pilot/manifest.json via the pack index, then calls near()
## at a point inside the pilot bounds and prints PASS if at least one pack is
## returned, FAIL otherwise. Run headless with:
##   godot --headless --script game/scenes/tests/pack_index_test.gd
## (the scene's _ready runs the check on startup.)

const MANIFEST_PATH := "out/packs/pilot/manifest.json"

var _index_script: Script


func _ready() -> void:
	_index_script = load("res://world/streaming/pack_index.gd")
	var index = _index_script.new()
	index.load_manifest(MANIFEST_PATH)
	var ids: Array = index.pack_ids()
	if ids.is_empty():
		print("FAIL: pack index found no packs in " + MANIFEST_PATH)
		get_tree().quit(1)
		return
	# Sample a point from the first pack's bounds and ask what is near it.
	var first: Dictionary = index.bounds_of(ids[0])
	var x: float = (float(first.get("west", 0.0)) + float(first.get("east", 0.0))) * 0.5
	var y: float = (float(first.get("south", 0.0)) + float(first.get("north", 0.0))) * 0.5
	var near: Array = index.near(x, y, 520.0)
	if near.size() >= 1:
		print("PASS")
		get_tree().quit(0)
	else:
		print("FAIL: near(" + str(x) + ", " + str(y) + ") returned no packs")
		get_tree().quit(1)
