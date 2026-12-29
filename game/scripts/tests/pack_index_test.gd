extends Node3D
## Step 4.1.1: the pack index reads out/packs/pilot/manifest.json and answers
## "which packs are near this point". Prints PASS when every expectation holds.
##
## Build the packs first: tools/pack/compile.py --pilot
## Rendered by tools/shot.sh so the result is also a picture.

const PackIndex := preload("res://world/streaming/pack_index.gd")

const MANIFEST_RELATIVE := "../out/packs/pilot/manifest.json"
const EXPECTED_PACKS := 8
const LOAD_RADIUS_MM := 420_000


func _ready() -> void:
	var label: Label = $UI/Label
	var path := ProjectSettings.globalize_path("res://").path_join(MANIFEST_RELATIVE).simplify_path()
	var index := PackIndex.load_manifest(path)
	var problems: Array = []
	var lines: Array = []

	if index.is_empty():
		problems.append("manifest not loaded from " + path)
	else:
		var all := PackIndex.packs(index)
		lines.append("packs: %d" % all.size())
		if all.size() != EXPECTED_PACKS:
			problems.append("expected %d packs, index has %d" % [EXPECTED_PACKS, all.size()])

		var min_x := 0
		var min_y := 0
		var max_x := 0
		var max_y := 0
		for i in all.size():
			var b: Array = all[i]["bounds_mm"]
			if i == 0:
				min_x = int(b[0]); min_y = int(b[1]); max_x = int(b[2]); max_y = int(b[3])
			else:
				min_x = min(min_x, int(b[0])); min_y = min(min_y, int(b[1]))
				max_x = max(max_x, int(b[2])); max_y = max(max_y, int(b[3]))
		var centre := [(min_x + max_x) / 2, (min_y + max_y) / 2]

		lines.append("grid mm x %d..%d y %d..%d" % [min_x, max_x, min_y, max_y])
		lines.append("centre %s" % str(centre))

		var at := PackIndex.ids_at(index, centre)
		lines.append("ids_at(centre): %d %s" % [at.size(), str(at)])
		if at.size() == 0:
			# a centre that lies exactly on a shared cell edge is a degenerate
			# query; report the nearest distances so the failure is readable
			var debug := ""
			for info in all.slice(0, 3):
				debug += " %s:%d" % [str(info["id"]), PackIndex.distance_to_pack_mm(info["bounds_mm"], centre)]
			problems.append("no pack contains the centre of the grid; distances:" + debug)

		# a point that is definitely inside one pack: the middle of the first one
		var first_bounds: Array = all[0]["bounds_mm"]
		var first_centre := [
			(int(first_bounds[0]) + int(first_bounds[2])) / 2,
			(int(first_bounds[1]) + int(first_bounds[3])) / 2,
		]
		var at_first := PackIndex.ids_at(index, first_centre)
		lines.append("ids_at(first pack centre): %s" % str(at_first))
		if not at_first.has(String(all[0]["id"])):
			problems.append("the middle of pack %s does not report that pack" % str(all[0]["id"]))

		var near := PackIndex.ids_near(index, centre, LOAD_RADIUS_MM)
		lines.append("ids_near(centre, 420 m): %d" % near.size())
		if near.size() == 0:
			problems.append("ids_near returned nothing at the centre")
		if near.size() > all.size():
			problems.append("ids_near returned more packs than exist")

		var far_point := [int(centre[0]) + 10_000_000, int(centre[1])]
		var far := PackIndex.ids_near(index, far_point, LOAD_RADIUS_MM)
		lines.append("ids_near(10 km away, 420 m): %d" % far.size())
		if far.size() != 0:
			problems.append("packs reported 10 km away")

		var everything := PackIndex.ids_near(index, centre, 100_000_000)
		lines.append("ids_near(centre, 100 km): %d" % everything.size())
		if everything.size() != all.size():
			problems.append("a 100 km radius missed some packs")

		# a point just inside the first pack must report that pack, and the
		# distance to it must be 0 mm
		var first: Dictionary = all[0]
		var inside := [int(first["bounds_mm"][0]) + 1000, int(first["bounds_mm"][1]) + 1000]
		if not PackIndex.ids_at(index, inside).has(String(first["id"])):
			problems.append("a point inside %s does not report it" % str(first["id"]))
		if PackIndex.distance_to_pack_mm(first["bounds_mm"], inside) != 0:
			problems.append("distance inside a pack is not 0")
		# 500 m east of that pack's east edge is 500 m away, not 0
		var east_of := [int(first["bounds_mm"][2]) + 500_000, int(first["bounds_mm"][1]) + 1000]
		if PackIndex.distance_to_pack_mm(first["bounds_mm"], east_of) != 500_000:
			problems.append("distance east of a pack is not 500 m")

	_report(label, problems, lines, "PACK INDEX")


func _report(label: Label, problems: Array, lines: Array, what: String) -> void:
	var text := ""
	for line in lines:
		text += String(line) + "\n"
	if problems.is_empty():
		print("PASS: %s %s" % [what, "; ".join(PackedStringArray(lines))])
		label.text = "PASS  " + what + "\n" + text
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var joined := ""
		for problem in problems:
			joined += String(problem) + "\n"
		print("FAIL: %s %s" % [what, joined.strip_edges()])
		label.text = "FAIL  " + what + "\n" + joined + "\n" + text
		label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
		get_tree().quit(2)
