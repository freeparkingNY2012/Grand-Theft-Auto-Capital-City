extends Node3D
## Buildings extruded from DCP1 building records (step 4.4.2, flat colour).
##
## Each record is a footprint ring: "xy" holds [x_mm, y_mm] int64 pairs in
## EPSG:32618 millimetres, plus "height_mm". The builder makes a prism per
## footprint (roof fan + side walls) in local metres relative to origin_mm,
## like road_mesh.gd: east becomes +X, north becomes -Z. Rings are stored
## closed (first vertex repeated); the repeated point is dropped here. Rings
## with fewer than 3 distinct points, and zero-length walls, are skipped.
##
## Threading mirrors road_mesh.gd: the geometry maths touches no scene
## state (arrays are built on a WorkerThreadPool task); the ArrayMesh and the
## MeshInstance3D are made here on the main thread. Usage:
##
##     var buildings := Buildings.new()      # preload script, add as child
##     buildings.build_finished.connect(_on_buildings_done)
##     buildings.request_buildings("P_1_0", pack["building"], origin.origin_mm)
##
## signal build_finished(pack_id, mesh_instance, stats)
## stats: {"building_count", "skipped", "vertex_count"}

signal build_finished(pack_id: String, mesh_instance: MeshInstance3D, stats: Dictionary)

const DEFAULT_COLOR := Color(0.72, 0.62, 0.52)
const FALLBACK_HEIGHT_M := 3.2
const WALL_ROUGHNESS := 0.9

var _pending: Dictionary = {}  # task_id -> {"pack_id", "box"}


## Queue one pack's buildings for building on a worker thread. Returns the
## WorkerThreadPool task id, or -1 when there is nothing to build.
func request_buildings(pack_id: String, records: Array, origin_mm: Array) -> int:
	if records.is_empty():
		return -1
	var box: Dictionary = {"result": null}
	var task_id := WorkerThreadPool.add_task(
		_build_entry.bind(records, origin_mm.duplicate(), box), false,
		"building_mesh:" + pack_id)
	_pending[task_id] = {"pack_id": pack_id, "box": box}
	return task_id


## Worker-thread entry point. Pure maths plus one write into the shared box.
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
		var material := StandardMaterial3D.new()
		material.albedo_color = DEFAULT_COLOR
		material.roughness = WALL_ROUGHNESS
		# Winding of footprint rings is not verified here (no Godot run in the
		# sandbox); flat colour with culling off never shows a missing face.
		material.cull_mode = BaseMaterial3D.CULL_DISABLED
		mesh_instance.material_override = material
		add_child(mesh_instance)
		build_finished.emit(pack_id, mesh_instance, arrays)


## Build one pack's buildings synchronously and return them as a node.
static func build_mesh_sync(records: Array, origin_mm: Array) -> MeshInstance3D:
	var arrays := build_building_arrays(records, origin_mm)
	var mesh_instance := MeshInstance3D.new()
	mesh_instance.mesh = make_mesh(arrays)
	var material := StandardMaterial3D.new()
	material.albedo_color = DEFAULT_COLOR
	material.roughness = WALL_ROUGHNESS
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	mesh_instance.material_override = material
	return mesh_instance


## Turn one pack's building records into vertex/normal arrays. Pure maths;
## safe on a worker thread. Returns {"vertices", "normals", "building_count",
## "skipped", "vertex_count"}.
static func build_building_arrays(records: Array, origin_mm: Array) -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var built := 0
	var skipped := 0
	var origin_x := int(origin_mm[0])
	var origin_y := int(origin_mm[1])

	for record in records:
		var xy: Array = record.get("xy", [])
		if xy.size() < 3:
			skipped += 1
			continue
		var height_m := float(record.get("height_mm", 0)) / 1000.0
		if height_m <= 0.0:
			height_m = FALLBACK_HEIGHT_M

		var ring := PackedVector3Array()
		for point in xy:
			var east_m := float(int(point[0]) - origin_x) / 1000.0
			var north_m := float(int(point[1]) - origin_y) / 1000.0
			var v := Vector3(east_m, 0.0, -north_m)
			if ring.is_empty() or not _same_xz(ring[ring.size() - 1], v):
				ring.append(v)
		if ring.size() >= 2 and _same_xz(ring[0], ring[ring.size() - 1]):
			ring.remove_at(ring.size() - 1)
		if ring.size() < 3:
			skipped += 1
			continue

		# Roof fan (seen from above), normal up.
		for i in range(1, ring.size() - 1):
			for idx in [0, i, i + 1]:
				var v: Vector3 = ring[idx]
				vertices.append(Vector3(v.x, height_m, v.z))
				normals.append(Vector3.UP)

		# Side walls; normals horizontal and outward (best effort: sign is
		# derived from ring order; culling is off so visibility never depends on it).
		var count := ring.size()
		for i in range(count):
			var a: Vector3 = ring[i]
			var b: Vector3 = ring[(i + 1) % count]
			var dx := b.x - a.x
			var dz := b.z - a.z
			if absf(dx) < 1e-6 and absf(dz) < 1e-6:
				continue
			var wall_n := Vector3(dz, 0.0, -dx).normalized()
			var quad := [
				Vector3(a.x, 0.0, a.z), Vector3(b.x, 0.0, b.z),
				Vector3(b.x, height_m, b.z), Vector3(a.x, height_m, a.z)]
			for t in [0, 1, 2, 0, 2, 3]:
				vertices.append(quad[t])
				normals.append(wall_n)
		built += 1

	return {
		"vertices": vertices,
		"normals": normals,
		"building_count": built,
		"skipped": skipped,
		"vertex_count": vertices.size(),
	}


static func _same_xz(a: Vector3, b: Vector3) -> bool:
	return absf(a.x - b.x) < 1e-6 and absf(a.z - b.z) < 1e-6


## Make an ArrayMesh from build_building_arrays output. Main thread only.
static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(arrays.get("vertex_count", 0)) == 0:
		return mesh
	var surface_arrays: Array = []
	surface_arrays.resize(Mesh.ARRAY_MAX)
	surface_arrays[Mesh.ARRAY_VERTEX] = arrays["vertices"]
	surface_arrays[Mesh.ARRAY_NORMAL] = arrays["normals"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, surface_arrays)
	return mesh
