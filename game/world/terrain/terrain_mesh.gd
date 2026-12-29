extends RefCounted
## Chunked heightfield meshes from a height grid (step 5.1.2 prototype;
## production pack integration is step 5.4.1).
##
## Input: `heights` is an Array of rows, each row an Array of heights in
## metres. Row 0 is the south edge, the last row the north edge; column 0 is
## the west edge. `post_m` is the sample spacing in metres. Output vertices
## are local metres centred on the chunk: east = +X, north = -Z (the
## road_mesh.gd convention), Y up.
##
## The maths here is pure (no scene state, no engine singletons), so it is
## safe to run in a WorkerThreadPool task; make_mesh() and adding the
## MeshInstance3D happen on the main thread. Normals come from central
## differences of the height grid (forward/backward differences on edges).
## Triangles wind counter-clockwise seen from above, so faces point up.
##
## Returns from build_chunk_arrays: {"vertices", "normals", "indices",
## "vertex_count", "triangle_count", "cols", "rows"}.


static func build_chunk_arrays(heights: Array, post_m: float) -> Dictionary:
	var rows := heights.size()
	if rows < 2:
		return _empty(0, rows)
	var cols: int = heights[0].size()
	if cols < 2:
		return _empty(cols, rows)

	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var width_m := float(cols - 1) * post_m
	var depth_m := float(rows - 1) * post_m

	for r in rows:
		for c in cols:
			var x := -width_m * 0.5 + float(c) * post_m
			# Row 0 is south (+Z); north is -Z.
			var z := depth_m * 0.5 - float(r) * post_m
			vertices.append(Vector3(x, float(heights[r][c]), z))
			var dh_dx := _slope(heights, r, c, 0, 1, cols, rows, post_m)
			var dh_dz := _slope(heights, r, c, -1, 0, cols, rows, post_m)
			normals.append(Vector3(-dh_dx, 1.0, -dh_dz).normalized())

	for r in range(rows - 1):
		for c in range(cols - 1):
			var a := r * cols + c
			var b := a + 1
			var d := a + cols
			var e := d + 1
			indices.append_array(PackedInt32Array([a, b, d, b, e, d]))

	return {
		"vertices": vertices,
		"normals": normals,
		"indices": indices,
		"vertex_count": vertices.size(),
		"triangle_count": indices.size() / 3,
		"cols": cols,
		"rows": rows,
	}


## Height slope along one grid axis at (r, c): central difference where both
## neighbours exist, one-sided on the edges. Row axis is flipped by the
## caller (row+1 is north = -Z, hence the -1 row step for d/dz).
static func _slope(heights: Array, r: int, c: int, dr: int, dc: int, cols: int, rows: int, post_m: float) -> float:
	var r0 := r - dr
	var c0 := c - dc
	var r1 := r + dr
	var c1 := c + dc
	var has_lo := r0 >= 0 and r0 < rows and c0 >= 0 and c0 < cols
	var has_hi := r1 >= 0 and r1 < rows and c1 >= 0 and c1 < cols
	if has_lo and has_hi:
		return (float(heights[r1][c1]) - float(heights[r0][c0])) / (2.0 * post_m)
	if has_hi:
		return (float(heights[r1][c1]) - float(heights[r][c])) / post_m
	if has_lo:
		return (float(heights[r][c]) - float(heights[r0][c0])) / post_m
	return 0.0


static func _empty(cols: int, rows: int) -> Dictionary:
	return {
		"vertices": PackedVector3Array(),
		"normals": PackedVector3Array(),
		"indices": PackedInt32Array(),
		"vertex_count": 0,
		"triangle_count": 0,
		"cols": cols,
		"rows": rows,
	}


## Make an ArrayMesh from build_chunk_arrays output. Main thread only.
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
