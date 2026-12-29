# Step 4.1.1 test: loads the manifest and prints PASS if the index behaves as the Python reference.
extends Node

const MANIFEST := "out/packs/synthetic/manifest.json"


func _ready() -> void:
	var idx := PackIndex.new()
	var path := ProjectSettings.globalize_path("res://").path_join("../" + MANIFEST)
	var ok := idx.load_manifest(path)
	ok = ok and idx.packs.size() == 10
	var near := idx.near(322000.0, 4306000.0, 500.0)
	ok = ok and near.size() >= 1 and near[0] == "P_0_0"
	ok = ok and idx.near(0.0, 0.0, 1000.0).is_empty()
	print("PASS" if ok else "FAIL pack index")
	get_tree().quit(0 if ok else 1)
