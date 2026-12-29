extends RefCounted
## Road ribbons (step 4.4.1). Turns the road records of a DCP1 pack into flat
## grey strips, one ArrayMesh for all the roads of the pack.
##
## Input is what dcp1_reader.gd returns: each road has "xy", a list of
## [x_mm, y_mm] integer points in EPSG:32618 millimetres (x east, y north).
## Local coordinates are metres relative to origin_mm, with x east and
## z = -north, so north is Godot's -Z, the same as the camera's default view.
##
## The geometry is computed on a WorkerThreadPool task. The MeshInstance3D is
## created and added under the parent on the main thread, through call_deferred.
## Everything here is static so the worker task holds no instance of this script.

const WIDTH_BY_CLASS := {
	"motorway": 16.0,
	"trunk": 14.0,
	"primary": 13.0,
	"secondary": 11.0,
	"tertiary": 9.0,
	"residential": 7.0,
	"unclassified": 7.0,
	"service": 5.0,
	"living_street": 5.0,
}
const DEFAULT_WIDTH_M := 7.0
const LANE_WIDTH_M := 3.2
const MIN_WIDTH_M := 3.0


## Width of the strip in metres: lanes times 3.2 m when the lane count is
## known, else the width of the road class, else 7 m.
static func road_width(record: Dictionary) -> float:
	var lanes := int(record.get("lanes", 0))
	if lanes > 0:
		return maxf(float(lanes) * LANE_WIDTH_M, MIN_WIDTH_M)
	var highway := String(record.get("highway", ""))
	if WIDTH_BY_CLASS.has(highway):
		return float(WIDTH_BY_CLASS[highway])
	return DEFAULT_WIDTH_M


## One point in millimetres to a local Vector3 in metres.
static func mm_to_local(point: Array, origin_mm: Array) -> Vector3:
	var x := float(int(point[0]) - int(origin_mm[0])) / 1000.0
	var z := -float(int(point[1]) - int(origin_mm[1])) / 1000.0
	return Vector3(x, 0.0, z)


## Vertices, normals and indices for every road in records. Pure data, so it
## can run on a worker thread. Roads with fewer than two points are skipped.
static func build_road_data(records: Array, origin_mm: Array) -> Dictionary:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var strips := 0
	for record in records:
		var r: Dictionary = record
		var xy: Array = r.get("xy", [])
		if xy.size() < 2:
			continue
		var pts: Array = []
		for p in xy:
			pts.append(mm_to_local(p, origin_mm))
		var half := road_width(r) * 0.5
		var base := verts.size()
		for i in pts.size():
			var prev: Vector3 = pts[maxi(i - 1, 0)]
			var next: Vector3 = pts[mini(i + 1, pts.size() - 1)]
			var dir := next - prev
			dir.y = 0.0
			if dir.length() < 0.0001:
				dir = Vector3.RIGHT
			dir = dir.normalized()
			var side := Vector3(-dir.z, 0.0, dir.x) * half
			var here: Vector3 = pts[i]
			verts.append(here - side)
			verts.append(here + side)
			normals.append(Vector3.UP)
			normals.append(Vector3.UP)
		for i in pts.size() - 1:
			var a := base + i * 2
			indices.append_array([a, a + 1, a + 2, a + 1, a + 3, a + 2])
		strips += 1
	return {"verts": verts, "normals": normals, "indices": indices, "strips": strips}


static func make_mesh(data: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	var verts: PackedVector3Array = data.get("verts", PackedVector3Array())
	if verts.is_empty():
		return mesh
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = data.get("normals", PackedVector3Array())
	arrays[Mesh.ARRAY_INDEX] = data.get("indices", PackedInt32Array())
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


static func grey_material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.62, 0.62, 0.64)
	mat.roughness = 0.95
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat


## Build the road strips of one pack on a worker thread, then add them under
## parent on the main thread. on_done, if valid, is called on the main thread
## with the number of strips added.
static func build_roads_async(parent: Node3D, records: Array, origin_mm: Array, on_done: Callable = Callable()) -> void:
	var task := func() -> void:
		var data := build_road_data(records, origin_mm)
		var finish := func() -> void:
			attach(data, parent, on_done)
		finish.call_deferred()
	WorkerThreadPool.add_task(task)


## Main-thread half: create the node and hang it under parent.
static func attach(data: Dictionary, parent: Node3D, on_done: Callable) -> void:
	if not is_instance_valid(parent):
		return
	var mi := MeshInstance3D.new()
	mi.name = "RoadStrips"
	mi.mesh = make_mesh(data)
	mi.material_override = grey_material()
	parent.add_child(mi)
	if on_done.is_valid():
		on_done.call(int(data.get("strips", 0)))
