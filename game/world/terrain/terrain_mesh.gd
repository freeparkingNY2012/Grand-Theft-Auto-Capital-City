extends Node3D
## Terrain chunk meshes from DTM1 tiles (step 5.3.2).
##
## One ArrayMesh per tile, built on a WorkerThreadPool task and added on the
## main thread when the task completes — the game/world/roads/road_mesh.gd
## pattern. The maths (build_tile_arrays) touches no scene nodes, so it runs
## on the worker; creating the ArrayMesh and adding the MeshInstance3D
## happens here on the main thread.
##
## Input samples: rows of int decimetres, row 0 at the south edge, column 0
## at the west edge (the DTM1 order, docs/tech/TERRAIN.md). Heights become
## vertex y in metres (sample / 10.0). Bounds are EPSG:32618 millimetres
## [west, south, east, north]; vertex x/z are metres relative to origin_mm
## (east +X, north -Z, the road_mesh.gd convention), computed in int64
## before float conversion where the tile bounds are involved.
##
## Nodata (-32768): the post exists but its height is 0 m, and any triangle
## touching a nodata post is skipped, so missing data reads as holes in the
## ground instead of spikes.
##
## Usage:
##
##     var terrain := TerrainMesh.new()   # preload this script, add as child
##     terrain.build_finished.connect(_on_tile_done)
##     terrain.request_tile("T_0_0", samples_dm, bounds_mm, origin_mm)
##
## signal build_finished(tile_id, mesh_instance, stats)

signal build_finished(tile_id: String, mesh_instance: MeshInstance3D, stats: Dictionary)

const NODATA_DM := -32768

var _pending: Dictionary = {}  # task_id -> {"tile_id", "box"}


## Queue one tile for building on a worker thread. Returns the
## WorkerThreadPool task id, or -1 when there is nothing to build.
func request_tile(tile_id: String, samples_dm: Array, bounds_mm: Array, origin_mm: Array) -> int:
	if samples_dm.is_empty() or (samples_dm[0] as Array).is_empty():
		return -1
	var payload: Dictionary = {
		"samples": samples_dm,
		"bounds_mm": bounds_mm.duplicate(),
		"origin_mm": origin_mm.duplicate(),
	}
	var box: Dictionary = {"result": null}
	var task_id := WorkerThreadPool.add_task(
		_build_entry.bind(payload, box), false, "terrain_mesh:" + tile_id)
	_pending[task_id] = {"tile_id": tile_id, "box": box}
	return task_id


## Worker-thread entry point. Pure maths plus one write into the shared box.
static func _build_entry(payload: Dictionary, box: Dictionary) -> void:
	box["result"] = build_tile_arrays(payload["samples"], payload["bounds_mm"], payload["origin_mm"])


func _process(_delta: float) -> void:
	if _pending.is_empty():
		return
	for task_id in _pending.keys():
		if not WorkerThreadPool.is_task_completed(task_id):
			continue
		var info: Dictionary = _pending[task_id]
		var tile_id := String(info["tile_id"])
		_pending.erase(task_id)
		var arrays: Dictionary = info["box"]["result"]
		var mesh_instance := MeshInstance3D.new()
		mesh_instance.name = "Terrain_" + tile_id
		mesh_instance.mesh = make_mesh(arrays)
		add_child(mesh_instance)
		build_finished.emit(tile_id, mesh_instance, arrays)


## Build one tile synchronously and return it as a node. For tests and small
## tiles; streaming code uses request_tile().
static func build_mesh_sync(samples_dm: Array, bounds_mm: Array, origin_mm: Array) -> MeshInstance3D:
	var arrays := build_tile_arrays(samples_dm, bounds_mm, origin_mm)
	var mesh_instance := MeshInstance3D.new()
	mesh_instance.mesh = make_mesh(arrays)
	return mesh_instance


