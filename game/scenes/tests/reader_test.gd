## ReaderTest — render/headless check for Dcp1Reader.
## UNVERIFIED: no Godot in the build sandbox (docs/DECISIONS.md D-017).
## Prints "PASS roads=2 buildings=1" and exits 0 when the fixture pack at
## out/packs/test/P_0_0.dcp reads back with those counts.
extends Node

const REL_PACK := "out/packs/test/P_0_0.dcp"
const Dcp1ReaderScript := preload("res://world/streaming/dcp1_reader.gd")

func _ready() -> void:
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	var pack := repo.path_join(REL_PACK)
	print("ReaderTest: pack = ", pack)
	var res: Dictionary = Dcp1ReaderScript.read_pack(pack)
	if res.is_empty():
		printerr("FAIL: Dcp1Reader refused the pack at ", pack)
		_finish(false, "")
		return
	var roads := (res.get("roads", []) as Array).size()
	var buildings := (res.get("buildings", []) as Array).size()
	var ok := roads == 2 and buildings == 1
	var body_sha := ""
	if res.has("header") and (res["header"] is Dictionary):
		body_sha = str(res["header"].get("body_sha256", ""))
	print("sha256=", body_sha)
	if ok:
		print("PASS roads=2 buildings=1")
	else:
		printerr("FAIL roads=%d buildings=%d (expected roads=2 buildings=1)" % [roads, buildings])
	_finish(ok, "")

func _finish(ok: bool, out_path_unused: String) -> void:
	var out_path := ""
	var frames := 5
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shot="):
			out_path = a.substr(7)
		elif a.begins_with("--frames="):
			frames = int(a.substr(9))
	if out_path == "":
		get_tree().quit(0 if ok else 1)
		return
	for i in frames:
		await get_tree().process_frame
	var img := get_viewport().get_texture().get_image()
	var err := img.save_png(out_path)
	if err != OK:
		push_error("screenshot failed: %s (%d)" % [out_path, err])
		get_tree().quit(1)
		return
	print("screenshot saved: ", out_path)
	get_tree().quit(0 if ok else 1)
