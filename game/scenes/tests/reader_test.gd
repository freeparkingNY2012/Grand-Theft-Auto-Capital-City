extends Node
## Reads one DCP1 pack with the Godot reader and says whether it agrees with what
## the Python writer recorded. Step 2.5.2; `tools/parity.sh` (step 2.6.1) runs it.
##
## Pack: out/packs/test/P_0_0.dcp1, written by tools/pack/make_test_pack.py, with
## out/packs/test/expected.json next to it. Prints one line
##     READER counts building=N road=N body_sha=<hex>
## and then PASS or FAIL with a reason, so a script can compare the line and a
## person can read the verdict.

const Dcp1Reader := preload("res://world/streaming/dcp1_reader.gd")

const PACK_RELATIVE := "out/packs/test/P_0_0.dcp1"
const EXPECTED_RELATIVE := "out/packs/test/expected.json"


func _ready() -> void:
	# res:// is the game/ folder; out/ sits next to it, at the top of the repository
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	var pack_path := repo.path_join(PACK_RELATIVE).simplify_path()
	var expected_path := repo.path_join(EXPECTED_RELATIVE).simplify_path()

	if not FileAccess.file_exists(pack_path):
		_fail("no pack at %s (run python3 tools/pack/make_test_pack.py)" % pack_path)
		return
	var expected := _read_json(expected_path)
	if expected.is_empty():
		_fail("no usable expected.json at %s" % expected_path)
		return

	var pack := Dcp1Reader.read_pack(pack_path)
	if not pack["ok"]:
		_fail("reader refused the pack: %s" % pack["error"])
		return

	var building: Array = pack["records"].get("building", [])
	var road: Array = pack["records"].get("road", [])
	print("READER counts building=%d road=%d body_sha=%s"
		% [building.size(), road.size(), Dcp1Reader.body_sha256(pack_path)])

	var problems := []
	if building.size() != int(expected["counts"]["building"]):
		problems.append("building count %d != %d"
			% [building.size(), int(expected["counts"]["building"])])
	if road.size() != int(expected["counts"]["road"]):
		problems.append("road count %d != %d"
			% [road.size(), int(expected["counts"]["road"])])
	var sha := Dcp1Reader.body_sha256(pack_path)
	if sha != String(expected["body_sha256"]):
		problems.append("body sha %s != %s" % [sha, String(expected["body_sha256"])])
	# one value from each record, so a decode that is structurally right but
	# numerically wrong cannot pass
	if road.size() > 0:
		if int(road[0]["osm_id"]) != 101:
			problems.append("road 0 osm_id %s != 101" % str(road[0]["osm_id"]))
		var geom: Array = road[0]["geom"]
		if geom.size() != 4 or geom[3][0] != 1300 or geom[3][1] != 2060:
			problems.append("road 0 geom is %s, wanted 4 vertices ending [1300, 2060]" % str(geom))
		if String(road[0]["name"]) != "Constitution Ave NW":
			problems.append("road 0 name %s" % str(road[0]["name"]))
	if building.size() > 0:
		var rings: Array = building[0]["geom"]
		if rings.size() != 2:
			problems.append("building 0 has %d rings, wanted 2 (outer + hole)" % rings.size())
		elif rings[1].size() != 4:
			problems.append("building 0 hole has %d vertices, wanted 4" % rings[1].size())
		if int(building[0]["height_mm"]) != 11000:
			problems.append("building 0 height_mm %s != 11000" % str(building[0]["height_mm"]))

	if problems.is_empty():
		print("PASS")
		get_tree().quit(0)
	else:
		_fail(" | ".join(problems))


func _read_json(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(path))
	return parsed if typeof(parsed) == TYPE_DICTIONARY else {}


func _fail(reason: String) -> void:
	print("FAIL: %s" % reason)
	get_tree().quit(1)
