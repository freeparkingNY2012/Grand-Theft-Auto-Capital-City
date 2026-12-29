extends Node3D
## Steps 4.4.1 and 4.4.2: draw one compiled pack as geometry.
##
## Reads out/packs/pilot/manifest.json, reads every pack in it with the Godot
## DCP1 reader, turns their roads into ribbons and their buildings into extruded
## blocks, then frames the whole pilot box from above and prints PASS with the
## counts. Every pack, not one: with the synthetic fixture (D-016) a single pack
## holds one road and one building, and a picture of one short line proves
## little.
##
## Which halves are built is decided by the output picture's name, so the two
## Checks in the backlog work through tools/shot.sh without extra arguments:
##   .../roads.png      -> road ribbons only   (step 4.4.1)
##   .../buildings.png  -> roads and buildings (step 4.4.2, "buildings on roads")
##   anything else      -> both
##
## Build the packs first: python3 tools/synthetic/clean_geojson.py &&
## python3 tools/fuse/run.py --pilot && python3 tools/pack/compile.py --pilot
## The records in that path are synthetic (D-016) and a pack carries
## "synthetic": true, so nothing here can pass itself off as the pilot extract.

const Reader := preload("res://world/streaming/dcp1_reader.gd")
const RoadMesh := preload("res://world/roads/road_mesh.gd")
const BuildingMesh := preload("res://world/buildings/building_mesh.gd")

const MANIFEST_RELATIVE := "../out/packs/pilot/manifest.json"

var _problems: Array = []
var _lines: Array = []


func _ready() -> void:
	var shot := _shot_path()
	var mode := "both"
	if shot.ends_with("roads.png"):
		mode = "roads"
	elif shot.ends_with("buildings.png"):
		mode = "buildings"

	var manifest_path := ProjectSettings.globalize_path("res://").path_join(MANIFEST_RELATIVE).simplify_path()
	var manifest := _load_json(manifest_path)
	if manifest.is_empty():
		_problems.append("manifest not loaded from " + manifest_path)
		_report(mode)
		return

	var table: Dictionary = manifest.get("packs", {})
	if table.is_empty():
		_problems.append("the manifest has no packs")
		_report(mode)
		return
	var pack_ids: Array = table.keys()
	pack_ids.sort()
	var centre: Array = [0, 0]
	var west := 0
	var south := 0
	var east := 0
	var north := 0
	var first := true
	for pack_id in pack_ids:
		var bounds: Array = table[pack_id].get("bounds_mm", [])
		if bounds.size() != 4:
			continue
		if first:
			west = int(bounds[0]); south = int(bounds[1])
			east = int(bounds[2]); north = int(bounds[3])
			first = false
		else:
			west = min(west, int(bounds[0])); south = min(south, int(bounds[1]))
			east = max(east, int(bounds[2])); north = max(north, int(bounds[3]))
	if first:
		_problems.append("the manifest has no pack with bounds")
		_report(mode)
		return
	centre = [(west + east) / 2, (south + north) / 2]

	var roads: Array = []
	var buildings: Array = []
	var read_packs := 0
	for pack_id in pack_ids:
		var pack_path := manifest_path.get_base_dir().path_join(String(pack_id) + ".dcp")
		var pack: Dictionary = Reader.read_pack(pack_path)
		if pack.is_empty():
			_lines.append("pack %s could not be read" % String(pack_id))
			continue
		read_packs += 1
		roads.append_array(pack.get("road", []))
		buildings.append_array(pack.get("building", []))
	_lines.append("packs: %d read of %d, %d roads, %d buildings" % [
		read_packs, pack_ids.size(), roads.size(), buildings.size()])
	if bool(manifest.get("synthetic", false)):
		_lines.append("records are synthetic (D-016)")

	var root := Node3D.new()
	root.name = "Geometry"
	add_child(root)
	var bounds := AABB()
	var have_bounds := false

	if mode in ["roads", "both"]:
		var road_mesh: ArrayMesh = RoadMesh.build_threaded(roads, centre)
		if road_mesh == null:
			_problems.append("the road mesh is empty")
		else:
			var node := MeshInstance3D.new()
			node.name = "Roads"
			node.mesh = road_mesh
			root.add_child(node)
			_lines.append("roads: %d triangles" % _triangles(road_mesh))
			bounds = node.get_aabb()
			have_bounds = true

	if mode in ["buildings", "both"]:
		var building_mesh: ArrayMesh = BuildingMesh.build(buildings, centre)
		if building_mesh == null:
			_problems.append("the building mesh is empty")
		else:
			var node := MeshInstance3D.new()
			node.name = "Buildings"
			node.mesh = building_mesh
			root.add_child(node)
			_lines.append("buildings: %d triangles" % _triangles(building_mesh))
			bounds = node.get_aabb() if not have_bounds else bounds.merge(node.get_aabb())
			have_bounds = true

	if not have_bounds:
		_problems.append("nothing was built, so the camera has nothing to frame")
		_report(mode)
		return

	var camera_height: float = _frame(bounds, centre)
	_lines.append("framed %d x %d m from %d m up" % [
		int(bounds.size.x), int(bounds.size.z), int(camera_height)])
	_report(mode)


## Point a camera straight down at the middle of what was built.
func _frame(bounds: AABB, centre_mm: Array) -> float:
	var middle := bounds.get_center()
	var reach: float = max(bounds.size.x, bounds.size.z)
	var height: float = max(reach * 1.15, 500.0)
	var camera := Camera3D.new()
	camera.name = "Camera"
	camera.fov = 62.0
	camera.near = 1.0
	camera.far = 200000.0
	add_child(camera)
	camera.position = Vector3(middle.x, height, middle.z)
	camera.look_at(Vector3(middle.x, 0.0, middle.z), Vector3(0.0, 0.0, -1.0))
	camera.current = true
	# a soft light so the flat colours are not the only thing giving shape
	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.rotation_degrees = Vector3(-60.0, -35.0, 0.0)
	sun.light_energy = 0.6
	add_child(sun)
	_lines.append("origin %d, %d mm" % [int(centre_mm[0]), int(centre_mm[1])])
	return height


func _shot_path() -> String:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shot="):
			return arg.substr(7)
	return ""


func _load_json(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var text := FileAccess.get_file_as_string(path)
	var parsed: Variant = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		return {}
	return parsed


func _triangles(mesh: ArrayMesh) -> int:
	var total := 0
	for i in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(i)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		total += vertices.size() / 3
	return total


func _report(mode: String) -> void:
	var label: Label = $UI/Label
	var text := ""
	for line in _lines:
		text += String(line) + "\n"
	if _problems.is_empty():
		print("PASS: STREAMED CITY [%s] %s" % [mode, "; ".join(PackedStringArray(_lines))])
		label.text = "PASS  streamed city (%s)\n%s" % [mode, text]
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var joined := ""
		for problem in _problems:
			joined += String(problem) + "\n"
		print("FAIL: STREAMED CITY [%s] %s" % [mode, joined.strip_edges()])
		label.text = "FAIL  streamed city (%s)\n%s" % [mode, joined]
		label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
		get_tree().quit(2)
