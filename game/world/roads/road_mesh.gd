extends Node3D
## Road ribbons from pack records (step 4.4.1).
##
## Each road record is a centreline: "xy" holds [x_mm, y_mm] int64 pairs in
## EPSG:32618 millimetres, plus "lanes". The builder turns the centreline into
## a flat strip of quads: at every point the strip direction is the normalised
## average of its neighbouring segments, the two edge vertices sit half the
## road width either side of the point, and consecutive points form quads.
## Width (step 6.2.1, road_width_m): the record's width_mm when > 0, else
## lanes * 3.5 m when lanes > 0, else the lane count for the road class
## (CLASS_LANES, default 2) * 3.5 m; clamped to [3, 18] m either way.
## Records with fewer than 2 points, and zero-length segments, are skipped.
##
## Coordinates are converted from absolute millimetres to metres relative to
## an origin (see floating_origin.gd): east becomes +X, north becomes -Z, so
## looking down with up=north puts the map the right way up. The subtraction
## is int64 before any float conversion, so a northing near 4.3e9 mm loses
## nothing.
##
## Threading: the geometry maths (build_road_arrays) touches no scene nodes
## and no engine singletons, so it runs on a WorkerThreadPool task. Creating
## the ArrayMesh and adding the MeshInstance3D to the tree happens here on
## the main thread when the task completes. Usage:
##
##     var roads := RoadMesh.new()          # preload this script, add as child
##     roads.build_finished.connect(_on_roads_done)
##     roads.request_roads("P_1_1", pack["road"], origin_mm)
##
## signal build_finished(pack_id, mesh_instance, stats)

signal build_finished(pack_id: String, mesh_instance: MeshInstance3D, stats: Dictionary)

const Heightfield := preload("res://world/terrain/heightfield.gd")

const LANE_WIDTH_M := 3.5
const MIN_WIDTH_M := 3.0
const MAX_WIDTH_M := 18.0
const DEFAULT_LANES := 2
## Lane counts per road class (mirrors LANES_BY_CLASS in tools/fuse/run.py),
## used only when a record carries neither width_mm nor lanes.
const CLASS_LANES := {
	"motorway": 4, "trunk": 4, "primary": 3, "secondary": 2, "tertiary": 2,
	"residential": 2, "unclassified": 2, "service": 1, "living_street": 1,
	"motorway_link": 4, "trunk_link": 4, "primary_link": 3,
	"secondary_link": 2, "tertiary_link": 2,
	"footway": 0, "pedestrian": 0, "cycleway": 0, "path": 0,
}
const LIFT_M := 0.15  # strip height above the ground plane, avoids z-fighting

var _pending: Dictionary = {}  # task_id -> {"pack_id", "box"}


## Ribbon width in metres for one pack record (step 6.2.1). Pure data:
## width_mm (the OSM `width` tag, or the PROC class derivation from 6.1.3)
## wins over lanes, lanes win over the class fallback; every rung is
## clamped to [MIN_WIDTH_M, MAX_WIDTH_M] so a bad tag cannot draw a
## hairline or a motorway out of a footway. No scene-tree access.
static func road_width_m(record: Dictionary) -> float:
	var width_mm := int(record.get("width_mm", 0))
	if width_mm > 0:
		return clampf(float(width_mm) / 1000.0, MIN_WIDTH_M, MAX_WIDTH_M)
	var lanes := int(record.get("lanes", 0))
	if lanes <= 0:
		lanes = int(CLASS_LANES.get(str(record.get("highway", "")), DEFAULT_LANES))
	return clampf(float(lanes) * LANE_WIDTH_M, MIN_WIDTH_M, MAX_WIDTH_M)


## Queue one pack's roads for building on a worker thread. Returns the
## WorkerThreadPool task id, or -1 when there is nothing to build. The worker
## writes its arrays into a shared box (@see _build_entry); the box is read
## here only after the task reports completion. (get_task_result is not used:
## Godot 4.4.1's GDScript parser rejects it — CI run 52603186905, exact error
## 'Static function "get_task_result()" not found in base
## "GDScriptNativeClass"'.)
func request_roads(pack_id: String, records: Array, origin_mm: Array, terrain: Dictionary = {}) -> int:
	if records.is_empty():
		return -1
	var box: Dictionary = {"result": null}
	# The worker only reads this dictionary. A deep copy keeps the caller's
	# streaming data independent while the task is in flight.
	var terrain_copy := terrain.duplicate(true)
	var task_id := WorkerThreadPool.add_task(
		_build_entry.bind(records, origin_mm.duplicate(), terrain_copy, box), false, "road_mesh:" + pack_id)
	_pending[task_id] = {"pack_id": pack_id, "box": box}
	return task_id


## Worker-thread entry point. Pure maths (build_road_arrays) plus one write
## into the shared box; nothing here touches the scene tree.
static func _build_entry(records: Array, origin_mm: Array, terrain: Dictionary, box: Dictionary) -> void:
	box["result"] = build_road_arrays(records, origin_mm, terrain)


