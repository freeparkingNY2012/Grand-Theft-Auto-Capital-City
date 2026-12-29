extends Node3D
## Water from the polygons (step 5.4.3): one flat surface per ring, built on a
## worker thread and added on the main thread.
##
## Input is out/water/pilot.json, written by tools/water/project.py from the
## polygons tools/data/extract_water.py takes out of the OSM extract (step
## 5.4.2). Coordinates there are EPSG:32618 millimetres, the same space as the
## pack records, so local X is east, local Z is -north and a vertex is placed
## with the same subtraction road_mesh.gd and building_mesh.gd do.
##
## Height: an OSM water area carries no surface height in our clean output, so
## every ring is drawn at level_mm (0 m, sea level) as project.py writes it.
## Holes are not subtracted, so an island inside a lake is covered by water
## until that is added; the count of hole rings is printed by project.py.
##
## The ring fan is exact for convex rings (the synthetic fixture is two
## rectangles and a square) and is what building_mesh.gd uses for roof faces.
## A concave ring can show a fold: the picture is the check for that, not this
## comment.

signal build_finished(polygons: int, vertices: int, water_path: String)

const DEFAULT_PATHS := ["../out/water/pilot.json", "../out/water/test.json"]

var _problems: Array = []


## Read the first of `paths` (relative to the project root) that exists.
static func first_existing(paths: Array) -> String:
	var root := ProjectSettings.globalize_path("res://")
	for relative in paths:
		var full := root.path_join(String(relative)).simplify_path()
		if FileAccess.file_exists(full):
			return full
	return ""


## Whole document read of the projected water file. Returns {} and records a
## problem when the file is missing or not JSON.
static func read_water(path: String) -> Dictionary:
	if path.is_empty() or not FileAccess.file_exists(path):
		return {}
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return {}
	var text := file.get_as_text()
	file.close()
	var parsed = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		return {}
	return parsed


## Pure data: rings in, mesh arrays out, so this can run on a worker thread.
static func build_arrays(records: Array, origin_mm: Array, level_mm: int = 0) -> Dictionary:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	var indices := PackedInt32Array()
	var ox := float(int(origin_mm[0]))
	var oy := float(int(origin_mm[1]))
	var polygons := 0
	for record in records:
		var ring: Array = record.get("xy_mm", [])
		if ring.size() < 3:
			continue
		var level_m := float(int(record.get("level_mm", level_mm))) / 1000.0
		var base := verts.size()
		for p in ring:
			verts.append(Vector3((float(int(p[0])) - ox) / 1000.0, level_m,
					-(float(int(p[1])) - oy) / 1000.0))
			normals.append(Vector3.UP)
			colors.append(Color(0.16, 0.36, 0.52, 0.72))
		for i in range(1, ring.size() - 1):
			indices.append_array(PackedInt32Array([base, base + i, base + i + 1]))
		polygons += 1
	return {"vertex": verts, "normal": normals, "color": colors, "index": indices,
			"polygons": polygons}


## Wrap build_arrays() output in a mesh. Main thread only.
static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(arrays.get("vertex", PackedVector3Array()).size()) == 0:
		return mesh
	var packed: Array = []
	packed.resize(Mesh.ARRAY_MAX)
	packed[Mesh.ARRAY_VERTEX] = arrays["vertex"]
	packed[Mesh.ARRAY_NORMAL] = arrays["normal"]
	packed[Mesh.ARRAY_COLOR] = arrays["color"]
	packed[Mesh.ARRAY_INDEX] = arrays["index"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, packed)
	return mesh


## Semi-transparent blue: the water has to read as water over whatever the
## ground turns out to be, so it is drawn with vertex colour and alpha rather
## than an opaque colour.
static func make_material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.roughness = 0.08
	mat.metallic = 0.35
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat


## Build every ring on a worker thread and add the mesh when it is ready.
func request_water(water_path: String, origin_mm: Array) -> void:
	var doc := read_water(water_path)
	if doc.is_empty():
		_problems.append("water file not readable at %s" % water_path)
		build_finished.emit(0, 0, water_path)
		return
	var records: Array = doc.get("records", [])
	var task := WorkerThreadPool.add_task(
		func() -> void: _finish(records, origin_mm, water_path), false,
		"water mesh from %s" % water_path.get_file())
	if task < 0:
		_finish(records, origin_mm, water_path)


func _finish(records: Array, origin_mm: Array, water_path: String) -> void:
	var arrays := build_arrays(records, origin_mm)
	var polygons := int(arrays.get("polygons", 0))
	var vertices := int(arrays.get("vertex", PackedVector3Array()).size())
	# adding the mesh has to happen on the main thread
	call_deferred("_add_mesh", arrays, polygons, vertices, water_path)


func _add_mesh(arrays: Dictionary, polygons: int, vertices: int, water_path: String) -> void:
	if vertices > 0:
		var instance := MeshInstance3D.new()
		instance.name = "WaterSurface"
		instance.mesh = make_mesh(arrays)
		instance.material_override = make_material()
		add_child(instance)
	else:
		_problems.append("no water ring in %s" % water_path)
	build_finished.emit(polygons, vertices, water_path)
