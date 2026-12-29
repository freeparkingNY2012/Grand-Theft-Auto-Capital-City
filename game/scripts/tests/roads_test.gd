extends Node3D
## Step 6.2.1: road widths from data. road_width_m() (road_mesh.gd) takes the
## width from, in order: the record's width_mm, then lanes * 3.5 m, then the
## lane count for the road class; clamped to [3, 18] m. Each case below feeds
## one synthetic record through the function AND builds a real ribbon from a
## straight centreline, measuring the drawn width off the vertices, so the
## PASS line covers both the rule and the geometry. Rendered by tools/shot.sh
## (out/preview/roads_width.png); prints PASS: ROAD WIDTH.

const RoadMesh := preload("res://world/roads/road_mesh.gd")

const ROAD_LENGTH_MM := 60000  # 60 m straight centrelines, east-west
const PITCH_M := 20.0  # z spacing between the case ribbons in the picture

# [name, record fields, expected width m] -- expected is computed by hand
# from the rule, not read back out of road_width_m.
const CASES := [
	["width_tag", {"highway": "residential", "lanes": 2, "width_mm": 12500}, 12.5],
	["lanes", {"highway": "residential", "lanes": 3, "width_mm": 0}, 10.5],
	["class", {"highway": "tertiary", "lanes": 0, "width_mm": 0}, 7.0],
	["motorway_class", {"highway": "motorway", "lanes": 0, "width_mm": 0}, 14.0],
	["clamp_high", {"highway": "residential", "lanes": 2, "width_mm": 250000}, 18.0],
	["clamp_low", {"highway": "residential", "lanes": 2, "width_mm": 1000}, 3.0],
	["footway_class", {"highway": "footway", "lanes": 0, "width_mm": 0}, 3.0],
]


func _ready() -> void:
	_build()


func _build() -> void:
	var label: Label = $UI/Label
	_setup_camera()
	var problems: Array = []
	var lines: Array = []
	var distinct := {}

	for i in CASES.size():
		var case_name := str(CASES[i][0])
		var fields: Dictionary = CASES[i][1]
		var expected := float(CASES[i][2])
		var record := {"xy": [[0, 0], [ROAD_LENGTH_MM, 0]]}
		for key in fields:
			record[key] = fields[key]

		var width_m := RoadMesh.road_width_m(record)
		if not is_equal_approx(width_m, expected):
			problems.append("%s: road_width_m=%.3f, expected %.3f" % [case_name, width_m, expected])

		var arrays: Dictionary = RoadMesh.build_road_arrays([record], [0, 0])
		var drawn := _drawn_width_m(arrays)
		if drawn < 0.0:
			problems.append("%s: ribbon did not build (road_count=%d)" % [case_name, int(arrays.get("road_count", 0))])
		elif absf(drawn - expected) > 0.02:
			problems.append("%s: drawn width %.3f m, expected %.3f" % [case_name, drawn, expected])

		var instance := RoadMesh.build_mesh_sync([record], [0, 0])
		instance.name = "Case_" + case_name
		instance.position = Vector3(0, 0, -PITCH_M * float(i))
		add_child(instance)

		distinct[snappedf(width_m, 0.001)] = true
		lines.append("case %s width_m=%.3f drawn_m=%.3f" % [case_name, width_m, drawn])
		print(lines[lines.size() - 1])

	if distinct.size() < 3:
		problems.append("only %d distinct widths drawn, need at least 3" % distinct.size())

	if problems.is_empty():
		print("PASS: ROAD WIDTH cases=%d distinct_widths=%d" % [CASES.size(), distinct.size()])
		label.text = "PASS  ROAD WIDTH\n" + "\n".join(lines)
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		_fail(label, problems)


## Width actually drawn for a straight east-west ribbon: the z extent of its
## vertices (centreline at z=0, edges at +/- half width). -1 when empty.
func _drawn_width_m(arrays: Dictionary) -> float:
	var vertices: PackedVector3Array = arrays.get("vertices", PackedVector3Array())
	if vertices.is_empty():
		return -1.0
	var low := 1.0e9
	var high := -1.0e9
	for v in vertices:
		low = minf(low, v.z)
		high = maxf(high, v.z)
	return high - low


func _setup_camera() -> void:
	var camera: Camera3D = $Camera
	camera.fov = 55.0
	camera.position = Vector3(30, 75, 30)
	camera.look_at(Vector3(30, 0, -60), Vector3.UP)

	var light := DirectionalLight3D.new()
	light.name = "Sun"
	light.rotation_degrees = Vector3(-45, -40, 0)
	light.light_energy = 1.3
	add_child(light)


func _fail(label: Label, problems: Array) -> void:
	var joined := ""
	for problem in problems:
		joined += String(problem) + "\n"
	print("FAIL: ROAD WIDTH " + joined.strip_edges())
	label.text = "FAIL  ROAD WIDTH\n" + joined
	label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
	get_tree().quit(2)
