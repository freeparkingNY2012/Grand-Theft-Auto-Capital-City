extends RefCounted
## Buildings extruded from DCP1 building records (step 4.4.2, flat colour).
##
## Each record's `xy` is a footprint ring in UTM 18N millimetres and
## `height_mm` its height. build() makes a prism per footprint (roof fan +
## side walls) in local metres relative to origin_mm. Like road_mesh.gd it
## touches no scene state, so it can run on a WorkerThreadPool task.

const DEFAULT_COLOR := Color(0.72, 0.62, 0.52)


static func _to_local(point: Array, origin_mm: Vector2) -> Vector3:
	# Same convention as road_mesh.gd: east = +X, north = -Z. (This file
	# originally used +Z for north, which mirrored buildings against the
	# roads when both were in one scene; fixed for step 4.4.2 integration.)
	return Vector3((float(point[0]) - origin_mm.x) / 1000.0, 0.0,
			-(float(point[1]) - origin_mm.y) / 1000.0)


static func build_buildings(records: Array, origin_mm: Vector2) -> ArrayMesh:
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
			# Outward for a CCW ring in the east/north plane (the synthetic
			# rings and GeoJSON exterior rings): (b-a) x UP in the
			# east=+X, north=-Z frame. The previous formula pointed inward
			# once Z was flipped to match road_mesh.gd.
			var n := Vector3(-(b.z - a.z), 0.0, b.x - a.x).normalized()
			var quad := [
				Vector3(a.x, 0.0, a.z), Vector3(b.x, 0.0, b.z),
				Vector3(b.x, height_m, b.z), Vector3(a.x, height_m, a.z)]
			for idx in [0, 1, 2, 0, 2, 3]:
				verts.append(quad[idx])
				normals.append(n)
	var mesh := ArrayMesh.new()
	if verts.is_empty():
		return mesh
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh
