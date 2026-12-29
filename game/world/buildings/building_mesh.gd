extends RefCounted
## Buildings extruded from DCP1 building records (step 4.4.2, flat colour).
##
## Each record's `xy` is a footprint ring in UTM 18N millimetres and
## `height_mm` its height. build_building_arrays() makes a prism per
## footprint (roof fan + side walls) in local metres relative to origin_mm:
## east becomes +X, north becomes -Z, matching road_mesh.gd, so buildings
## sit on the roads when looking down with up=north. The arrays maths
## touches no scene state, so it can run on a WorkerThreadPool task (see
## buildings_node.gd); build_buildings() wraps it into an ArrayMesh for
## synchronous use.

const DEFAULT_COLOR := Color(0.72, 0.62, 0.52)


static func _to_local(point: Array, origin_mm: Vector2) -> Vector3:
	return Vector3((float(point[0]) - origin_mm.x) / 1000.0, 0.0,
		-(float(point[1]) - origin_mm.y) / 1000.0)


## Turn one pack's building records into vertex/normal arrays. Pure maths;
## safe to run on a worker thread. Returns {"vertices", "normals",
## "building_count", "vertex_count"}.
static func build_building_arrays(records: Array, origin_mm: Vector2) -> Dictionary:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var built := 0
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
		built += 1
	return {
		"vertices": verts,
		"normals": normals,
		"building_count": built,
		"vertex_count": verts.size(),
	}


## Make an ArrayMesh from build_building_arrays output. Main thread only.
static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(arrays.get("vertex_count", 0)) == 0:
		return mesh
	var surface_arrays: Array = []
	surface_arrays.resize(Mesh.ARRAY_MAX)
	surface_arrays[Mesh.ARRAY_VERTEX] = arrays["vertices"]
	surface_arrays[Mesh.ARRAY_NORMAL] = arrays["normals"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, surface_arrays)
	return mesh


## Build one pack's buildings synchronously and return the mesh.
static func build_buildings(records: Array, origin_mm: Vector2) -> ArrayMesh:
	return make_mesh(build_building_arrays(records, origin_mm))
