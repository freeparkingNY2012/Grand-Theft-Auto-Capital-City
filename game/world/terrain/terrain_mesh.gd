extends RefCounted
## Terrain chunk meshes from DTM1 tiles (step 5.3.2).
##
## One DTM1 tile (docs/tech/TERRAIN.md) becomes one ArrayMesh: samples are
## int16 decimetres, row 0 south, col 0 west; vertex y is sample / 10.0
## metres. The grid maths is the 5.1.6 prototype's (heightfield.gd): array
## building is pure maths and runs on a WorkerThreadPool task; make_mesh()
## wraps the arrays on the main thread. Coordinates are tile-local metres
## centred on the tile (east +X, north -Z, up +Y); step 5.3.4 positions
## each tile node from its header bounds_mm in the streamed scene.
##
## Nodata posts (-32768) become 0.0 m and are counted in the result box,
## so a tile with holes still meshes; the count is printed by callers.

const Heightfield := preload("res://world/terrain/heightfield.gd")

const NODATA_DM := -32768


## Convert DTM1 dm samples ([row][col], row 0 south) to a flat metres
## height array in the heightfield row order (row 0 south, then north).
static func dm_to_metres(samples: Array) -> Dictionary:
	var rows := samples.size()
	var cols := int(samples[0].size()) if rows > 0 else 0
	var heights := PackedFloat32Array()
	var nodata_count := 0
	heights.resize(rows * cols)
	for j in rows:
		var row: Array = samples[j]
		if row.size() != cols:
			continue
		for i in cols:
			var dm := int(row[i])
			if dm == NODATA_DM:
				nodata_count += 1
				heights[j * cols + i] = 0.0
			else:
				heights[j * cols + i] = float(dm) / 10.0
	return {"heights": heights, "nodata_count": nodata_count, "cols": cols, "rows": rows}


## Worker-thread entry point: build one tile's arrays into the shared box.
## Nothing here touches the scene tree.
static func build_tile(samples_dm: Array, spacing_m: float, box: Dictionary) -> void:
	box["thread_id"] = OS.get_thread_caller_id()
	var converted := dm_to_metres(samples_dm)
	var cols := int(converted["cols"])
	var rows := int(converted["rows"])
	var result := Heightfield.build_arrays(converted["heights"], cols, spacing_m) \
		if cols == rows else {}
	if cols != rows:
		result = {"vertices": PackedVector3Array(), "normals": PackedVector3Array(),
			"indices": PackedInt32Array(), "vertex_count": 0, "triangle_count": 0}
	result["nodata_count"] = int(converted["nodata_count"])
	box["result"] = result


## Queue one tile on a WorkerThreadPool thread (the heightfield pattern).
## Returns the task id, or -1 when the pool refused.
func request_tile(samples_dm: Array, spacing_m: float, box: Dictionary) -> int:
	return WorkerThreadPool.add_task(
		build_tile.bind(samples_dm, spacing_m, box), false, "terrain_mesh")


## Wrap build_tile() output in an ArrayMesh. Main thread only.
static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	return Heightfield.make_mesh(arrays)


## First terrain material (step 5.3.3): one flat colour shaded by the
## vertex normals the builder already computes. No textures yet.
static func terrain_material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.42, 0.48, 0.36)
	mat.roughness = 1.0
	return mat
