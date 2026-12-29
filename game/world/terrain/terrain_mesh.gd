extends RefCounted
## Chunked heightfield terrain from a regular height grid (step 5.1.2
## prototype; approach per docs/tech/TERRAIN_SPIKE.md option A).
##
## build_heightfield() is pure (no scene state), so it can run on a
## WorkerThreadPool task like road_mesh.gd. Heights are row-major
## (rows = northing steps from the chunk's south edge, cols = easting
## steps), spacing cell_m metres. Vertex normals are up for now; slope
## shading is a later phase concern (see TECHNIQUES.md triplanar row).

static func build_heightfield(heights: PackedFloat32Array, cols: int, rows: int, cell_m: float) -> ArrayMesh:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	for r in range(rows - 1):
		for c in range(cols - 1):
			var quads := [
				[c, r], [c + 1, r], [c + 1, r + 1],
				[c, r], [c + 1, r + 1], [c, r + 1],
			]
			for q in quads:
				var gx: int = q[0]
				var gy: int = q[1]
				verts.append(Vector3(gx * cell_m, heights[gy * cols + gx], gy * cell_m))
				normals.append(Vector3.UP)
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


static func vertex_count(cols: int, rows: int) -> int:
	return maxi(cols - 1, 0) * maxi(rows - 1, 0) * 6
