extends RefCounted
## Buildings extruded from DCP1 building records (step 4.4.2, flat colour).
##
## Each record's `xy` is a footprint ring in UTM 18N millimetres and
## `height_mm` its height. build_buildings() makes a prism per footprint (roof
## fan + side walls) in local metres relative to origin_mm. Like road_mesh.gd it
## touches no scene state, so it can run on a WorkerThreadPool task.
##
## origin_mm is an Array of int64 millimetres, not a Vector2: a northing here is
## about 4.3e9, which a Vector2 (float32) cannot hold to better than 512 mm, so
## the subtraction happens in int64 and only the small result becomes a float.

const DEFAULT_COLOR := Color(0.72, 0.62, 0.52)


static func _to_local(point: Array, origin_mm: Array) -> Vector3:
	return Vector3(float(int(point[0]) - int(origin_mm[0])) / 1000.0, 0.0,
			float(int(point[1]) - int(origin_mm[1])) / 1000.0)


static func build_buildings(records: Array, origin_mm: Array) -> ArrayMesh:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	for record in records:
		var xy: Array = record.get("xy", [])
		if xy.size() < 3:
			continue
		var height_m := float(record.get("height_mm", 0)) / 1000.0
		if height_m <= 0.0:
			height_m = 3.2
		var ring: Array = []
		for point in xy:
			ring.append(_to_local(point, origin_mm))
		# Roof fan (seen from above).
		for i in range(1, ring.size() - 1):
			var tri := [ring[0], ring[i], ring[i + 1]]
			for idx in [0, 1, 2]:
				var v: Vector3 = tri[idx]
				verts.append(Vector3(v.x, height_m, v.z))
				normals.append(Vector3.UP)
		# Side walls.
		for i in range(ring.size()):
			var a: Vector3 = ring[i]
			var b: Vector3 = ring[(i + 1) % ring.size()]
			var n := Vector3(b.z - a.z, 0.0, a.x - b.x).normalized()
			var quad := [
				Vector3(a.x, 0.0, a.z), Vector3(b.x, 0.0, b.z),
				Vector3(b.x, height_m, b.z), Vector3(a.x, height_m, a.z)]
			for idx in [0, 1, 2, 0, 2, 3]:
				verts.append(quad[idx])
				normals.append(n)
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh
