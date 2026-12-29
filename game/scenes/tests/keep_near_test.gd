extends Node3D
## Step 4.2.1 test: scripted walk along +X past one pack centre at the
## origin. Asserts: loads at <=420 m, stays loaded at 460 m (inside the
## hysteresis gap), unloads beyond 520 m, and does not reload at 500 m on
## the way back until <=420 m. Prints PASS/FAIL.

const KeepNear := preload("res://world/streaming/keep_near.gd")


func _ready() -> void:
	var label: Label = $UI/Label
	var near = KeepNear.new()
	var centres := {"P_0_0": Vector3.ZERO}
	var problems: Array = []

	var r1: Dictionary = near.update(Vector3(500, 0, 0), centres)
	if not r1["load"].is_empty():
		problems.append("loaded at 500 m (beyond load radius)")
	var r2: Dictionary = near.update(Vector3(420, 0, 0), centres)
	if not r2["load"].has("P_0_0"):
		problems.append("did not load at exactly 420 m")
	var r3: Dictionary = near.update(Vector3(460, 0, 0), centres)
	if not r3["unload"].is_empty() or not near.is_loaded("P_0_0"):
		problems.append("unloaded at 460 m (inside hysteresis gap)")
	var r4: Dictionary = near.update(Vector3(521, 0, 0), centres)
	if not r4["unload"].has("P_0_0"):
		problems.append("did not unload at 521 m")
	var r5: Dictionary = near.update(Vector3(500, 0, 0), centres)
	if not r5["load"].is_empty():
		problems.append("reloaded at 500 m on the way back (hysteresis broken)")
	var r6: Dictionary = near.update(Vector3(419, 0, 0), centres)
	if not r6["load"].has("P_0_0"):
		problems.append("did not reload at 419 m")

	if problems.is_empty():
		print("PASS: keep-near hysteresis scripted walk (420 load / 520 unload)")
		label.text = "PASS\n420 load, 520 unload,\nno flicker between"
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var joined := ""
		for p in problems:
			joined += String(p) + "\n"
		print("FAIL: " + joined.strip_edges())
		label.text = "FAIL\n" + joined
		label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
