extends Node
## Step 4.1.1: load the synthetic pilot manifest and check packs_near.
## Cell P_1_0 spans lon -77.0395..-77.0260, lat 38.8830..38.8920, so its
## centre (-77.03275, 38.8875) must resolve to P_1_0.

func _ready() -> void:
	var path := ProjectSettings.globalize_path("res://../out/packs/pilot/manifest.json")
	var index := PackIndex.new()
	if not index.load_manifest(path):
		print("FAIL manifest load failed: ", path)
		return
	var near := index.packs_near(-77.03275, 38.8875)
	print("packs_near centre of P_1_0 -> ", near, " all=", index.pack_ids())
	if near.size() == 1 and near[0] == "P_1_0" and index.pack_ids().size() == 8:
		print("PASS")
	else:
		print("FAIL packs_near")
