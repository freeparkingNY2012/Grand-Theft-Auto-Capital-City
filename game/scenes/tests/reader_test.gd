extends Node3D
## Step 2.5.2: read one DCP1 pack from out/packs/test/ and print PASS when the
## record counts are what the fixture says. tools/shot.sh renders it, so the
## result is also a picture: the label shows PASS or the problem.
##
## Build the fixture first: python3 tools/pack/write_test_pack.py
## The Shot node (scripts/shot_mode.gd) saves the PNG and quits; this script
## only does the read and prints PASS/FAIL lines (body_sha256=... for parity).

const Reader := preload("res://world/streaming/dcp1_reader.gd")

const EXPECTED := {"road": 3, "building": 2}
const PACK_RELATIVE := "../out/packs/test/P_0_0.dcp"


func _ready() -> void:
	var pack_path := ProjectSettings.globalize_path("res://").path_join(PACK_RELATIVE).simplify_path()
	var label: Label = $UI/Label
	var result: Dictionary = Reader.read_pack(pack_path)
	var problems: Array = []

	if result.is_empty():
		problems.append("reader returned nothing for " + pack_path)
	else:
		print("body_sha256=" + String(result.get("body_sha256", "")))
		var records: Dictionary = result.get("records", {})
		for rtype in EXPECTED:
			var got := -1
			if records.has(rtype):
				got = (records[rtype] as Array).size()
			if got != int(EXPECTED[rtype]):
				problems.append("%s: %d records, fixture says %d" % [rtype, got, int(EXPECTED[rtype])])

	if problems.is_empty():
		var digest := String(result.get("body_sha256", ""))
		print("PASS: %s roads=%d buildings=%d body_sha256=%s" % [
			pack_path.get_file(), int(EXPECTED["road"]), int(EXPECTED["building"]), digest
		])
		label.text = "PASS\nroad: %d\nbuilding: %d\nbody sha256:\n%s\n%s" % [
			int(EXPECTED["road"]), int(EXPECTED["building"]), digest, pack_path.get_file()
		]
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var joined := ""
		for problem in problems:
			joined += String(problem) + "\n"
		print("FAIL: " + joined.strip_edges())
		label.text = "FAIL\n" + joined
		label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
