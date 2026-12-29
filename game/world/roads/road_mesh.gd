extends RefCounted
## Road ribbons from DCP1 road records (step 4.4.1).
##
## Each record's `xy` is a polyline in UTM 18N millimetres (EPSG:32618).
## build() turns it into a flat triangle strip of the given width, in local
## metres relative to origin_mm (the pack corner), so the caller can add it
## on the main thread. Safe to call from a WorkerThreadPool task: it touches
## no scene state, only local arrays (see pilot_streamed.gd).

const DEFAULT_WIDTH_M := 7.0


static func _to_local(point: Array, origin_mm: Vector2) -> Vector3:
	return Vector3((float(point[0]) - origin_mm.x) / 1000.0, 0.0,
			(float(point[1]) - origin_mm.y) / 1000.0)


static func build_roads(records: Array, origin_mm: Vector2, width_m: float = DEFAULT_WIDTH_M) -> ArrayMesh:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var half := width_m * 0.5
	for record in records:
		var xy: Array = record.get("xy", [])
		if xy.size() < 2:
			continue
		var pts: Array = []
		for point in xy:
			pts.append(_to_local(point, origin_mm))
		for i in range(pts.size() - 1):
			var a: Vector3 = pts[i]
			var b: Vector3 = pts[i + 1]
			var dir := (b - a)
			dir.y = 0.0
			if dir.length() < 0.0001:
				continue
			dir = dir.normalized()
			var side := Vector3(-dir.z, 0.0, dir.x) * half
			var quad := [a - side, a + side, b + side, b - side]
			for idx in [0, 1, 2, 0, 2, 3]:
				verts.append(quad[idx])
				normals.append(Vector3.UP)
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh
