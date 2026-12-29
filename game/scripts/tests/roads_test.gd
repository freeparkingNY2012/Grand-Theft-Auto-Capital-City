extends Node3D
## Steps 6.2.1 + 6.3.1: road widths from data, then junction fills.
## 6.2.1: road_width_m() (road_mesh.gd) takes the width from, in order: the
## record's width_mm, then lanes * 3.5 m, then the lane count for the road
## class; clamped to [3, 18] m. Each case feeds one synthetic record through
## the function AND builds a real ribbon from a straight centreline,
## measuring the drawn width off the vertices. Prints PASS: ROAD WIDTH.
## 6.3.1: road_junctions.gd clusters record endpoints within 1 m and fills
## each multi-arm cluster with the convex hull of its ribbon-edge
## intersections. Cases: crossroads, T, Y (one junction each), a dead end
## and endpoints 1.5 m apart (none), endpoints 0.8 m apart (one); the
## crossroads case also runs through the worker-thread entry point.
## Prints PASS: JUNCTIONS. Rendered by tools/shot.sh (roads_width.png).

const RoadMesh := preload("res://world/roads/road_mesh.gd")
const RoadJunctions := preload("res://world/roads/road_junctions.gd")

const ROAD_LENGTH_MM := 60000  # 60 m straight centrelines, east-west
const PITCH_M := 20.0  # z spacing between the width case ribbons
const JUNCTION_Z_M := -155.0  # where the crossroads demo is drawn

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
	var label: Label = $UI/Label
	_setup_camera()
	var lines: Array = []
	if not _build_widths(lines):
		_fail(label, lines)
		return
	label.text = "PASS  ROAD WIDTH\n" + "\n".join(lines)
	label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	if not _build_junctions(lines):
		_fail(label, lines)
		return
	label.text += "\n" + "\n".join(lines.slice(CASES.size()))
func _build_widths(lines: Array) -> bool:
	var ok := true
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
			lines.append("FAIL width case %s: road_width_m=%.3f, expected %.3f" % [case_name, width_m, expected])
			ok = false

		var arrays: Dictionary = RoadMesh.build_road_arrays([record], [0, 0])
		var drawn := _drawn_width_m(arrays)
		if drawn < 0.0:
			lines.append("FAIL width case %s: ribbon did not build (road_count=%d)" % [case_name, int(arrays.get("road_count", 0))])
			ok = false
		elif absf(drawn - expected) > 0.02:
			lines.append("FAIL width case %s: drawn width %.3f m, expected %.3f" % [case_name, drawn, expected])
			ok = false

		var instance := RoadMesh.build_mesh_sync([record], [0, 0])
		instance.name = "Case_" + case_name
		instance.position = Vector3(0, 0, -PITCH_M * float(i))
		add_child(instance)

		distinct[snappedf(width_m, 0.001)] = true
		lines.append("case %s width_m=%.3f drawn_m=%.3f" % [case_name, width_m, drawn])
		print(lines[lines.size() - 1])

	if distinct.size() < 3:
		lines.append("FAIL only %d distinct widths drawn, need at least 3" % distinct.size())
		ok = false
	if ok:
		print("PASS: ROAD WIDTH cases=%d distinct_widths=%d" % [CASES.size(), distinct.size()])
	return ok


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


## One record for the junction cases: a 7 m wide residential way.
func _way(xy: Array) -> Dictionary:
	return {"xy": xy, "highway": "residential", "lanes": 2, "width_mm": 7000}


