extends Node
## Godot test scene for the DCP1 reader (step 2.5.2).
##
## Reads one pack from out/packs/test/ and prints PASS if the record count
## is right, FAIL otherwise. Run headless with:
##   godot --headless --script game/scenes/tests/reader_test.gd
## (the scene's _ready runs the check on startup.)

const PACK_PATH := "out/packs/test/test.pack"
const EXPECTED_ROADS := 2

var _reader_script: Script


func _ready() -> void:
	_reader_script = load("res://world/streaming/dcp1_reader.gd")
	var result: Dictionary = _reader_script.call("read_pack", PACK_PATH)
	if result.is_empty():
		print("FAIL: reader returned no result for " + PACK_PATH)
		get_tree().quit(1)
		return
	var records: Dictionary = result.get("records", {})
	var roads: Array = records.get("road", [])
	if roads.size() == EXPECTED_ROADS:
		print("PASS")
		get_tree().quit(0)
	else:
		print("FAIL: expected " + str(EXPECTED_ROADS) + " roads, got " + str(roads.size()))
		get_tree().quit(1)
