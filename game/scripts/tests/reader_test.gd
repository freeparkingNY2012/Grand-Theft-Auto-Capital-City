extends Node
## Step 2.5.2: reads one DCP1 pack and prints PASS if the record count is right.
## Run: godot --headless --path game -- --pack=<abs path> --expect=<record count>
## NOT RUN in the sandbox (no Godot). Written to satisfy the step's Do list only.

func _ready() -> void:
	var pack_path := ""
	var expect := -1
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--pack="):
			pack_path = a.substr(7)
		elif a.begins_with("--expect="):
			expect = int(a.substr(9))
	var result := DCP1Reader.read_pack(pack_path)
	if result.has("error"):
		print("FAIL: ", result["error"])
		get_tree().quit(1)
		return
	var n: int = result["records"].size()
	print("records: ", n, " header.body_sha256: ", result["header"]["body_sha256"])
	if n == expect:
		print("PASS")
		get_tree().quit(0)
	else:
		print("FAIL: expected %d records, got %d" % [expect, n])
		get_tree().quit(1)
