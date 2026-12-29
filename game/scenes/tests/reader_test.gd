extends Node3D
## Step 2.5.2 test scene: read the synthetic DCP1 test pack written by
## tools/pack/dcp1.py (2 roads + 1 building) and print PASS if the record
## count is right. Prints PASS/FAIL; run via tools/shot.sh where Godot exists.

const Dcp1ReaderScript := preload("res://world/streaming/dcp1_reader.gd")


func _ready() -> void:
	var pack: Dictionary = Dcp1ReaderScript.read_pack("out/packs/test/P_0_0.dcp1")
	var counts: Dictionary = pack.get("header", {}).get("counts", {})
	if int(counts.get("road", 0)) == 2 and int(counts.get("building", 0)) == 1:
		print("PASS dcp1-reader counts=", counts)
	else:
		print("FAIL dcp1-reader counts=", counts)
