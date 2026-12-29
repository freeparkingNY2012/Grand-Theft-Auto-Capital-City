extends Node3D
## Step 4.3.1: a scripted 10 km walk for the floating origin.
##
## What the origin promises: the camera is never further than the threshold plus
## one step from the origin, a shift is exact (round trip error under 1 mm), and
## the origin does not move inside the threshold. What it does not promise, and
## cannot: that geometry far behind the camera keeps a small local coordinate -
## that local coordinate is the distance, and it is allowed to grow (D-023).

const FloatingOrigin := preload("res://world/streaming/floating_origin.gd")

const START := [324_000_000, 4_307_000_000]  # mm, EPSG:32618, downtown DC
const STEP_MM := 250_000
const STEPS := 40  # 10 km


func _ready() -> void:
	var label: Label = $UI/Label
	var problems: Array = []
	var lines: Array = []

	var origin := FloatingOrigin.new()
	var point := [int(START[0]), int(START[1])]
	var camera := [int(START[0]), int(START[1])]
	var worst_error := 0
	var worst_camera := 0
	var shifts_seen := 0
	var max_shift := 0

	# The stream starts with the origin at the camera, as the game does, before
	# anything is asked about a 1 km radius. Without this the first call sees an
	# origin at (0, 0) - 4.3e9 mm away - and correctly shifts (D-023).
	origin.update(camera)
	var shifts_after_start: int = origin.shifts
	if origin.origin_mm != camera:
		problems.append("priming the origin at the start camera did not move it there")

	# the origin must not move while the camera stays inside 1000 m
	var small_step: Array = origin.update([camera[0] + 900_000, camera[1]])
	if small_step != [0, 0]:
		problems.append("the origin moved at 900 m; the threshold is 1000 m")
	else:
		lines.append("900 m: origin did not move")

	for i in STEPS:
		camera = [camera[0] + STEP_MM, camera[1] + STEP_MM]
		var shift: Array = origin.update(camera)
		if shift != [0, 0]:
			shifts_seen += 1
			max_shift = max(max_shift, abs(int(shift[0])), abs(int(shift[1])))
		# the camera must never be further than the threshold plus one step
		worst_camera = max(worst_camera, origin.distance_from_origin_mm(camera))
		# a piece of geometry that travels with the camera must stay small and
		# must come back to its absolute position exactly
		var carried := [camera[0] + 50_000, camera[1] - 30_000]
		var carried_local := origin.to_local(carried)
		var carried_back := origin.to_world(carried_local)
		var carried_error: int = abs(int(carried_back[0]) - int(carried[0])) + abs(int(carried_back[1]) - int(carried[1]))
		worst_error = max(worst_error, carried_error)

	# a fixed point far behind the camera still round-trips exactly
	var local := origin.to_local(point)
	var back := origin.to_world(local)
	worst_error = max(worst_error, abs(int(back[0]) - int(point[0])) + abs(int(back[1]) - int(point[1])))

	var travelled := STEPS * STEP_MM
	lines.append("walked %d m in %d steps" % [travelled / 1000, STEPS])
	lines.append("origin shifts: %d, biggest single shift %d m" % [shifts_seen, max_shift / 1000])
	lines.append("worst position error: %d mm" % worst_error)
	lines.append("camera's worst distance from the origin: %d m" % (worst_camera / 1000))
	lines.append("local coordinate of the fixed start point at the end: %d m" % (abs(int(local[0])) / 1000))

	if shifts_seen == 0:
		problems.append("the origin never moved over a %d m walk" % travelled)
	if worst_error > 1:
		problems.append("position error %d mm is above the 1 mm limit" % worst_error)
	if worst_camera > FloatingOrigin.THRESHOLD_MM + STEP_MM:
		problems.append("the camera got %d mm from the origin, beyond the threshold plus one step" % worst_camera)
	if origin.shifts - shifts_after_start != shifts_seen:
		problems.append("the shift counter moved %d times, the walk saw %d" % [origin.shifts - shifts_after_start, shifts_seen])

	# the engine-facing helper must agree with the integer path
	var metres := origin.to_local_metres(point)
	var back_mm := origin.to_world([int(round(float(metres[0]) * 1000.0)), int(round(float(metres[1]) * 1000.0))])
	if abs(int(back_mm[0]) - int(point[0])) > 1 or abs(int(back_mm[1]) - int(point[1])) > 1:
		problems.append("to_local_metres loses more than 1 mm")

	_report(label, problems, lines, "FLOATING ORIGIN")


func _report(label: Label, problems: Array, lines: Array, what: String) -> void:
	var text := ""
	for line in lines:
		text += String(line) + "\n"
	if problems.is_empty():
		print("PASS: %s %s" % [what, "; ".join(PackedStringArray(lines))])
		label.text = "PASS  " + what + "\n" + text
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var joined := ""
		for problem in problems:
			joined += String(problem) + "\n"
		print("FAIL: %s %s" % [what, joined.strip_edges()])
		label.text = "FAIL  " + what + "\n" + joined + "\n" + text
		label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
		get_tree().quit(2)