## [name, records, expected polygons] -- ways end AT the junction, the OSM
## convention the clustering relies on.
func _junction_cases() -> Array:
	return [
		["crossroads", [
			_way([[-30000, 0], [0, 0]]), _way([[0, 0], [30000, 0]]),
			_way([[0, 0], [0, 30000]]), _way([[0, -30000], [0, 0]])], 1],
		["tee", [
			_way([[-30000, 0], [0, 0]]), _way([[0, 0], [30000, 0]]),
			_way([[0, 0], [0, 30000]])], 1],
		["y_junction", [
			_way([[0, 0], [30000, 0]]), _way([[0, 0], [-15000, 25981]]),
			_way([[0, 0], [-15000, -25981]])], 1],
		["dead_end", [_way([[0, 0], [30000, 0]])], 0],
		["near_0_8m", [
			_way([[-30000, 0], [0, 0]]), _way([[800, 0], [30000, 0]])], 1],
		["far_1_5m", [
			_way([[-30000, 0], [0, 0]]), _way([[1500, 0], [30000, 0]])], 0],
	]


func _build_junctions(lines: Array) -> bool:
	var ok := true
	var total := 0
	var case_lines: Array = []

	for case in _junction_cases():
		var case_name := str(case[0])
		var records: Array = case[1]
		var expected := int(case[2])
		var arrays: Dictionary = RoadJunctions.build_junction_arrays(records, [0, 0])
		var polygons := int(arrays.get("polygon_count", 0))
		var junctions := int(arrays.get("junction_count", 0))
		if polygons != expected or junctions != expected:
			case_lines.append("FAIL junction case %s: junctions=%d polygons=%d, expected %d" % [case_name, junctions, polygons, expected])
			ok = false
		for area in arrays.get("areas", []):
			if float(area) <= 1.0:
				case_lines.append("FAIL junction case %s: polygon area %.3f m2 not usable" % [case_name, float(area)])
				ok = false
		total += polygons
		case_lines.append("junction case %s junctions=%d polygons=%d areas=%s" % [case_name, junctions, polygons, str(arrays.get("areas", []))])
		print(case_lines[case_lines.size() - 1])

	# The crossroads once more, through the worker-thread entry point.
	var cross_records: Array = _junction_cases()[0][1]
	var box: Dictionary = {"result": null}
	var task_id := WorkerThreadPool.add_task(
		RoadJunctions._build_entry.bind(cross_records, [0, 0], box), false, "junctions-test")
	if task_id < 0:
		case_lines.append("FAIL worker refused the junction task")
		ok = false
	else:
		WorkerThreadPool.wait_for_task_completion(task_id)
		var worker_arrays: Dictionary = box.get("result", {})
		if int(worker_arrays.get("polygon_count", 0)) != 1:
			case_lines.append("FAIL worker-built crossroads polygons=%d, expected 1" % int(worker_arrays.get("polygon_count", 0)))
			ok = false
		else:
			case_lines.append("junction case crossroads_worker polygons=1")

	# Draw the crossroads: ribbons plus the hull fill 2 cm above them.
	var ribbons := RoadMesh.build_mesh_sync(cross_records, [0, 0])
	ribbons.name = "JunctionDemoRibbons"
	ribbons.position = Vector3(0, 0, JUNCTION_Z_M)
	add_child(ribbons)
	var fill := RoadJunctions.build_mesh_sync(cross_records, [0, 0])
	fill.name = "JunctionDemoFill"
	fill.position = Vector3(0, 0, JUNCTION_Z_M)
	add_child(fill)

	lines.append_array(case_lines)
	if ok and total > 0:
		print("PASS: JUNCTIONS junctions=%d" % total)
		return true
	if ok:
		lines.append("FAIL no junction polygons drawn")
	return false


func _setup_camera() -> void:
	var camera: Camera3D = $Camera
	camera.fov = 58.0
	camera.position = Vector3(30, 115, 45)
	camera.look_at(Vector3(30, 0, -65), Vector3.UP)

	var light := DirectionalLight3D.new()
	light.name = "Sun"
	light.rotation_degrees = Vector3(-45, -40, 0)
	light.light_energy = 1.3
	add_child(light)


func _fail(label: Label, lines: Array) -> void:
	var joined := "\n".join(lines)
	print("FAIL: ROADS " + joined.replace("\n", " | "))
	label.text = "FAIL  ROADS\n" + joined
	label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
	get_tree().quit(2)
