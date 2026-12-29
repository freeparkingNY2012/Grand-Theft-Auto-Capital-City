extends Node3D
## Step 4.2.1 test scene: scripted walk through the hysteresis band.
## 419 m loads, 500 m keeps (no flicker), 521 m unloads, 500 m stays
## unloaded, 420 m loads again. Prints PASS/FAIL; run via tools/shot.sh.

const KeepNearScript := preload("res://world/streaming/keep_near.gd")


func _ready() -> void:
	var kn = KeepNearScript.new()
	var centres := {"P_0_0": Vector3.ZERO}
	var ok := true
	var r1: Dictionary = kn.update(Vector3(419, 0, 0), centres)
	ok = ok and r1["load"].has("P_0_0") and r1["unload"].is_empty()
	var r2: Dictionary = kn.update(Vector3(500, 0, 0), centres)
	ok = ok and r2["load"].is_empty() and r2["unload"].is_empty()
	var r3: Dictionary = kn.update(Vector3(521, 0, 0), centres)
	ok = ok and r3["unload"].has("P_0_0")
	var r4: Dictionary = kn.update(Vector3(500, 0, 0), centres)
	ok = ok and r4["load"].is_empty() and r4["unload"].is_empty()
	var r5: Dictionary = kn.update(Vector3(420, 0, 0), centres)
	ok = ok and r5["load"].has("P_0_0")
	print(("PASS" if ok else "FAIL"), " keep-near walk")
