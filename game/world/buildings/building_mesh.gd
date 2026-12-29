extends RefCounted
## Buildings from the packs (step 4.4.2): extrude each footprint ring to its
## height, one flat colour per building.
##
## Records carry xy as [x_mm, y_mm] EPSG:32618 millimetres and height_mm.
## Geometry is built in metres relative to the floating origin: local X is
## east, local Z is -north, Y is up. A missing or zero height falls back to
## 10 m so the building is still visible.
##
## Top faces use a triangle fan, which is exact for the convex footprints in
## the synthetic fixture and for most real building outlines; walls are one
## quad per ring edge. build_arrays() is pure data so it can run on a
## WorkerThreadPool thread; make_mesh() must be called on the main thread.

const FALLBACK_HEIGHT_MM := 10_000


static func build_arrays(records: Array, origin_mm: Array) -> Dictionary:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	var indices := PackedInt32Array()
	var ox := float(int(origin_mm[0]))
	var oy := float(int(origin_mm[1]))
	for record in records:
		var ring: Array = record.get("xy", [])
		if ring.size() < 3:
			continue
		var height_m := float(int(record.get("height_mm", 0))) / 1000.0
		if height_m <= 0.0:
			height_m = float(FALLBACK_HEIGHT_MM) / 1000.0
		var tone := _tone_for(int(record.get("osm_id", 0)))
		var points: Array = []
		for p in ring:
			points.append(Vector3((float(int(p[0])) - ox) / 1000.0, 0.0, -(float(int(p[1])) - oy) / 1000.0))
		# drop a duplicated closing point; walls wrap around instead
		if points.size() > 1 and points[0].distance_squared_to(points[points.size() - 1]) < 0.000001:
			points.pop_back()
		if points.size() < 3:
			continue
		# top face (fan) at height, normal up
		var top_base := verts.size()
		for pt in points:
			verts.append(Vector3(pt.x, height_m, pt.z))
			normals.append(Vector3.UP)
			colors.append(tone)
		for i in range(1, points.size() - 1):
			indices.append_array(PackedInt32Array([top_base, top_base + i, top_base + i + 1]))
		# walls: one quad per edge
		for i in points.size():
			var a: Vector3 = points[i]
			var b: Vector3 = points[(i + 1) % points.size()]
			var edge := Vector3(b.x - a.x, 0.0, b.z - a.z)
			var n := Vector3(edge.z, 0.0, -edge.x)
			if n.length() > 0.0001:
				n = n.normalized()
			else:
				n = Vector3.RIGHT
			var wall_base := verts.size()
			verts.append(Vector3(a.x, 0.0, a.z))
			verts.append(Vector3(b.x, 0.0, b.z))
			verts.append(Vector3(b.x, height_m, b.z))
			verts.append(Vector3(a.x, height_m, a.z))
			for k in 4:
				normals.append(n)
				colors.append(tone.darkened(0.25))
			indices.append_array(PackedInt32Array([wall_base, wall_base + 1, wall_base + 2, wall_base, wall_base + 2, wall_base + 3]))
	return {"vertex": verts, "normal": normals, "color": colors, "index": indices, "records": records.size()}


## Wrap build_arrays() output in a mesh. Call on the main thread only.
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


static func make_material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.albedo_color = Color.WHITE
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat


## Deterministic flat colour per building, from its osm_id.
static func _tone_for(osm_id: int) -> Color:
	var h := float(abs(osm_id) % 997) / 997.0
	return Color(0.55 + 0.3 * h, 0.48 + 0.2 * (1.0 - h), 0.42)
