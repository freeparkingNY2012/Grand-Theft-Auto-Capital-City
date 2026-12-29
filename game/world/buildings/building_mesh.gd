extends Node3D
## Buildings extruded from DCP1 building records (step 4.4.2).
##
## Each building record carries a footprint ring in "xy" — [x_mm, y_mm] int64
## pairs in EPSG:32618 millimetres — and its height in "height_mm". The builder
## makes one prism per footprint: a roof fan over the ring at the building's
## height and a quad wall per ring edge. Flat colour per building for now, drawn
## as vertex colour so one material serves every building.
##
## Coordinates: east becomes +X, north becomes -Z, metres relative to the same
## origin the roads use (floating_origin.gd), so buildings and roads line up.
## The millimetres are subtracted in int64 before the float conversion.
##
## Threading is the same contract as road_mesh.gd: build_building_arrays() is
## pure maths and runs on a WorkerThreadPool task; creating the ArrayMesh and
## adding the MeshInstance3D happens here, on the main thread, when the task
## reports completion. (get_task_result() is not used — the 4.4.1 session found
## that Godot 4.4.1's GDScript parser rejects it; the worker writes into a box.)
##
## signal build_finished(pack_id, mesh_instance, stats)

signal build_finished(pack_id: String, mesh_instance: MeshInstance3D, stats: Dictionary)

const FLOOR_M := 3.2  # used only when a record has neither height nor levels
const MIN_HEIGHT_M := 2.5
## Warm, distinct-from-the-ground colours; picked per building by osm_id so a
## re-run of the same pack paints the same colours.
const COLOURS: Array = [
	Color(0.78, 0.66, 0.52),
	Color(0.7, 0.6, 0.5),
	Color(0.84, 0.72, 0.58),
	Color(0.64, 0.56, 0.52),
]

var _pending: Dictionary = {}  # task_id -> {"pack_id", "box"}


## Queue one pack's buildings for building on a worker thread. Returns the task
## id, or -1 when the pack has no building records.
func request_buildings(pack_id: String, records: Array, origin_mm: Array) -> int:
	if records.is_empty():
		return -1
	var box: Dictionary = {"result": null}
	var task_id := WorkerThreadPool.add_task(
		_build_entry.bind(records, origin_mm.duplicate(), box), false, "building_mesh:" + pack_id)
	_pending[task_id] = {"pack_id": pack_id, "box": box}
	return task_id


## Worker-thread entry point: pure maths plus one write into the shared box.
static func _build_entry(records: Array, origin_mm: Array, box: Dictionary) -> void:
	box["result"] = build_building_arrays(records, origin_mm)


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
		mesh_instance.name = "Buildings_" + pack_id
		mesh_instance.mesh = make_mesh(arrays)
		add_child(mesh_instance)
		build_finished.emit(pack_id, mesh_instance, arrays)


## Height in metres for one record: height_mm, else levels * FLOOR_M, else the
## default. The fused data always carries a height (tools/fuse/run.py seeds one),
## so the fallbacks only matter for a hand-written pack.
static func height_m(record: Dictionary) -> float:
	var height := float(int(record.get("height_mm", 0))) / 1000.0
	if height > 0.0:
		return maxf(height, MIN_HEIGHT_M)
	var levels := int(record.get("levels", 0))
	if levels > 0:
		return maxf(float(levels) * FLOOR_M, MIN_HEIGHT_M)
	return FLOOR_M


## Which flat colour a building gets: picked by osm_id, so a re-run of the same
## pack paints the same building the same colour.
static func colour_index(record: Dictionary) -> int:
	var osm_id := int(record.get("osm_id", 0))
	return absi(osm_id) % COLOURS.size()


