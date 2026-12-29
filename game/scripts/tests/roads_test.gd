extends Node3D
## Step 6.2.1: road widths from the pack, not from a lane count guess.
##
## Before this step every ribbon was `lanes * 3.5 m` (clamped 3-18 m) and a
## record without lanes was drawn as 7 m. Now `RoadMesh.width_m_for()` takes
## the pack's `width_mm` first, then lanes, then the road class — and this scene
## prints the widths it got, so the rule has a Check that is not a picture.
##
## Rendered by tools/shot.sh, so it is both a `PASS: ROAD WIDTH` line and a
## picture (out/preview/roads_width.png) of five ribbons of different widths.
##
## The records are synthetic on purpose: the rule is arithmetic, it needs no
## data runner and no fixture file, and the numbers below are assertions.

const RoadMesh := preload("res://world/roads/road_mesh.gd")

# 1 m x/y spacing in millimetres is irrelevant here: the origin subtraction
# keeps the arithmetic exact, and the geometry only has to be non-degenerate.
const ORIGIN_MM := [323000000, 4306000000]

const CASES := [
	# record overrides, expected width in metres, why this case exists
	[{"width_mm": 12500, "highway": "primary", "lanes": 4}, 12.5, "width tag wins over lanes"],
	[{"highway": "secondary", "lanes": 4}, 14.0, "no width: 4 lanes * 3.5 m"],
	[{"highway": "footway", "lanes": 0}, 2.0, "no width, no lanes: class width"],
	[{"highway": "primary", "lanes": 8}, 18.0, "8 lanes would be 28 m: clamped to 18"],
	[{"width_mm": 900000, "highway": "primary"}, 18.0, "a 900 m width is clamped, not drawn"],
]


func _ready() -> void:
	_build()


func _build() -> void:
	var label: Label = $UI/Label
	_setup_camera()
	var problems: Array = []
	var widths: Array = []
	var records: Array = []

	for index in CASES.size():
		var case: Array = CASES[index]
		var overrides: Dictionary = case[0]
		var expected := float(case[1])
		var why := String(case[2])
		# A straight 240 m road along +X, offset 40 m north per case so the
		# ribbons do not overlap in the picture.
		var y := ORIGIN_MM[1] + index * 40000
		var record := {
			"osm_id": 950000 + index,
			"xy": [
				[ORIGIN_MM[0] - 120000, y],
				[ORIGIN_MM[0], y],
				[ORIGIN_MM[0] + 120000, y],
			],
		}
		for key in overrides:
			record[key] = overrides[key]
		var got := RoadMesh.width_m_for(record)
		if absf(got - expected) > 0.001:
			problems.append("%s: expected %.2f m, got %.2f m" % [why, expected, got])
		widths.append(got)
		records.append(record)

	var instance := RoadMesh.build_mesh_sync(records, ORIGIN_MM)
	if instance == null or instance.mesh == null or instance.mesh.get_surface_count() != 1:
		problems.append("the five ribbons did not build into one surface")
	else:
		add_child(instance)

	var distinct := {}
	for width in widths:
		distinct[snappedf(width, 0.01)] = true

	# The class table must agree with tools/fuse/run.py and config/fusion.yaml.
	for highway in ["motorway", "primary", "footway"]:
		var class_width := RoadMesh.width_m_for({"highway": highway})
		if class_width < 1.5 or class_width > 18.0:
			problems.append("class width for %s is %.2f m, outside 1.5-18 m" % [highway, class_width])

	if not problems.is_empty():
		_fail(label, problems)
		return

	var text_widths := []
	for width in widths:
		text_widths.append("%.2f" % width)
	var summary := "widths_m=%s count=%d distinct=%d" % [",".join(text_widths), widths.size(), distinct.size()]
	print("PASS: ROAD WIDTH " + summary)
	label.text = "PASS  ROAD WIDTH\n" + summary.replace(" ", "\n") + "\n" + \
		"width_mm > lanes > class (docs/tech/DCP2.md)"
	label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	await get_tree().process_frame


func _setup_camera() -> void:
	var camera: Camera3D = $Camera
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 320.0
	camera.position = Vector3(0.0, 300.0, 60.0)
	camera.rotation_degrees = Vector3(-90.0, 0.0, 0.0)
	camera.current = true


func _fail(label: Label, problems: Array) -> void:
	var text := "FAIL: ROAD WIDTH\n" + "\n".join(problems)
	print(text)
	label.text = text
	label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
