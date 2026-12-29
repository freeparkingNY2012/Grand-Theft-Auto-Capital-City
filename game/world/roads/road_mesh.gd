extends RefCounted
## Road ribbons (step 4.4.1): turn each road polyline from a pack into a flat
## grey strip.
##
## Records carry xy as [x_mm, y_mm] EPSG:32618 millimetres. Geometry is built
## in metres relative to the floating origin (see floating_origin.gd), so the
## large UTM coordinates never reach a float32 transform: local X is east,
## local Z is -north (Godot convention), Y is up.
##
## Width comes from the record's lanes field: 3.5 m per lane, at least 6 m.
## build_arrays() is pure data (Packed arrays) so it can run on a
## WorkerThreadPool thread; make_mesh() wraps the arrays in an ArrayMesh and
## must be called on the main thread.

const WIDTH_PER_LANE_M := 3.5
const MIN_WIDTH_M := 6.0


static func half_width_m(record: Dictionary) -> float:
	var lanes := int(record.get("lanes", 0))
	return max(MIN_WIDTH_M, float(max(lanes, 1)) * WIDTH_PER_LANE_M) * 0.5


static func build_arrays(records: Array, origin_mm: Array) -> Dictionary:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var ox := float(int(origin_mm[0]))
	var oy := float(int(origin_mm[1]))
	for record in records:
		var xy: Array = record.get("xy", [])
		if xy.size() < 2:
			continue
		var half := half_width_m(record)
		var base := verts.size()
		for i in xy.size():
			var here: Array = xy[i]
			var prev: Array = xy[max(i - 1, 0)]
			var next: Array = xy[min(i + 1, xy.size() - 1)]
			var dx := float(int(next[0]) - int(prev[0])) / 1000.0
			var dz := -(float(int(next[1]) - int(prev[1])) / 1000.0)
			var length := sqrt(dx * dx + dz * dz)
			var px := -dz
			var pz := dx
			if length > 0.0001:
				px /= length
				pz /= length
			var cx := (float(int(here[0])) - ox) / 1000.0
			var cz := -(float(int(here[1])) - oy) / 1000.0
			verts.append(Vector3(cx + px * half, 0.0, cz + pz * half))
			verts.append(Vector3(cx - px * half, 0.0, cz - pz * half))
			normals.append(Vector3.UP)
			normals.append(Vector3.UP)
		for i in xy.size() - 1:
			var a := base + i * 2
			indices.append_array(PackedInt32Array([a, a + 1, a + 2, a + 1, a + 3, a + 2]))
	return {"vertex": verts, "normal": normals, "index": indices, "records": records.size()}


## Wrap build_arrays() output in a mesh. Call on the main thread only.
static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(arrays.get("vertex", PackedVector3Array()).size()) == 0:
		return mesh
	var packed: Array = []
	packed.resize(Mesh.ARRAY_MAX)
	packed[Mesh.ARRAY_VERTEX] = arrays["vertex"]
	packed[Mesh.ARRAY_NORMAL] = arrays["normal"]
	packed[Mesh.ARRAY_INDEX] = arrays["index"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, packed)
	return mesh


static func make_material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.45, 0.45, 0.47)
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat
