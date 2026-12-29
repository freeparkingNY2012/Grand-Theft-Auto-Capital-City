# Step 2.5.2: reads one DCP1 pack and prints PASS if the record counts match the header.
# Path: env DCP1_PACK, else out/packs/test/parity.dcp1 next to the game folder.
extends Node

const DEFAULT_PACK := "out/synthetic/parity.dcp1"


func _ready() -> void:
	var path := OS.get_environment("DCP1_PACK")
	if path == "":
		path = ProjectSettings.globalize_path("res://").path_join("../" + DEFAULT_PACK)
	var pack := DCP1Reader.read_pack(path)
	if pack.is_empty():
		print("FAIL read_pack returned nothing: ", path)
		get_tree().quit(1)
		return
	var roads: Array = pack["records"]["road"]
	var buildings: Array = pack["records"]["building"]
	var ok := roads.size() == int(pack["counts"]["road"]) and buildings.size() == int(pack["counts"]["building"])
	print("COUNTS road=%d building=%d" % [roads.size(), buildings.size()])
	print("PASS" if ok else "FAIL counts differ from header")
	get_tree().quit(0 if ok else 1)
