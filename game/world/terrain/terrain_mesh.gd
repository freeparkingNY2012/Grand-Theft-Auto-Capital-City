extends RefCounted
## Chunked heightfield terrain from a regular height grid (step 5.1.2
## prototype; approach per docs/tech/TERRAIN_SPIKE.md option A).
##
## build_heightfield() is pure (no scene state), so it can run on a
## WorkerThreadPool task like road_mesh.gd. Heights are row-major
## (rows = northing steps from the chunk's south edge, cols = easting
## steps), spacing cell_m metres. Vertex normals are up.
##
## Step 5.4.1 adds the pack builder: build_terrain_arrays() turns one
## pack's DCP1 terrain record (9x9 corner heights in mm, D-043) into
## worker-thread-ready arrays in metres relative to the floating origin,
## with normals from the height gradient. Empty or short heights return
## an empty Dictionary ("builds nothing"); the caller says so in its log.
## sample_height_mm() bilinear-samples one pack grid for 5.4.3 lifting.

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


## Pack terrain (step 5.4.1): heights_mm row-major south->north, west->east,
## cols x rows grid, cell_m spacing, offset_m = pack south-west corner in
## metres relative to the floating origin. World convention matches
## road_mesh/building_mesh: x east, z = -(northing rel. origin), so row gy
## (northward) lands at offset_m.z - gy * cell_m. Returns {"vertices",
## "normals", "colors"} PackedArrays, or {} when heights are missing/short
## (builds nothing).
##
## Worker entry point for the road_mesh box pattern (5.4.3): writes
## build_terrain_arrays() into box["result"] on a worker thread.
static func build_terrain_arrays(heights_mm: PackedInt32Array, cols: int, rows: int, cell_m: float, offset_m: Vector3) -> Dictionary:
	if heights_mm.size() < cols * rows or cols < 2 or rows < 2:
		return {}
	var h := PackedFloat32Array()
	h.resize(cols * rows)
	for i in range(cols * rows):
		h[i] = float(heights_mm[i]) / 1000.0
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	for r in range(rows - 1):
		for c in range(cols - 1):
			var quads := [
				[c, r], [c + 1, r], [c + 1, r + 1],
				[c, r], [c + 1, r + 1], [c, r + 1],
			]
			for q in quads:
				var gx: int = q[0]
				var gy: int = q[1]
				verts.append(Vector3(
					offset_m.x + gx * cell_m,
					offset_m.y + h[gy * cols + gx],
					offset_m.z - gy * cell_m))
				var n := _gradient_normal(h, cols, rows, gx, gy, cell_m)
				normals.append(n)
				colors.append(band_color(h[gy * cols + gx], n))
	return {"vertices": verts, "normals": normals, "colors": colors}


## First terrain material palette (step 5.4.2): flat vertex colours by
## height band, steep slopes (normal.y < 0.75) overridden to rock grey.
## Full triplanar blending stays a TECHNIQUES.md goal, deliberately not
## done here — bands are flat and cheap, per the step text.
static func band_color(height_m: float, normal: Vector3) -> Color:
	if normal.y < 0.75:
		return Color(0.52, 0.50, 0.47)  # rock
	if height_m < 0.0:
		return Color(0.36, 0.33, 0.25)  # below sea level: mud
	if height_m < 15.0:
		return Color(0.42, 0.58, 0.33)  # lowland green
	if height_m < 60.0:
		return Color(0.55, 0.50, 0.42)  # urban grey-brown
	return Color(0.68, 0.60, 0.48)  # high pale brown


## Worker-thread entry (5.4.3): pure build plus one box write; nothing here
## touches the scene tree. (get_task_result does not parse in Godot 4.4.1 —
## see road_mesh.gd.)
static func _build_entry(heights_mm: PackedInt32Array, cols: int, rows: int, cell_m: float, offset_m: Vector3, box: Dictionary) -> void:
	box["result"] = build_terrain_arrays(heights_mm, cols, rows, cell_m, offset_m)


static func make_terrain_material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.roughness = 1.0
	return mat


static func _gradient_normal(h: PackedFloat32Array, cols: int, rows: int, gx: int, gy: int, cell_m: float) -> Vector3:
	var xm := h[gy * cols + maxi(gx - 1, 0)]
	var xp := h[gy * cols + mini(gx + 1, cols - 1)]
	var zm := h[maxi(gy - 1, 0) * cols + gx]
	var zp := h[mini(gy + 1, rows - 1) * cols + gx]
	var span_x := float(mini(gx + 1, cols - 1) - maxi(gx - 1, 0)) * cell_m
	var span_z := float(mini(gy + 1, rows - 1) - maxi(gy - 1, 0)) * cell_m
	if span_x <= 0.0 or span_z <= 0.0:
		return Vector3.UP
	var n := Vector3(-(xp - xm) / span_x, 1.0, -(zp - zm) / span_z)
	return n.normalized()


## Bilinear height (mm) at local grid position (x_m east, n_m north) measured
## from the pack's south-west corner, in metres. Outside the grid clamps to
## the edge. Returns 0 when heights are missing/short.
static func sample_height_mm(heights_mm: PackedInt32Array, cols: int, rows: int, cell_m: float, x_m: float, n_m: float) -> float:
	if heights_mm.size() < cols * rows or cols < 2 or rows < 2 or cell_m <= 0.0:
		return 0.0
	var fx := clampf(x_m / cell_m, 0.0, float(cols - 1))
	var fz := clampf(n_m / cell_m, 0.0, float(rows - 1))
	var c0 := int(fx)
	var r0 := int(fz)
	var c1 := mini(c0 + 1, cols - 1)
	var r1 := mini(r0 + 1, rows - 1)
	var tx := fx - float(c0)
	var tz := fz - float(r0)
	var h00 := float(heights_mm[r0 * cols + c0])
	var h10 := float(heights_mm[r0 * cols + c1])
	var h01 := float(heights_mm[r1 * cols + c0])
	var h11 := float(heights_mm[r1 * cols + c1])
	return lerpf(lerpf(h00, h10, tx), lerpf(h01, h11, tx), tz)
