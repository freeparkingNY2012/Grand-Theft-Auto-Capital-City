extends Node3D
## Step 4.1.1 test scene: synthetic manifest from tools/pack/compile.py
## (D-016) must index 8 packs and locate a known pilot-box point in exactly
## one pack. Prints PASS/FAIL; run via tools/shot.sh (CI has Godot, the
## sandbox does not).

const PackIndexScript := preload("res://world/streaming/pack_index.gd")


func _ready() -> void:
	var idx = PackIndexScript.load_from_manifest("out/packs/pilot/manifest.json")
	var ids: Array = idx.pack_ids()
	var here: Array = idx.packs_at(-77.040, 38.897)
	if ids.size() == 8 and here.size() == 1:
		print("PASS pack-index packs=", ids.size(), " here=", here)
	else:
		print("FAIL pack-index packs=", ids.size(), " here=", here)