## Turn one pack's building records into geometry: one array set per flat
## colour, so the mesh gets one surface per colour and needs no vertex colours.
## Pure maths, safe on a worker thread. Returns {"groups": {colour index: 
## {"vertices", "normals", "indices"}}, "building_count", "triangles",
## "vertex_count", "max_height_m"}.
static func build_building_arrays(records: Array, origin_mm: Array) -> Dictionary:
	var groups: Dictionary = {}
	var origin_x := int(origin_mm[0])
	var origin_y := int(origin_mm[1])
	var built := 0
	var triangles := 0
	var tallest := 0.0

	for record in records:
		var xy: Array = record.get("xy", [])
		if xy.size() < 3:
			continue
		var height := height_m(record)
		var slot := colour_index(record)
		if not groups.has(slot):
			groups[slot] = {"vertices": PackedVector3Array(), "normals": PackedVector3Array(), "indices": PackedInt32Array()}
		var group: Dictionary = groups[slot]
		var vertices: PackedVector3Array = group["vertices"]
		var normals: PackedVector3Array = group["normals"]
		var indices: PackedInt32Array = group["indices"]
		var ring: Array = []
		for pair in xy:
			ring.append(Vector2(float(int(pair[0]) - origin_x) / 1000.0, float(int(pair[1]) - origin_y) / 1000.0))
		var first := vertices.size()
		# Walls: one quad per ring edge, from the ground up to the roof.
		for i in ring.size():
			var a: Vector2 = ring[i]
			var b: Vector2 = ring[(i + 1) % ring.size()]
			var edge := b - a
			if edge.length_squared() <= 0.0:
				continue
			var normal := Vector3(edge.y, 0.0, -edge.x).normalized()
			var base := vertices.size()
			vertices.append(Vector3(a.x, 0.0, -a.y))
			vertices.append(Vector3(b.x, 0.0, -b.y))
			vertices.append(Vector3(b.x, height, -b.y))
			vertices.append(Vector3(a.x, height, -a.y))
			for n in 4:
				normals.append(normal)
			for index in [0, 1, 2, 0, 2, 3]:
				indices.append(base + index)
			triangles += 2
		# Roof: a fan over the ring, so the building reads as a solid block from
		# above. Winding does not matter for seeing it: the material does not cull.
		for i in range(1, ring.size() - 1):
			var roof_base := vertices.size()
			for corner in [ring[0], ring[i], ring[i + 1]]:
				vertices.append(Vector3(corner.x, height, -corner.y))
				normals.append(Vector3.UP)
			indices.append_array(PackedInt32Array([roof_base, roof_base + 1, roof_base + 2]))
			triangles += 1
		if vertices.size() == first:
			continue
		group["vertices"] = vertices
		group["normals"] = normals
		group["indices"] = indices
		built += 1
		tallest = maxf(tallest, height)

	var vertex_count := 0
	for slot in groups.keys():
		vertex_count += (groups[slot]["vertices"] as PackedVector3Array).size()

	return {
		"groups": groups,
		"building_count": built,
		"triangles": triangles,
		"vertex_count": vertex_count,
		"max_height_m": tallest,
	}


## One material per colour slot: flat albedo, unshaded, no culling.
## Unshaded because the step asks for a flat colour per building and because the
## first lit attempt drew the buildings near-black in the runner's compatibility
## renderer (124 dark pixels, no warm ones) while the lit ground plane was fine;
## an unshaded material removes lighting and shadows from the question entirely.
static func material(slot: int) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = COLOURS[slot % COLOURS.size()]
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat


## Make an ArrayMesh from build_building_arrays output: one surface per colour,
## each with its own flat material. Main thread only.
static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	var groups: Dictionary = arrays.get("groups", {})
	var slots: Array = groups.keys()
	slots.sort()
	for slot in slots:
		var group: Dictionary = groups[slot]
		if (group["vertices"] as PackedVector3Array).is_empty():
			continue
		var surface_arrays: Array = []
		surface_arrays.resize(Mesh.ARRAY_MAX)
		surface_arrays[Mesh.ARRAY_VERTEX] = group["vertices"]
		surface_arrays[Mesh.ARRAY_NORMAL] = group["normals"]
		surface_arrays[Mesh.ARRAY_INDEX] = group["indices"]
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, surface_arrays)
		mesh.surface_set_material(mesh.get_surface_count() - 1, material(int(slot)))
	return mesh


## Build one pack's buildings synchronously and return a node. For tests and for
## small packs; the streaming path uses request_buildings().
static func build_mesh_sync(records: Array, origin_mm: Array) -> MeshInstance3D:
	var mesh_instance := MeshInstance3D.new()
	mesh_instance.mesh = make_mesh(build_building_arrays(records, origin_mm))
	return mesh_instance
