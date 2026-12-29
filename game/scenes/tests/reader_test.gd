extends Node
## Step 2.5.2: read the synthetic test pack with DCP1Reader and print PASS
## when the record counts are right. Run via tools/shot.sh; the sibling
## Shot node (shot_mode.gd) saves the frame so the standard capture works.

func _ready() -> void:
	var path := ProjectSettings.globalize_path("res://../out/packs/test/test_pack.dcp1")
	var result := DCP1Reader.read_pack(path)
	if result.has("error"):
		print("FAIL reader error: ", result["error"])
		return
	var records: Array = result["records"]
	var roads := 0
	var buildings := 0
	for r_v in records:
		var r: Dictionary = r_v
		if r["type"] == "road":
			roads += 1
		elif r["type"] == "building":
			buildings += 1
	print("records=", records.size(), " roads=", roads, " buildings=", buildings,
		" body_sha256=", String(result["header"]["body_sha256"]))
	if records.size() == 3 and roads == 2 and buildings == 1:
		print("PASS")
	else:
		print("FAIL counts")
