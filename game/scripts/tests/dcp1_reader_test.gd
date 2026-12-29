extends Node
## Step 2.5.2: read one DCP1 pack with the Godot reader and print PASS when the
## record counts match the header. Pack path: --pack=<abs path>, default out/packs/test/P_test.dcp1.
## Output lines (used by tools/parity.sh): READER_TEST counts road=N building=M sha=<body sha256>

func _ready() -> void:
	var path := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--pack="):
			path = a.substr(7)
	if path == "":
		path = ProjectSettings.globalize_path("res://") + "/../out/packs/test/P_test.dcp1"
	var pack := DCP1Reader.read_pack(path)
	if pack.is_empty():
		print("FAIL could not read ", path)
		get_tree().quit(1)
		return
	var road_n: int = pack["road"].size()
	var bld_n: int = pack["building"].size()
	var ok := road_n == int(pack["counts"]["road"]) and bld_n == int(pack["counts"]["building"])
	print("READER_TEST counts road=%d building=%d sha=%s" % [road_n, bld_n, pack["body_sha256"]])
	print("PASS" if ok else "FAIL record counts do not match the header")
	get_tree().quit(0 if ok else 1)
