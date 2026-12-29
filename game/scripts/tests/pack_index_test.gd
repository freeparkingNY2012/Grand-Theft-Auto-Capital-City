extends Node3D
## Step 4.1.1: load out/packs/pilot/manifest.json and print PASS when the
## pack index returns the packs near a known synthetic point. tools/shot.sh
## renders it, so the result is also a picture (PASS label or the problem).
##
## Build the packs first: python3 tools/pack/compile.py --pilot

const PackIndex := preload("res://world/streaming/pack_index.gd")

const MANIFEST_RELATIVE := "../out/packs/pilot/manifest.json"
const LON := -77.019
const LAT := 38.8965


func _ready() -> void:
	var base := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	var manifest_path := base.path_join(MANIFEST_RELATIVE).simplify_path()
	var label: Label = $UI/Label
	var manifest: Dictionary = PackIndex.load_manifest(manifest_path)
	var problems: Array = []

	var ids: Array = PackIndex.pack_ids(manifest)
	if ids.size() != 8:
		problems.append("manifest holds %d packs, expected 8 (%s)" % [ids.size(), manifest_path])

	var at: Array = PackIndex.packs_at(manifest, LON, LAT)
	if not at.has("P_2_1"):
		problems.append("packs_at(%s, %s) = %s, expected P_2_1" % [LON, LAT, at])

	var near: Array = PackIndex.packs_near(manifest, LON, LAT, 0.05)
	if near.is_empty() or near[0] != "P_2_1":
		problems.append("packs_near first = %s, expected P_2_1" % [near])

	if problems.is_empty():
		print("PASS: packs=%d at=%s near=%s" % [ids.size(), at, near])
		label.text = "PASS\npacks: %d\nat: %s\nnear: %s" % [ids.size(), at, near]
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		for problem in problems:
			push_error(String(problem))
			print("FAIL: " + String(problem))
		label.text = "FAIL\n" + "\n".join(PackedStringArray(problems))
		label.add_theme_color_override("font_color", Color(0.95, 0.55, 0.55))
