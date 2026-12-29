extends Node3D
## Step 4.3.1 test: place two nodes at true world positions far from the
## origin, shift the floating origin to a camera 75 km away, and check the
## nodes' true world positions are unchanged (error < 1 mm). Prints PASS/FAIL.

const FloatingOrigin := preload("res://world/streaming/floating_origin.gd")


func _ready() -> void:
	var label: Label = $UI/Label
	var fo = FloatingOrigin.new()

	var a := Node3D.new()
	a.name = "A"
	add_child(a)
	var b := Node3D.new()
	b.name = "B"
	add_child(b)

	# True world positions (relative to origin == ZERO at start).
	var world_a := Vector3(75000.0, 12.0, -40000.0)
	var world_b := Vector3(-30000.0, 5.0, 61000.0)
	a.global_position = world_a - fo.origin
	b.global_position = world_b - fo.origin
	fo.register(a)
	fo.register(b)

	var problems: Array = []
	var camera_pos := Vector3(75000.0, 60.0, -40000.0)
	if not fo.maybe_shift(camera_pos):
		problems.append("no shift happened at 75 km from origin")
	var err_a: float = fo.world_position_of(a).distance_to(world_a)
	var err_b: float = fo.world_position_of(b).distance_to(world_b)
	if err_a > 0.001 or err_b > 0.001:
		problems.append("world error a=%f m b=%f m (limit 0.001 m)" % [err_a, err_b])
	if fo.maybe_shift(camera_pos):
		problems.append("shifted again immediately at the new camera position")

	if problems.is_empty():
		print("PASS: floating origin shift at 75 km, world error a=%.6f m b=%.6f m (<1 mm)" % [err_a, err_b])
		label.text = "PASS\n75 km shift error <1 mm\na=%.6f m b=%.6f m" % [err_a, err_b]
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var joined := ""
		for p in problems:
			joined += String(p) + "\n"
		print("FAIL: " + joined.strip_edges())
		label.text = "FAIL\n" + joined
		label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
