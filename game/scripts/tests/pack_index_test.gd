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

		# The grid is made of cells reprojected from lon/lat into EPSG:32618, so
		# each cell is a slightly rotated rectangle. Its axis-aligned box is
		# therefore wider than the cell and offset from it: the boxes of one
		# column overlap the next by ~22 m and leave a ~26 m gap between rows.
		# The centre of the union of all boxes lands in such a gap (measured:
		# 324290590, 4306742834 mm sits between P_2_0's north edge and P_2_1's
		# south edge, and 298 mm west of P_2_1), so "the middle of the grid is
		# inside a pack" is simply false for this grid. D-022.
		#
		# What must hold instead: every pack reports itself at its own centre.
		var missed: Array = []
		for pack in all:
			var b: Array = pack["bounds_mm"]
			var mid := [int(b[0]) + (int(b[2]) - int(b[0])) / 2, int(b[1]) + (int(b[3]) - int(b[1])) / 2]
			var at_pack := PackIndex.ids_at(index, mid)
			if not at_pack.has(String(pack["id"])):
				missed.append(String(pack["id"]))
			if PackIndex.distance_to_pack_mm(b, mid) != 0:
				problems.append("distance at the centre of %s is not 0" % str(pack["id"]))
		lines.append("ids_at(own centre): %d of %d packs" % [all.size() - missed.size(), all.size()])
		if not missed.is_empty():
			problems.append("these packs do not report themselves at their own centre: " + ", ".join(PackedStringArray(missed)))

		# every point inside one pack must be inside at least one pack
		var covered := 0
		for pack in all:
			var b2: Array = pack["bounds_mm"]
			var probe := [int(b2[0]) + 1000, int(b2[1]) + 1000]
			if PackIndex.ids_at(index, probe).size() > 0:
				covered += 1
		if covered != all.size():
			problems.append("only %d of %d packs contain a point just inside themselves" % [covered, all.size()])

		var centre := [int(all[0]["bounds_mm"][0]), int(all[0]["bounds_mm"][1])]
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