## Turn one tile's samples into vertex/normal/index arrays. Pure maths; safe
## on a worker thread. Returns {"vertices", "normals", "indices",
## "vertex_count", "triangle_count", "nodata_count"}.
static func build_tile_arrays(samples_dm: Array, bounds_mm: Array, origin_mm: Array) -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var rows := samples_dm.size()
	var columns := 0
	if rows > 0:
		columns = (samples_dm[0] as Array).size()
	if rows < 2 or columns < 2:
		return {"vertices": vertices, "normals": normals, "indices": indices,
			"vertex_count": 0, "triangle_count": 0, "nodata_count": 0}
	var west_mm := int(bounds_mm[0])
	var south_mm := int(bounds_mm[1])
	var east_mm := int(bounds_mm[2])
	var north_mm := int(bounds_mm[3])
	var origin_x := int(origin_mm[0])
	var origin_y := int(origin_mm[1])
	var step_x := float(east_mm - west_mm) / float(columns - 1)
	var step_y := float(north_mm - south_mm) / float(rows - 1)

	var heights := PackedFloat32Array()
	heights.resize(rows * columns)
	var nodata_count := 0
	for r in rows:
		var row: Array = samples_dm[r]
		for c in columns:
			var dm := int(row[c])
			if dm == NODATA_DM:
				nodata_count += 1
				heights[r * columns + c] = 0.0
			else:
				heights[r * columns + c] = float(dm) / 10.0

	vertices.resize(rows * columns)
	normals.resize(rows * columns)
	for r in rows:
		for c in columns:
			var x := (float(west_mm - origin_x) + float(c) * step_x) / 1000.0
			var north := (float(south_mm - origin_y) + float(r) * step_y) / 1000.0
			var idx := r * columns + c
			vertices[idx] = Vector3(x, float(heights[idx]), -north)
			var c_west := maxi(c - 1, 0)
			var c_east := mini(c + 1, columns - 1)
			var r_south := maxi(r - 1, 0)
			var r_north := mini(r + 1, rows - 1)
			var dh_dx := (float(heights[r * columns + c_east]) - float(heights[r * columns + c_west])) \
				/ (float(c_east - c_west) * step_x / 1000.0)
			var dh_dn := (float(heights[r_north * columns + c]) - float(heights[r_south * columns + c])) \
				/ (float(r_north - r_south) * step_y / 1000.0)
			normals[idx] = Vector3(-dh_dx, 1.0, dh_dn).normalized()

	for r in rows - 1:
		for c in columns - 1:
			var a := r * columns + c
			var b := a + 1
			var cc := a + columns
			var d := cc + 1
			# Skip quads touching a nodata post: holes, not spikes.
			if int((samples_dm[r] as Array)[c]) == NODATA_DM \
					or int((samples_dm[r] as Array)[c + 1]) == NODATA_DM \
					or int((samples_dm[r + 1] as Array)[c]) == NODATA_DM \
					or int((samples_dm[r + 1] as Array)[c + 1]) == NODATA_DM:
				continue
			indices.append_array(PackedInt32Array([a, b, cc, b, d, cc]))

	return {
		"vertices": vertices,
		"normals": normals,
		"indices": indices,
		"vertex_count": vertices.size(),
		"triangle_count": int(indices.size() / 3),
		"nodata_count": nodata_count,
	}


## Make an ArrayMesh from build_tile_arrays output. Main thread only.
static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(arrays.get("vertex_count", 0)) == 0 or int(arrays.get("triangle_count", 0)) == 0:
		return mesh
	var surface_arrays: Array = []
	surface_arrays.resize(Mesh.ARRAY_MAX)
	surface_arrays[Mesh.ARRAY_VERTEX] = arrays["vertices"]
	surface_arrays[Mesh.ARRAY_NORMAL] = arrays["normals"]
	surface_arrays[Mesh.ARRAY_INDEX] = arrays["indices"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, surface_arrays)
	return mesh