func _process(_delta: float) -> void:
	if _pending.is_empty():
		return
	for task_id in _pending.keys():
		if not WorkerThreadPool.is_task_completed(task_id):
			continue
		var info: Dictionary = _pending[task_id]
		var pack_id := String(info["pack_id"])
		_pending.erase(task_id)
		var arrays: Dictionary = info["box"]["result"]
		var mesh_instance := MeshInstance3D.new()
		mesh_instance.name = "Roads_" + pack_id
		mesh_instance.mesh = make_mesh(arrays)
		var material := StandardMaterial3D.new()
		material.albedo_color = Color(0.32, 0.32, 0.33)
		material.roughness = 0.95
		# The strip is a flat surface meant to be seen from above. Its winding
		# reads as a back face from that side (the Z axis is negated to put north
		# up), so with the default culling the ribbons are invisible in a
		# top-down shot - which is exactly what the first 4.4.1 picture showed.
		material.cull_mode = BaseMaterial3D.CULL_DISABLED
		mesh_instance.material_override = material
		add_child(mesh_instance)
		build_finished.emit(pack_id, mesh_instance, arrays)


## Build the ribbon for one pack synchronously and return it as a node.
## For tests and small packs; streaming code uses request_roads().
static func build_mesh_sync(records: Array, origin_mm: Array, terrain: Dictionary = {}) -> MeshInstance3D:
	var arrays := build_road_arrays(records, origin_mm, terrain)
	var mesh_instance := MeshInstance3D.new()
	mesh_instance.mesh = make_mesh(arrays)
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.32, 0.32, 0.33)
	material.roughness = 0.95
	# Flat strip meant to be seen from above; its winding reads as a back face
	# from that side, so the default culling hides it in a top-down shot.
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	mesh_instance.material_override = material
	return mesh_instance


## Turn one pack's road records into vertex/index arrays. Pure maths; safe to
## run on a worker thread. Returns {"vertices", "normals", "indices",
## "road_count", "skipped", "vertex_count", "terrain_samples",
## "terrain_misses"}. With no terrain dictionary the original flat LIFT_M
## behaviour is retained; PilotStreamed supplies loaded DTM tiles to sample
## both edges of every ribbon vertex.
static func build_road_arrays(records: Array, origin_mm: Array, terrain: Dictionary = {}) -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var built := 0
	var skipped := 0
	var terrain_samples := 0
	var terrain_misses := 0
	var origin_x := int(origin_mm[0])
	var origin_y := int(origin_mm[1])

	for record in records:
		var xy: Array = record.get("xy", [])
		if xy.size() < 2:
			skipped += 1
			continue
		var half_width := road_width_m(record) * 0.5

		var points: Array = []
		for pair in xy:
			var east_m := float(int(pair[0]) - origin_x) / 1000.0
			var north_m := float(int(pair[1]) - origin_y) / 1000.0
			points.append(Vector2(east_m, north_m))

		var first_vertex := vertices.size()
		var kept := 0
		for i in points.size():
			var dir: Vector2
			if i == 0:
				dir = points[1] - points[0]
			elif i == points.size() - 1:
				dir = points[i] - points[i - 1]
			else:
				dir = points[i + 1] - points[i - 1]
			if dir.length_squared() <= 0.0:
				continue
			dir = dir.normalized()
			var side := Vector2(-dir.y, dir.x) * half_width
			var centre: Vector2 = points[i]
			var left_east := centre.x + side.x
			var left_north := centre.y + side.y
			var right_east := centre.x - side.x
			var right_north := centre.y - side.y
			var left_y := LIFT_M
			var right_y := LIFT_M
			if not terrain.is_empty():
				var left_ground := Heightfield.sample_height(terrain, left_east, left_north)
				var right_ground := Heightfield.sample_height(terrain, right_east, right_north)
				if bool(left_ground.get("found", false)):
					left_y = float(left_ground.get("height", 0.0)) + LIFT_M
					terrain_samples += 1
				else:
					terrain_misses += 1
				if bool(right_ground.get("found", false)):
					right_y = float(right_ground.get("height", 0.0)) + LIFT_M
					terrain_samples += 1
				else:
					terrain_misses += 1
			vertices.append(Vector3(left_east, left_y, -left_north))
			vertices.append(Vector3(right_east, right_y, -right_north))
			normals.append(Vector3.UP)
			normals.append(Vector3.UP)
			kept += 1
		if kept < 2:
			# Degenerate centreline: drop the vertices just appended.
			vertices.resize(first_vertex)
			normals.resize(first_vertex)
			skipped += 1
			continue
		for i in range(first_vertex, vertices.size() - 2, 2):
			indices.append_array(PackedInt32Array([i, i + 1, i + 2, i + 1, i + 3, i + 2]))
		built += 1

	return {
		"vertices": vertices,
		"normals": normals,
		"indices": indices,
		"road_count": built,
		"skipped": skipped,
		"vertex_count": vertices.size(),
		"terrain_samples": terrain_samples,
		"terrain_misses": terrain_misses,
	}


## Make an ArrayMesh from build_road_arrays output. Main thread only.
static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(arrays.get("vertex_count", 0)) == 0:
		return mesh
	var surface_arrays: Array = []
	surface_arrays.resize(Mesh.ARRAY_MAX)
	surface_arrays[Mesh.ARRAY_VERTEX] = arrays["vertices"]
	surface_arrays[Mesh.ARRAY_NORMAL] = arrays["normals"]
	surface_arrays[Mesh.ARRAY_INDEX] = arrays["indices"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, surface_arrays)
	return mesh
