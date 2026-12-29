extends Node3D
## Step 4.1.1 test: load config/pack_grid.csv through pack_index.gd and check
## a known point near the pilot centre resolves to the expected pack.
## Prints PASS/FAIL; the Shot node saves the PNG under tools/shot.sh.

const PackIndex := preload("res://world/streaming/pack_index.gd")


func _ready() -> void:
	var label: Label = $UI/Label
	var grid: Array = PackIndex.load_grid(PackIndex.default_grid_path())
	var problems: Array = []
	if grid.size() != 8:
		problems.append("grid has %d rows, expected 8" % grid.size())
	# (-77.032, 38.887) sits inside P_1_0 (west -77.0395..-77.026, south 38.883..38.892).
	var at := PackIndex.pack_at(-77.032, 38.887, grid)
	if at != "P_1_0":
		problems.append("pack_at centre-west = %r, expected P_1_0" % at)
	var near: Array = PackIndex.pack_ids_near(-77.032, 38.887, 100.0, grid, {})
	if not near.has("P_1_0"):
		problems.append("near(100 m) = %s, expected to contain P_1_0" % str(near))
	if problems.is_empty():
		print("PASS: pack_at=P_1_0 near=%s grid=%d" % [str(near), grid.size()])
		label.text = "PASS\npack_at P_1_0\nnear100m: " + str(near)
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var joined := ""
		for p in problems:
			joined += String(p) + "\n"
		print("FAIL: " + joined.strip_edges())
		label.text = "FAIL\n" + joined
		label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
