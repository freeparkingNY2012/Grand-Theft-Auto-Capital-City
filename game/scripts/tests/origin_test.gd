extends Node3D
## Step 4.3.1: a scripted 10 km walk for the floating origin.
##
## The check the backlog asks for is a position error under 1 mm. With int64
## millimetres the shift is exact, so the measured error should be 0 mm; the
## test allows 1 mm and prints the worst error it saw.

const FloatingOrigin := preload("res://world/streaming/floating_origin.gd")

const START := [324_000_000, 4_307_000_000]  # mm, EPSG:32618, downtown DC
const STEP_MM := 250_000
const STEPS := 40  # 10 km


func _ready() -> void:
	var label: Label = $UI/Label
	var problems: Array = []
	var lines: Array = []

	var origin := FloatingOrigin.new()
	# A fresh FloatingOrigin sits at [0, 0], so its first update in DC moves
	# it by ~4.3e9 mm -- that is correct behaviour, and it is also what broke
	# this test on CI run 52601948640 (the 900 m check assumed the origin was
	# already at START, and the shift counter then disagreed by one). Place
	# the origin at START, as a session already localised in DC would have it.
	origin.origin_mm = [int(START[0]), int(START[1])]
	var point := [int(START[0]), int(START[1])]
	var camera := [int(START[0]), int(START[1])]
	var worst_error := 0
	var biggest_local := 0
	var shifts_seen := 0
	var max_shift := 0

	# the origin must not move while the camera stays inside 1000 m
	var small_step := origin.update([camera[0] + 900_000, camera[1]])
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
		# a fixed piece of world geometry near the start, carried across shifts:
		# its round trip must stay exact, but its local coordinate grows as the
		# camera walks away from it -- that is expected, not a failure. The
		# coordinate a floating origin actually bounds is the camera's.
		var local := origin.to_local(point)
		var back := origin.to_world(local)
		var error: int = abs(int(back[0]) - int(point[0])) + abs(int(back[1]) - int(point[1]))
		worst_error = max(worst_error, error)
		var camera_local := origin.to_local(camera)
		biggest_local = max(biggest_local, abs(int(camera_local[0])), abs(int(camera_local[1])))

	var travelled := STEPS * STEP_MM
	lines.append("walked %d m in %d steps" % [travelled, STEPS])
	lines.append("origin shifts: %d, biggest single shift %d m" % [shifts_seen, max_shift / 1000])
	lines.append("worst position error: %d mm" % worst_error)
	lines.append("biggest camera local coordinate: %d m" % (biggest_local / 1000))

	if shifts_seen == 0:
		problems.append("the origin never moved over a %d m walk" % travelled)
	if worst_error > 1:
		problems.append("position error %d mm is above the 1 mm limit" % worst_error)
	if biggest_local > FloatingOrigin.THRESHOLD_MM + STEP_MM:
		problems.append("a local coordinate of %d mm is larger than the threshold plus one step" % biggest_local)
	if origin.shifts != shifts_seen:
		problems.append("the shift counter says %d, the walk saw %d" % [origin.shifts, shifts_seen])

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
