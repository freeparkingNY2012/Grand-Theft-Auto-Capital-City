extends Node3D
## Heightfield terrain chunks from a grid of heights (step 5.1.2 prototype;
## the pack-fed builder is step 5.4.1).
##
## `heights` is an Array of rows, each row an Array of floats in metres,
## row 0 at the north edge, every row the same length. The builder turns it
## into one heightfield ArrayMesh: vertices on a regular grid centred on the
## local origin (east +X, south +Z, up +Y), spacing `spacing_m` metres,
## normals from the height gradient (central differences, one-sided at the
## edges). Row-major vertex order; each quad becomes two triangles wound so
## their geometric normal points up.
##
## Threading mirrors road_mesh.gd (the 4.4.1 pattern): the maths in
## build_arrays touches no scene nodes, so it runs on a WorkerThreadPool
## task and writes into a shared box; the ArrayMesh and MeshInstance3D are
## created here on the main thread when the task completes. get_task_result
## is deliberately not used (Godot 4.4.1's parser rejects it; see
## road_mesh.gd).
##
## Usage:
##
##     var terrain := TerrainMesh.new()   # preload this script, add as child
##     terrain.build_finished.connect(_on_terrain_done)
##     terrain.request_heights("chunk", heights, 8.0)
##
## signal build_finished(chunk_id, mesh_instance, stats)

signal build_finished(chunk_id: String, mesh_instance: MeshInstance3D, stats: Dictionary)

var _pending: Dictionary = {}  # task_id -> {"chunk_id", "box"}


## Queue one height grid for building on a worker thread. Returns the
## WorkerThreadPool task id, or -1 (and says why) when the grid cannot make
## a surface: fewer than 2 rows or columns, ragged rows, or a non-positive
## spacing. Empty heights build nothing and say so, like road_mesh.gd.
func request_heights(chunk_id: String, heights: Array, spacing_m: float) -> int:
	if not _grid_ok(heights, spacing_m):
		print("terrain_mesh: chunk %s not built: heights need >= 2 equal rows/cols and spacing > 0 (rows=%d)" % [chunk_id, heights.size()])
		return -1
	var box: Dictionary = {"result": null}
	var task_id := WorkerThreadPool.add_task(
		_build_entry.bind(heights.duplicate(true), spacing_m, box), false, "terrain_mesh:" + chunk_id)
	_pending[task_id] = {"chunk_id": chunk_id, "box": box}
	return task_id


## Worker-thread entry point. Pure maths plus one write into the shared box;
## nothing here touches the scene tree.
static func _build_entry(heights: Array, spacing_m: float, box: Dictionary) -> void:
	box["result"] = build_arrays(heights, spacing_m)


func _process(_delta: float) -> void:
	if _pending.is_empty():
		return
	for task_id in _pending.keys():
		if not WorkerThreadPool.is_task_completed(task_id):
			continue
		var info: Dictionary = _pending[task_id]
		var chunk_id := String(info["chunk_id"])
		_pending.erase(task_id)
		var arrays: Dictionary = info["box"]["result"]
		var mesh_instance := MeshInstance3D.new()
		mesh_instance.name = "Terrain_" + chunk_id
		mesh_instance.mesh = make_mesh(arrays)
		mesh_instance.material_override = make_material()
		add_child(mesh_instance)
		build_finished.emit(chunk_id, mesh_instance, arrays)


## Build one chunk synchronously and return it as a node. For tests and
## small grids; streaming code uses request_heights().
static func build_mesh_sync(heights: Array, spacing_m: float) -> MeshInstance3D:
	var arrays := build_arrays(heights, spacing_m)
	var mesh_instance := MeshInstance3D.new()
	mesh_instance.mesh = make_mesh(arrays)
	mesh_instance.material_override = make_material()
	return mesh_instance


static func _grid_ok(heights: Array, spacing_m: float) -> bool:
	if spacing_m <= 0.0 or heights.size() < 2:
		return false
	var cols := (heights[0] as Array).size()
	if cols < 2:
		return false
	for row in heights:
		if (row as Array).size() != cols:
			return false
	return true


## Turn a height grid into vertex/index arrays. Pure maths; safe to run on a
## worker thread. Returns {"vertices", "normals", "indices", "rows", "cols",
## "spacing_m", "vertex_count", "triangle_count", "height_min_m",
## "height_max_m"}. An unusable grid returns zero counts and no arrays.
static func build_arrays(heights: Array, spacing_m: float) -> Dictionary:
	var stats := {
		"vertices": PackedVector3Array(),
		"normals": PackedVector3Array(),
		"indices": PackedInt32Array(),
		"rows": 0,
		"cols": 0,
		"spacing_m": spacing_m,
		"vertex_count": 0,
		"triangle_count": 0,
		"height_min_m": 0.0,
		"height_max_m": 0.0,
	}
	if not _grid_ok(heights, spacing_m):
		return stats
	var rows := heights.size()
	var cols := (heights[0] as Array).size()
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var h_min := INF
	var h_max := -INF
	for j in rows:
		var row: Array = heights[j]
		for i in cols:
			var h := float(row[i])
			h_min = minf(h_min, h)
			h_max = maxf(h_max, h)
			var x := (float(i) - float(cols - 1) * 0.5) * spacing_m
			var z := (float(j) - float(rows - 1) * 0.5) * spacing_m
			vertices.append(Vector3(x, h, z))
			var h_west := float((heights[j] as Array)[maxi(i - 1, 0)])
			var h_east := float((heights[j] as Array)[mini(i + 1, cols - 1)])
			var h_north := float((heights[maxi(j - 1, 0)] as Array)[i])
			var h_south := float((heights[mini(j + 1, rows - 1)] as Array)[i])
			var dhdx := (h_east - h_west) / (2.0 * spacing_m)
			var dhdz := (h_south - h_north) / (2.0 * spacing_m)
			normals.append(Vector3(-dhdx, 1.0, -dhdz).normalized())
	for j in range(rows - 1):
		for i in range(cols - 1):
			var a := j * cols + i
			var b := a + 1
			var c := a + cols
			var d := c + 1
			indices.append_array(PackedInt32Array([a, c, b, b, c, d]))
	stats["vertices"] = vertices
	stats["normals"] = normals
	stats["indices"] = indices
	stats["rows"] = rows
	stats["cols"] = cols
	stats["vertex_count"] = vertices.size()
	stats["triangle_count"] = indices.size() / 3
	stats["height_min_m"] = h_min
	stats["height_max_m"] = h_max
	return stats


## Make an ArrayMesh from build_arrays output. Main thread only.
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


static func make_material() -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.42, 0.48, 0.34)
	material.roughness = 1.0
	# The prototype must be visible from the capture camera whatever the
	# winding ends up being; the pack-fed builder (5.4.1) decides for real.
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	return material
